#!/usr/bin/env bash
# Profile an isolated pristine copy. Print timings only, no dataset-derived images.
set -euo pipefail
source "$(dirname "$0")/validation.sh"
PYENV=$HOME/miniconda/envs/vision-ad
validation_box "$(realpath "${1:?original run}/base")" data --ro-bind /usr/bin/nice -n 15 "$PYENV/bin/python" -c '
import cProfile, contextlib, io, json, pstats, pytest
p = cProfile.Profile()
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    rc = p.runcall(pytest.main, ["-q", "-p", "no:cacheprovider", "tests/test_canvas_determinism.py"])
if rc:
    raise SystemExit(rc)
stats = pstats.Stats(p)
rows = [(round(own, 4), round(cum, 4), n, name) for (file, line, name), (_, n, own, cum, _) in stats.stats.items()
        if "canvas.py" in file or own > 0.3]
assert any(name == "synthesize" for _, _, _, name in rows)
print(json.dumps(sorted(rows, reverse=True)[:16]))
'
