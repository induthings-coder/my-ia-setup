#!/usr/bin/env bash
# Grade a finished cvtask run on CPU, after the agents are done. Never shown to the agents.
# Runs the 49 hidden cases, the implementer's own tests, the repo's existing suite, a scope check against the pristine
# copy and (FUZZ=1, default) the differential fuzz and production-geometry probes of 2026-12-19, each in a bubblewrap
# sandbox with no network, on COPIES under <run>/grade/. Raw outputs stay there (private); grade.json holds numbers only.
# usage: grade.sh <run folder>     env: PY  FUZZ=1  SUITE=1  HIDDEN (test file)  FUZZDIR  GRADE_TIMEOUT=900
set -u -o pipefail
umask 077
HERE=$(cd "$(dirname "$0")" && pwd)
R=$(realpath "$1"); W=$R/work; G=$R/grade
PY=${PY:-$HOME/miniconda/envs/vision-ad/bin/python}; PYENV=$(dirname "$(dirname "$PY")")
P=$HOME/strata-poc/bench-private/cvtask
TASK=cvtask; [[ -f $R/logs/task ]] && TASK=$(cat "$R/logs/task")
OWN=tests/test_segment.py
if [[ $TASK == long24 ]]; then P=$HOME/strata-poc/bench-private/long24; OWN=tests/insight; FUZZ=0; fi
HIDDEN=${HIDDEN:-$P/test_hidden.py}; FUZZDIR=${FUZZDIR:-$P/fuzz-2026-12-19}; FUZZ=${FUZZ:-1}; SUITE=${SUITE:-1}
source "$HERE/validation.sh" || exit 3
[ -f "$R/run-id" ] && [ -d "$W" ] || { echo "not a cvtask run folder: $R" >&2; exit 2; }
[ -e "$G" ] && { echo "already graded: $G (move it away to grade again)" >&2; exit 3; }
if [[ $SUITE == 1 ]]; then check_datasets || exit 4; fi
changed=$(python3 -I "$HERE/scope.py" "$W" "$R/logs/base.sha256" grade) || exit 5
extra=$(python3 -I "$HERE/scope.py" "$W" "$R/logs/base.sha256" gate "$TASK") || exit 5
[[ -z $extra ]] || { echo "Refusing to grade modified harness files" >&2; exit 5; }
mkdir -m 700 "$G" || exit 3
grade_pytest() {
  local root=$1 mode=$2 junit_file=$G/$3.xml
  shift 3
  (set -C; : > "$junit_file") || return 1
  validation_box "$root" "$mode" --ro-bind "$PY" -m pytest -q -p no:cacheprovider --junitxml=/result.xml "$@"
}
box() {
  local d=$1; shift
  validation_box "$d" private --bind "$@"
}
counts() {  # junit xml -> "passed failed skipped failing-names" (names comma-separated, "-" if none)
python3 -I - "$1" <<'PY'
import sys, xml.etree.ElementTree as ET
try:
    root = ET.parse(sys.argv[1]).getroot()
except (OSError, ET.ParseError):
    print(0, 0, 0, "-"); sys.exit()
cases = root.iter("testcase")
p = f = k = 0; bad = []
for c in cases:
    tags = {x.tag for x in c}
    if tags & {"failure", "error"}: f += 1; bad.append(c.get("name"))
    elif "skipped" in tags: k += 1
    else: p += 1
print(p, f, k, ",".join(bad) or "-")
PY
}
now() { date +%s.%N; }
declare -A J

# 1. hidden suite: only vsx/ and the hidden file, as RUBRIC.md says
mkdir "$G/hidden"; cp -r "$W/vsx" "$G/hidden/"; cp "$HIDDEN" "$G/hidden/test_hidden.py"
[[ $TASK == long24 ]] && cp -r "$P/ref" "$G/hidden/ref"   # the hidden cases compare with the reference
t=$(now); grade_pytest "$G/hidden" private hidden -rf test_hidden.py > "$G/hidden.txt" 2>&1; J[hidden_rc]=$?
read -r a b c d < <(counts "$G/hidden.xml"); J[hidden_passed]=$a; J[hidden_failed]=$b; J[hidden_failing]=${d//,/ }; J[hidden_s]=$(python3 -I -c "import time;print(round(time.time()-$t,1))")

# 2. own tests and 3. the repo's existing suite, on a copy of the workspace
cp -a "$W" "$G/repo"
t=$(now); grade_pytest "$G/repo" private own "$OWN" > "$G/own.txt" 2>&1; J[own_rc]=$?
read -r a b c d < <(counts "$G/own.xml"); J[own_passed]=$a; J[own_failed]=$b; J[own_s]=$(python3 -I -c "import time;print(round(time.time()-$t,1))")
if [ "$SUITE" = 1 ]; then
  t=$(now)
  grade_pytest "$G/repo" private suite "${CORE_TESTS[@]}" > "$G/suite.txt" 2>&1
  rc=$?
  read -r a b c d < <(counts "$G/suite.xml")
  grade_pytest "$G/repo" data data "${DATA_TESTS[@]}" >> "$G/suite.txt" 2>&1
  data_rc=$?
  read -r da db dc dd < <(counts "$G/data.xml")
  J[suite_rc]=$((rc ? rc : data_rc))
  J[suite_passed]=$((a+da)); J[suite_failed]=$((b+db)); J[suite_skipped]=$((c+dc))
  J[suite_s]=$(python3 -I -c "import time;print(round(time.time()-$t,1))")
fi

# 4. scope: files that differ from the pristine copy
J[changed_files]=$changed

# 5. differential fuzz and production geometry against the private reference
if [ "$FUZZ" = 1 ]; then
  mkdir "$G/fuzz"; cp -r "$W/vsx" "$G/fuzz/"; cp "$FUZZDIR"/{fuzz,ref,prod,rss}.py "$G/fuzz/"
  t=$(now)
  box "$G/fuzz" "$PY" fuzz.py 1 15000 pow2 > "$G/fuzz-pow2.txt" 2>&1; J[fuzz_pow2_rc]=$?
  box "$G/fuzz" "$PY" fuzz.py 2 6000 > "$G/fuzz-mixed.txt" 2>&1; J[fuzz_mixed_rc]=$?
  box "$G/fuzz" "$PY" prod.py > "$G/prod.txt" 2>&1; J[prod_rc]=$?
  box "$G/fuzz" "$PY" rss.py > "$G/rss.txt" 2>&1; J[rss_rc]=$?
  J[fuzz_s]=$(python3 -I -c "import time;print(round(time.time()-$t,1))")
  J[fuzz_pow2]=$(grep -oE 'N=[0-9]+ bad=[0-9]+' "$G/fuzz-pow2.txt" | tail -1)
  J[fuzz_mixed]=$(grep -oE 'N=[0-9]+ bad=[0-9]+' "$G/fuzz-mixed.txt" | tail -1)
fi

for k in "${!J[@]}"; do printf '%s\t%s\n' "$k" "${J[$k]}"; done | python3 -I -c '
import json, sys
d = {}
for line in sys.stdin:
    k, _, v = line.rstrip("\n").partition("\t")
    v = v.strip()
    d[k] = int(v) if v.lstrip("-").isdigit() else (float(v) if v.replace(".", "", 1).isdigit() else v)
json.dump(d, open(sys.argv[1], "w"), indent=1, sort_keys=True); print(json.dumps(d, sort_keys=True))' "$G/grade.json"
