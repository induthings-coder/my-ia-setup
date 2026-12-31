#!/usr/bin/env bash
# Post-run only. Execute the exact two 4D pytest groups with the same mounts.
set -euo pipefail
source "$(dirname "$0")/validation.sh"
W=$(realpath "${1:?finished run}/work")
[[ -f $W/../logs/finished && -f $W/../grade/grade.json ]]
PYENV=$HOME/miniconda/envs/vision-ad
PY=$PYENV/bin/python
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
group() {
  local mode=$1 junit_file="$tmp/$1.xml"
  shift
  : > "$junit_file"
  gate_pytest "$mode" --junitxml=/result.xml "$@" > /dev/null 2>&1
}
for mode in serial concurrent concurrent serial; do
  start=$EPOCHREALTIME
  if [[ $mode == serial ]]; then
    group private "${CORE_TESTS[@]}"
    group data "${DATA_TESTS[@]}"
  else
    group private "${CORE_TESTS[@]}" & first=$!
    group data "${DATA_TESTS[@]}" & second=$!
    rc=0
    wait "$first" || rc=1
    wait "$second" || rc=1
    (( rc == 0 )) || exit 1
  fi
  python3 -I - "$tmp" "$mode" "$start" "$EPOCHREALTIME" <<'PY'
import hashlib, sys, pathlib, xml.etree.ElementTree as ET
root, mode, start, end = sys.argv[1:]
cases = []
for group in ('private','data'):
    tests = list(ET.parse(pathlib.Path(root)/(group+'.xml')).iter('testcase'))
    assert tests and not any(t.find(tag) is not None for t in tests for tag in ('error','failure','skipped'))
    cases.extend((group,t.attrib['classname'],t.attrib['name']) for t in tests)
ref = pathlib.Path(root)/'expected'
digest = hashlib.sha256(repr(sorted(cases)).encode()).hexdigest()
if ref.exists():
    assert ref.read_text() == digest
else:
    ref.write_text(digest)
print(mode, len(cases), round(float(end)-float(start),3))
PY
done
