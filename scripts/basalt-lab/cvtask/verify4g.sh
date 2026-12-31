#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
source "$here/validation.sh"
PYENV=$HOME/miniconda/envs/vision-ad
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
for sample in A B C D; do
  work=$scratch/$sample
  mkdir "$work"
  cp -r "$1/$sample/vsx" "$work/"
  cp "$here/verify4g.py" "$work/"
  printf '%s ' "$sample"
  validation_box "$work" private --ro-bind /usr/bin/nice -n 16 "$PYENV/bin/python" verify4g.py
done
