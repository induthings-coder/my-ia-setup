#!/bin/bash
# Export pinned sources only. No service access.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(realpath -m "${1:?new output directory required}")
mkdir -m 700 "$root"
python3 -B "$here/../prepare.py" "$root/stock"
cp -a "$root/stock" "$root/avx2"
for rev in 0bd1339981 66e22b5967; do
    patch --fuzz=0 --batch --forward -d "$root/avx2" -p1 < "$here/$rev.patch"
done
cp "$here/Dockerfile.avx2" "$root/avx2/"
cp "$here/compare.cpp" "$here/compare.sh" "$root/"
python3 -B "$here/diagnostics.py" "$root"
