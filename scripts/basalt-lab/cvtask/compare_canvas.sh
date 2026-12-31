#!/usr/bin/env bash
# One process per arm, no images or per-image digests written to disk.
set -euo pipefail
source "$(dirname "$0")/validation.sh"
PYENV=$HOME/miniconda/envs/vision-ad
base=$(realpath "${1:?original run}/base")
for size in 0 64 64 0; do
  result=$(validation_box "$base" data --ro-bind /usr/bin/nice -n 15 "$PYENV/bin/python" -c '
import contextlib, functools, hashlib, io, resource, sys, time
import pytest
from simulators.cam_sim.canvas import CanvasSynthesizer as C
limit = int(sys.argv[1])
orig = C.synthesize
digest = hashlib.sha256()
calls = 0
def observe(*args, **kwargs):
    global calls
    a = orig(*args, **kwargs)
    calls += 1
    digest.update(str((a.shape, a.dtype.str)).encode())
    digest.update(memoryview(a))
    return a
C.synthesize = observe
if limit:
    load = C._load_gray
    @functools.lru_cache(maxsize=limit)
    def cached(self, path, w, h):
        a = load(self, path, w, h)
        a.flags.writeable = False
        return a
    C._load_gray = cached
t = time.monotonic()
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    rc = pytest.main(["-q", "-p", "no:cacheprovider", "tests/test_canvas_determinism.py"])
assert rc == 0 and calls == 12
print(digest.hexdigest(), round(time.monotonic()-t,3), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
      cached.cache_info().hits if limit else 0)
' "$size")
  read -r hash seconds kib hits <<< "$result"
  [[ $hash == "${reference:-$hash}" && $hash =~ ^[0-9a-f]{64}$ ]] || exit 1
  reference=$hash
  echo "capacity=$size seconds=$seconds peak_KiB=$kib hits=$hits identical=1"
done
