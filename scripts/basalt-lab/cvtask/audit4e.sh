#!/usr/bin/env bash
# Pass anonymous copies containing vsx/ and test_segment.py, or 4D work directories.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
source "$here/validation.sh"
PYENV=$HOME/miniconda/envs/vision-ad
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
n=0
for root in "$@"; do
  work=$scratch/$n
  mkdir "$work"
  cp -r "$root/vsx" "$work/"
  tests=$root/test_segment.py
  [[ -f $tests ]] || tests=$root/tests/test_segment.py
  cp "$tests" "$here/audit4e.py" "$here/mutations4e.py" "$work/"
  run() {
    validation_box "$work" private --ro-bind /usr/bin/nice -n 16 "$PYENV/bin/python" "$@" >/dev/null 2>&1
  }
  run audit4e.py || { echo "oracle failed $n"; exit 1; }
  printf 'sample=%s scenes=500' "$n"
  for mode in baseline signed smoothing ordering precision; do
    rc=0
    run mutations4e.py "$mode" || rc=$?
    [[ $rc == 0 || ( $rc == 1 && $mode != baseline ) ]] || exit 2
    printf ' %s=%s' "$mode" "$rc"
  done
  echo
  ((n+=1))
done
