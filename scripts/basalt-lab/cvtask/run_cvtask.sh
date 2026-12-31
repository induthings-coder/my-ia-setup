#!/usr/bin/env bash
# cvtask relay on Claude Code against an ISOLATED lab server (default 127.0.0.1:18080), adapted from
# ~/strata-poc/bench/cc/run_cc.sh (2026-12-21). Same protocol: plan v2 by Opus (already saved), six steps, one fresh
# `claude -p` per step, automatic gate, up to 3 tries, auto-compact at 150000, output cap 32000.
# Differences, on purpose:
#   * No Git anywhere in the workspace: an accepted phase is a file checkpoint in <run>/ckpt/<phase>/.
#   * Refuses an existing run folder. --resume only works on a folder this script created (run-id file) and
#     rebuilds <run>/work from the pristine copy plus the last checkpoint; the unfinished phase is dropped.
#   * Every agent runs inside bubblewrap: no network (only a relay to the lab port), a private /tmp and $HOME, and the
#     only host paths visible are the workspace, its own config folder, the test runner's Python and Claude Code.
#     The research repo, ~/strata-poc (hidden tests, other runs), keys and ~/.claude* are not mounted.
#   * The credential is an ephemeral lab key read from LAB_KEY_FILE; the production port 8080 is refused.
# This script never starts, stops or touches a server. The GPU window script does that.
#
# usage: run_cvtask.sh <new run folder>      or      run_cvtask.sh --resume <run folder>
# env:   LAB_KEY_FILE (required)  LAB_PORT=18080  MODEL=mistral5-nano  TRIES=3  WINDOW=150000  MAXOUT=32000
#        AGENT_TIMEOUT=2700  STEPS=6  CLAUDE_BIN  PY  VISION_AD  SPEC  PLAN  TASK=cvtask|long24 (see task_long24.sh)
set -u -o pipefail
umask 077
HERE=$(cd "$(dirname "$0")" && pwd)
source "$HERE/validation.sh" || exit 3
RESUME=0; [ "${1:-}" = --resume ] && { RESUME=1; shift; }
[ $# = 1 ] || { echo "usage: run_cvtask.sh [--resume] <run folder>" >&2; exit 2; }
R=$(realpath -m "$1")
LAB_PORT=${LAB_PORT:-18080}; MODEL=${MODEL:-mistral5-nano}; TRIES=${TRIES:-3}; WINDOW=${WINDOW:-150000}; MAXOUT=${MAXOUT:-32000}
AGENT_TIMEOUT=${AGENT_TIMEOUT:-2700}; TASK=${TASK:-cvtask}
CLAUDE_BIN=$(realpath "${CLAUDE_BIN:-$HOME/.local/bin/claude}")
PY=${PY:-$HOME/miniconda/envs/vision-ad/bin/python}; PYENV=$(dirname "$(dirname "$PY")")
VISION_AD=${VISION_AD:-$HOME/projects/vision-ad}; BENCH=$HOME/strata-poc/bench
API=http://127.0.0.1:$LAB_PORT
W=$R/work; L=$R/logs; B=$R/base; C=$R/ckpt; S=$R/sock
case "$TASK" in
  cvtask)
    STEPS=${STEPS:-6}; REV=0
    SPEC=${SPEC:-$BENCH/cvtask/SPEC.md}; PLAN=${PLAN:-$BENCH/cvtask/plan-opus2/PLAN.md}
    TT=tests/test_segment.py; LEDGER=$TT; GATE_GROUPS=(core data)
    DOCS="SPEC.md is the contract and PLAN.md the plan (one '## Step N' per engineer)"
    task_files() { : > "$W/vsx/segment.py"; : > "$W/$TT"; }
    task_save() { mkdir -p "$1/vsx" "$1/tests"; cp -p vsx/segment.py "$1/vsx/"; cp -p "$TT" "$1/tests/"; } ;;
  long24) source "$HERE/task_long24.sh" || exit 3 ;;
  *) echo "run_cvtask: unknown TASK $TASK" >&2; exit 2 ;;
esac

die() { echo "run_cvtask: $*" >&2; [ -d "$L" ] && echo "=== ABORT: $* $(date '+%F %T')" >> "$L/run.log"; exit "${2:-1}"; }

# ---------------------------------------------------------------- guards (before anything is written)
[ "$LAB_PORT" != 8080 ] || die "port 8080 is production; use the lab port" 3
[[ $LAB_PORT =~ ^[1-9][0-9]{0,4}$ && $LAB_PORT -le 65535 ]] || die "bad LAB_PORT" 3
[ -n "${LAB_KEY_FILE:-}" ] && [ -s "$LAB_KEY_FILE" ] || die "LAB_KEY_FILE is missing or empty" 3
case "$R/" in
  "$HOME/strata-poc/"*|"$HOME/projects/"*|"$HOME/.claude"*|"$HOME/.config/"*|"$HERE/"*) die "run folder must be outside the research repo, strata-poc, projects and config folders" 3;;
esac
[ -d "$(dirname "$R")" ] || die "parent of the run folder does not exist" 3
for f in "$CLAUDE_BIN" "$PY" "$SPEC" ${PLAN:+"$PLAN"} "$BENCH/handoff/ledger.py"; do [ -e "$f" ] || die "missing $f" 3; done
command -v bwrap >/dev/null || die "bubblewrap is not installed" 3
check_datasets || die "data suite unavailable" 3
if [ $RESUME = 0 ]; then
  [ -e "$R" ] && die "run folder already exists: $R (use a new one, or --resume for a run this script created)" 4
else
  [ -f "$R/run-id" ] && [ -d "$B" ] && [ -d "$L" ] || die "not a run folder created by this script: $R" 4
fi
KEY=$(tr -d '\n' < "$LAB_KEY_FILE")

log() { echo "=== $* $(date '+%F %T')" | tee -a "$L/run.log"; }
served() { curl -s -m 20 --noproxy '*' -H "Authorization: Bearer $KEY" "$API/v1/models" |
           python3 -I -c "import sys,json;print(json.load(sys.stdin)['data'][0]['id'])" 2>/dev/null; }
check() { local s i; for i in 1 2 3; do s=$(served); [ "$s" = "$MODEL" ] && return 0; sleep 5; done
          die "lab server on $LAB_PORT has '${s:-nothing}', expected $MODEL" 9; }

# ---------------------------------------------------------------- workspace
variant=${CVTASK_4D:-legacy}
[[ $TASK == cvtask || $variant == legacy ]] || die "CVTASK_4D is only for cvtask" 4
case "$variant" in
  legacy) ;;
  control|owners) source "$HERE/phase4d.sh" || exit 4 ;;
  *) exit 4 ;;
esac
if [[ $RESUME == 1 ]]; then
  saved=legacy
  if [[ -f $L/variant ]]; then saved=$(cat "$L/variant"); fi
  [[ $variant == "$saved" ]] || die "protocol changed during resume" 4
  saved=cvtask; [[ -f $L/task ]] && saved=$(cat "$L/task")
  [[ $TASK == "$saved" ]] || die "task changed during resume" 4
fi
manifest() { (cd "$1" && find . -type f ! -path '*/__pycache__/*' ! -path './.pytest_cache/*' ! -name .owed -print0 |
              LC_ALL=C sort -z | xargs -0 -r sha256sum); }
rebuild() {  # work/ = pristine base + last accepted checkpoint. Only inside this run folder.
  last=$(tail -1 "$L/done.txt" 2>/dev/null)
  [ "$W" = "$R/work" ] || die "unexpected workspace path" 4
  cd "$R" || die "no run folder" 4
  rm -rf -- "$W"; cp -a "$B" "$W"; chmod -R u+w "$W"
  [ -n "$last" ] && cp -a "$C/$last/." "$W/"
  cd "$W" || die "no workspace" 4
}
if [ $RESUME = 0 ]; then
  mkdir -m 700 "$R" && mkdir -m 700 "$L" "$C" "$S" "$L/cfg" || die "cannot create $R" 4
  python3 -I -c 'import secrets;print(secrets.token_hex(8))' > "$R/run-id"
  mkdir "$W"; git -C "$VISION_AD" archive HEAD | tar -x -C "$W" || die "cannot copy vision-ad" 5
  echo "vision_ad_commit=$(git -C "$VISION_AD" rev-parse HEAD) dirty_files=$(git -C "$VISION_AD" status --porcelain | wc -l)" > "$L/sources.txt"
  sha256sum "$SPEC" ${PLAN:+"$PLAN"} | sed "s#$HOME#~#" >> "$L/sources.txt"
  cp "$SPEC" "$W/SPEC.md"; [ -z "$PLAN" ] || cp "$PLAN" "$W/PLAN.md"; task_files; echo "$TASK" > "$L/task"
  if [[ $variant != legacy ]]; then
    contract4d >> "$W/SPEC.md" || exit 4
    printf '%s\n' "$variant" > "$L/variant" || exit 4
    (cd "$W" && sha256sum SPEC.md) >> "$L/sources.txt" || exit 4
    sha256sum "$HERE/phase4d.sh" "$HERE/run_cvtask.sh" | cut -d' ' -f1 >> "$L/sources.txt" || exit 4
  fi
  printf '# Progress\n\n(No step done yet.)\n' > "$W/PROGRESS.md"
  printf '#!/bin/sh\n# test runner: ./t [pytest arguments]\ncd "$(dirname "$0")" && export PYTHONDONTWRITEBYTECODE=1 && [ $# -gt 0 ] || set -- %s\nexec %s -m pytest -q -p no:cacheprovider "$@"\n' "$TT" "$PY" > "$W/t"
  chmod -R u+rwX,go-rwx "$W"; chmod 700 "$W/t"
  cp -a "$W" "$B"; chmod -R a-w "$B"; manifest "$W" > "$L/base.sha256"
  printf 'phase\trc\tsecs\tgate\tstats\n' > "$L/coord.tsv"; printf 'phase\tstart\tend\n' > "$L/phases.tsv"; : > "$L/done.txt"
  log "new $TASK run $(cat "$R/run-id") with $MODEL on $LAB_PORT"
else
  rebuild
  log "RESUME after ${last:-nothing}"
fi
check
cd "$W" || die "no workspace" 4

# ---------------------------------------------------------------- relay and sandbox
FWD=
stop_relay() { [ -n "$FWD" ] && kill "$FWD" 2>/dev/null; FWD=; rm -f "$S/api.sock"; }
start_relay() { stop_relay; python3 -I "$HERE/fwd.py" unix-to-tcp "$S/api.sock" "$LAB_PORT" "$L/transport.ndjson" & FWD=$!
                for _ in $(seq 50); do [ -S "$S/api.sock" ] && return 0; sleep 0.1; done; die "relay did not start" 6; }
on_exit() { local rc=$?; trap - EXIT INT TERM; stop_relay; [ $rc != 0 ] && [ -d "$L" ] && echo "=== EXIT rc=$rc $(date '+%F %T')" >> "$L/run.log"; exit $rc; }
trap on_exit EXIT
interrupted() {  # stop the running agent (timeout passes TERM to bubblewrap, which takes the sandbox down), keep state
  trap '' INT TERM; local p; p=$(cat "$L/agent.pid" 2>/dev/null)
  if [ -n "$p" ]; then kill -TERM "$p" 2>/dev/null; for _ in $(seq 50); do kill -0 "$p" 2>/dev/null || break; sleep 0.2; done; kill -KILL "$p" 2>/dev/null; fi
  for p in ${GATE_PIDS[@]+"${GATE_PIDS[@]}"}; do kill_tree "$p"; done
  rm -f "$L/agent.pid"; echo "=== INTERRUPTED (the phase in progress is not saved) $(date '+%F %T')" >> "$L/run.log"; touch "$L/interrupted"; exit 130; }
kill_tree() { local c; for c in $(pgrep -P "$1"); do kill_tree "$c"; done; kill -KILL "$1" 2>/dev/null; }
GATE_PIDS=()
trap interrupted INT TERM
start_relay

sandbox_args() {  # cfg-dir: fills SB with the bubblewrap command line (timeout cannot run a shell function)
  local cfg=$1
  SB=(bwrap --unshare-all --die-with-parent --new-session --clearenv \
    --ro-bind /usr /usr --ro-bind /etc /etc \
    --symlink usr/bin /bin --symlink usr/sbin /sbin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
    --proc /proc --dev /dev --tmpfs /tmp --tmpfs /run --tmpfs /home --dir "$HOME" \
    --ro-bind "$PYENV" "$PYENV" --ro-bind "$CLAUDE_BIN" /opt/claude/claude --ro-bind "$HERE/fwd.py" /opt/relay/fwd.py \
    --bind "$S" /opt/relay/sock --bind "$W" "$W" --bind "$cfg" /opt/cfg --chdir "$W" \
    --setenv HOME "$HOME" --setenv PATH /opt/claude:/usr/bin:/bin --setenv LANG C.UTF-8 --setenv TMPDIR /tmp \
    --setenv CLAUDE_CONFIG_DIR /opt/cfg --setenv ANTHROPIC_BASE_URL "$API" --setenv ANTHROPIC_AUTH_TOKEN "$KEY" \
    --setenv ANTHROPIC_MODEL claude-sonnet-4-6 --setenv ANTHROPIC_SMALL_FAST_MODEL claude-sonnet-4-6 \
    --setenv CLAUDE_CODE_SUBAGENT_MODEL claude-sonnet-4-6 --setenv CLAUDE_CODE_ATTRIBUTION_HEADER 0 \
    --setenv CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC 1 --setenv DISABLE_NON_ESSENTIAL_MODEL_CALLS 1 \
    --setenv DISABLE_AUTOUPDATER 1 --setenv DISABLE_TELEMETRY 1 --setenv API_TIMEOUT_MS 1200000 \
    --setenv CLAUDE_CODE_AUTO_COMPACT_WINDOW "$WINDOW" --setenv CLAUDE_CODE_MAX_OUTPUT_TOKENS "$MAXOUT" \
    --setenv LAB_PORT "$LAB_PORT" \
    /bin/sh -c 'python3 -I /opt/relay/fwd.py tcp-to-unix "$LAB_PORT" /opt/relay/sock/api.sock & i=0
                while ! python3 -I -c "import socket;socket.create_connection((\"127.0.0.1\",$LAB_PORT),1)" 2>/dev/null; do
                  i=$((i+1)); [ $i -gt 50 ] && exit 97; sleep 0.1; done; exec "$@"' sandbox)
}

# ---------------------------------------------------------------- the relay protocol (as in run_cc.sh)
donep() { grep -qx "$1" "$L/done.txt"; }
# Use absolute trusted launchers. Never run the agent-editable ./t on the host.
timed() {
  local op=$1 start=$EPOCHREALTIME rc
  shift
  "$@"; rc=$?
  printf '%s\t%s\t%s\t%s\t%s\n' "$ATTEMPT" "$op" "$start" "$EPOCHREALTIME" "$rc" >> "$L/checks.tsv"
  return "$rc"
}
ntests() {
  gate_pytest private --collect-only tests | awk '/^[^ ]+: [0-9]+$/ {n+=$2} END {if(n>0)print n;else exit 1}'
}
clean_tree() {
  local bad
  bad=$(find "$W" \( ! -type f ! -type d -o -type f -links +1 \) -print -quit) || return 1
  [[ -z $bad ]]
}
owed() { python3 -I "$BENCH/handoff/ledger.py" owed .owed PROGRESS.md "$LEDGER" "$@"; }
scope() { python3 -I "$HERE/scope.py" "$W" "$L/base.sha256" gate "$TASK"; }
COMMON="You are one engineer in a relay; nobody will answer questions, so finish the work in this session. $DOCS. The scope is approved: where CLAUDE.md calls it out of scope, SPEC.md wins. PROGRESS.md is the hand-off from earlier engineers. Run tests with ./t (all) or ./t <pytest arguments>; other shell commands are blocked, so try things out in a test. Do not touch other files, do not commit. If a test contradicts SPEC.md the test is wrong: fix the test, not the code."
agent() {  # name prompt
  check
  local label=$1 t0 cfg o suffix=0
  # Preserve partial streams and use a fresh configuration after interruption.
  while [[ -e "$L/$label.jsonl" || -e "$L/cfg/$label" ]]; do
    ((suffix+=1))
    label="$1.resume$suffix"
  done
  o=$L/$label.jsonl
  cfg=$L/cfg/$label
  mkdir -m 700 "$cfg" || die "agent configuration unavailable" 7
  t0=$(date +%s.%N)
  sandbox_args "$cfg"
  # Background + wait, so that an INT/TERM reaches the trap at once instead of after the agent ends.
  { timeout "$AGENT_TIMEOUT" "${SB[@]}" claude -p "$2" --output-format stream-json --verbose --permission-mode acceptEdits \
      --max-turns 120 --strict-mcp-config --allowedTools 'Edit(./**)' 'Write(./**)' 'Bash(./t)' 'Bash(./t *)' \
      --disallowedTools 'Agent' 'WebFetch' 'WebSearch' 'Bash(git *)' < /dev/null 2> "$o.err" &
    echo $! > "$L/agent.pid"; wait $!; echo $? > "$o.rc"; } | python3 -I "$HERE/tsline.py" "$o" &
  wait $!; rm -f "$L/agent.pid"
  RC=$(cat "$o.rc" 2>/dev/null || echo 255); SECS=$(python3 -I -c "import time;print(round(time.time()-$t0,1))")
  STATS=$(python3 -I "$HERE/runstats.py" "$o" --started "$t0" --forbid bench-private --forbid strata-poc --forbid my-ia-setup --forbid .claude-code-router)
  local leaks; leaks=$(grep -cF -- "$KEY" "$o" "$o.err" | awk -F: '{s+=$2}END{print s+0}')
  [ "$leaks" -gt 0 ] && STATS="${STATS%\}}, \"key_seen\": $leaks}"
  clean_tree || die "unsafe workspace entry" 7
  check
}
gate() {  # count before, heading that must exist, 1 = must add tests
  GATE=; local x rc part
  [ "$RC" = 0 ] || GATE+="agent failed ($RC). "
  x=$(timed scope scope) || die "scope check failed" 7; [ -n "$x" ] && GATE+="files outside your scope were changed: $x. "
  local extra=$x; local -a parts=() pids=() rcs=()
  TEST_DETAIL=
  # The groups share nothing writable, so they run at the same time (phase 4C of the original plan: 29 s -> 19 s).
  # Each one keeps its own output, exit code and row in checks.tsv; `wait` collects every code before the verdict.
  for part in "${GATE_GROUPS[@]}"; do
    [[ $part == data && -n $extra ]] && continue
    parts+=("$part")
    if [[ $part == core ]]; then
      timed core gate_pytest private --tb=short "${CORE_TESTS[@]}" > "$L/gate.core.out" 2>&1 &
    else
      timed data gate_pytest data --tb=short "${DATA_TESTS[@]}" > "$L/gate.data.out" 2>&1 &
    fi
    pids+=($!); GATE_PIDS+=($!)
  done
  for x in "${pids[@]}"; do wait "$x"; rcs+=($?); done
  GATE_PIDS=()
  for x in "${!parts[@]}"; do
    part=${parts[x]}; rc=${rcs[x]}
    if (( rc != 0 )); then
      GATE+="tests fail ($part, rc=$rc). "
      [[ $part == data ]] && continue
      TEST_DETAIL+="$(tail -40 "$L/gate.$part.out" | cut -c1-200)"
    fi
  done
  grep -qiE "^#+ *$2\b" PROGRESS.md || GATE+="PROGRESS.md has no '## $2' entry. "
  if ! NTESTS=$(timed collect_after ntests); then
    NTESTS=0
    GATE+="collection failed. "
  elif [ "$3" = 1 ] && [ "$NTESTS" -le "$1" ]; then
    GATE+="no tests were added. "
  fi
  x=$(timed ledger owed ${INH:-}) || die "ledger failed" 7
  [ -n "$x" ] && GATE+="tests named in PROGRESS.md do not exist: $x. Write them under these names. "
}
rec() { printf '%s\t%s\t%s\t%s\t%s\n' "$1" "$RC" "$SECS" "${GATE:-ok}" "$STATS" >> "$L/coord.tsv"; log "$1 rc=$RC ${SECS}s gate=${GATE:-ok} $NTESTS tests"; }
save() {  # checkpoint of the files the relay may change, then mark the phase done
  local d=$C/$1; rm -rf -- "$d"; mkdir -p "$d"
  task_save "$d" || die "checkpoint failed" 7
  cp -p PROGRESS.md "$d/"; [ -f .owed ] && cp -p .owed "$d/"
  [ -f REVIEW.md ] && cp -p REVIEW.md "$d/"; echo "$1" >> "$L/done.txt"
}
phase() {  # id heading must-add prompt
  donep "$1" && return
  local prev try p ts
  ATTEMPT=$1
  INH=$(timed ledger_before owed) || die "ledger failed" 7
  prev=$(timed collect_before ntests) || die "initial collection failed" 7
  GATE=; ts=$(date +%s.%N)
  for try in $(seq 1 "$TRIES"); do
    ATTEMPT="$1.$try"
    p="$COMMON

$4"; [ -n "$INH" ] && p+=" Earlier engineers also owe these tests, write them: $INH."
    [ "$try" -gt 1 ] && p+=" A previous attempt at this was rejected by the automatic gate; its work is still in the files. Fix exactly this: $GATE
$TEST_DETAIL"
    log "$1.$try start"; agent "$1.$try" "$p"; gate "$prev" "$2" "$3"; rec "$1.$try"; [ -z "$GATE" ] && break
  done
  [ -n "$GATE" ] && { log "$1 left OPEN: $GATE"; echo "$1: $GATE" >> "$L/open.txt"; }
  printf '%s\t%s\t%s\n' "$1" "$ts" "$(date +%s.%N)" >> "$L/phases.tsv"; save "$1"
}
clean_tree || die "unsafe workspace entry" 7
[ -f "$L/checks.tsv" ] || printf 'attempt\toperation\tstart\tend\trc\n' > "$L/checks.tsv"
T0=$(date +%s)
for n in $(seq 1 "$STEPS"); do
  assignment=
  if [[ $variant == owners ]]; then assignment=" $(ownership4d "$n")"; fi
  phase "s$n" "Step $n" 1 "You are ENGINEER $n. Do ONLY Step $n.$assignment Read PROGRESS.md, then SPEC.md (your step and what it depends on), then the code you build on. Implement it, with tests whose expected values you work out by hand from SPEC.md, including invalid input. Run ./t until everything passes. Then append '## Step $n' to PROGRESS.md: what exists now, decisions, known gaps, test names in backticks (only ones that exist)."
  if (( REV > 0 && n % REV == 0 )); then review $((n/REV)) $((n-REV+1)) "$n"; fi
done
log "last suite count: ${NTESTS:-unchanged}"
log "rejected agent runs: $(awk -F'\t' 'NR>1 && ($2!=0||$4!="ok")' "$L/coord.tsv" | wc -l) of $(($(wc -l < "$L/coord.tsv")-1))"
log "OPEN WORK: $(cat "$L/open.txt" 2>/dev/null || echo none) owed: $(owed)"
log "DONE in $(( $(date +%s)-T0 )) s (this start)"
touch "$L/finished"
