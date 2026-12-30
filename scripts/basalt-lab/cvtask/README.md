# cvtask reference harness for Basalt 0.12.0 (lab)

Re-runs the historical cvtask relay (`~/strata-poc/bench/cc/run_cc.sh`, 2026-12-21: Opus plan v2, six steps, one fresh
`claude -p` per step, automatic gate, up to 3 tries, auto-compact 150000, output cap 32000) against a **lab** copy of
the engine on `127.0.0.1:18080`, so that the result can be compared with the 0.10.0 runs (49/49 in 33.6 and 36.9 min).
Context and decisions: [BASALT-OPTIMIZATION.md](../../../BASALT-OPTIMIZATION.md).

| File | Role | Needs GPU |
| --- | --- | --- |
| `run_cvtask.sh` | The relay. No Git: accepted phases are file checkpoints. Refuses an existing folder and port 8080. Every agent runs in bubblewrap | Only a running lab server |
| `window_cvtask.sh` | One authorised window: stop production, lab engine with an ephemeral key, relay, **always** restore and verify production, then grade and report on CPU | Yes, exclusive |
| `grade.sh` | 49 hidden cases, own tests, repo suite, scope check, differential fuzz and production geometry, each in a no-network sandbox on copies | No |
| `report.py` | `report.json` / `report.md`: numbers only (no prompts, code or keys) | No |
| `runstats.py`, `tsline.py` | Per agent run: tokens, peak context, compactions, model time vs tool time from line arrival times | No |
| `fwd.py` | Byte relay: the sandbox has no network; its only way out is a Unix socket to the lab port | No |
| `fakes.py`, `test_cvtask.py` | CPU tests with a fake lab server and a fake `claude` (no inference) | No |

## Isolation of the agents

`bwrap --unshare-all --clearenv`: own network namespace (only loopback; `fwd.py` relays one port to the lab server),
private `/tmp`, `/run`, `/home`. Mounted: `/usr` and `/etc` read-only, the Claude Code binary, the test runner's Python
env (read-only), the workspace and a fresh config folder per agent run. Not mounted: `~/strata-poc` (hidden tests,
reference, earlier runs), this repo, `~/.claude*`, `~/.ssh`, the production key, the run's own `base/`, `logs/` and
`ckpt/`. Environment: only what Claude Code needs; no `ANTHROPIC_API_KEY`, so no paid fallback. The lab key is in the
agent's environment (Claude Code needs it); it only opens the lab server and is wiped when the window ends.

## Running

```bash
cd scripts/basalt-lab/cvtask
CVTASK_TEST_ROOT=/some/tmp python3 -m unittest -v test_cvtask    # CPU, ~8 min (the gate runs ./t several times)
DRY_RUN=1 bash window_cvtask.sh --authorised-gpu-window          # read-only preflight against live production
bash window_cvtask.sh --authorised-gpu-window                    # ONLY with a fresh, explicit authorisation
```

Run folders go to `~/basalt-cvtask-runs/<stamp>/` (`work/`, `base/` read-only, `ckpt/`, `logs/`, `grade/`) and
`<stamp>.window/` (engine log lines, memory samples, `window.json` with the restore checks). `base/` is read-only on
purpose: `chmod -R u+w` before deleting a run. `grade/` holds raw hidden-test and fuzz output: keep it private.
