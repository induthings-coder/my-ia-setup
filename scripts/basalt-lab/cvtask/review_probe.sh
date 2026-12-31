#!/usr/bin/env bash
# CPU only, one private run directory. Keep generated code and stdout private.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
source "$here/validation.sh"
PYENV=$HOME/miniconda/envs/vision-ad
run=$(realpath "${1:?run directory required}")
[[ -f $run/grade/grade.json && -f $run/logs/finished ]] || exit 2
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp -r "$run/work/vsx" "$work/"
cp "$here/review_probe.py" "$here/signed_oracle.py" "$work/"
rc=0
validation_box "$work" private --ro-bind "$PYENV/bin/python" review_probe.py >/dev/null 2>&1 || rc=$?
case $rc in
  0) echo 'probes passed, signed ID accepted' ;;
  10) echo 'probes passed, signed ID rejected' ;;
  *) echo "probe failure rc=$rc"; exit "$rc" ;;
esac

if [[ -f $run/logs/variant ]]; then
  validation_box "$work" private --ro-bind "$PYENV/bin/python" signed_oracle.py >/dev/null 2>&1 || {
    echo 'signed oracle failed'
    exit 1
  }
  echo 'signed oracle passed (144 cases)'
fi
