# Mistral relay: long programming tasks on a real repository

`scripts/mistral-relay.py` brings the method measured in the lab (`BASALT-OPTIMIZATION.md`) to everyday work:

1. **Opus writes the plan** in a normal Claude Code session.
2. **Mistral implements it locally**, one fresh session per step, and every step must pass the project's tests.
3. **Opus reviews the result** before it is applied.

It uses production Mistral on `:8080`. It does not stop any service or need a GPU window. The server takes one request at a time, so
an Open WebUI chat waits while the relay works.

## Use

```bash
# 1. In a normal Claude Code session (Opus), with the prompt below: write the plan outside the repository or leave it uncommitted.
# 2. Check plan, sandbox and tests, without the model:
scripts/mistral-relay.py ~/projects/vision-ad ~/PLAN.md --check --ignore-dirty \
  --test "python -m pytest -q -p no:cacheprovider tests" --env-dir ~/miniconda/envs/vision-ad \
  --ro /data/vis-sandbox/datasets/mvtec_ad --ro /data/vis-sandbox/datasets/mvtec_ad2
# 3. The same command without --check runs it. Ctrl-C keeps the accepted steps:
scripts/mistral-relay.py --resume ~/mistral-relay/<run>
# 4. In a normal Claude Code session:  Follow ~/mistral-relay/<run>/REVIEW.md
# 5. Apply it, on a branch:
git -C ~/projects/vision-ad apply --index ~/mistral-relay/<run>/result.patch
```

| Option | Meaning |
| --- | --- |
| `--test CMD` | Runs the project's tests from its top folder. They must pass before step 1. |
| `--env-dir DIR` | Python or Node environment, read-only; its `bin/` goes first in `PATH`. |
| `--ro DIR` | Another folder the tests need, read-only, such as a dataset. |
| `--repo-ro NAME` | A Git-ignored folder of the repository, read-only, such as `node_modules`. |
| `--allow GLOB` | Only matching files may change (`*` also matches `/`). Without it, any file may. |
| `--tries 3`, `--step-timeout 45`, `--test-timeout 15` | Tries per step, and minutes. |

If a step is rejected in every try, the relay **stops** and keeps the last try as `logs/sN.rejected.patch`. Usually the plan is wrong or
too coarse: correct it and use `--resume <run> --plan <PLAN.md>`. Accepted steps are not repeated.

## The plan

Headings `## Step 1: title`, `## Step 2: title`, ... (`Paso` also works). Text before step 1 applies to all. A step whose title contains
`(no tests)` may finish without touching a test file. Prompt for Opus:

> Write PLAN.md for: <task>. A smaller local model will implement it, one fresh session per step, seeing only the repository, the plan
> and the notes of earlier steps. Use 3 to 8 steps under `## Step N: title` headings, each finished and tested on its own. For each
> step give the files, exact signatures and behaviour, every limit with its accepted and rejected value, and the tests to write with
> expected values worked out by hand. Say what not to touch. Leave no decision open.

Ask for the limits explicitly: in the lab the code was right, but Mistral's own tests missed most faults at numeric limits.

## What is checked, and what is not

After each step: the agent ended well, something changed, a test was added or edited, no original test file was deleted, only allowed files
changed, the hand-off has its entry, the server key is not in the files, and the tests pass in a throw-away copy.

Green tests are not proof of quality. The relay lists the existing test files that were edited, because weakening a test also turns it green.
**The review by Opus is part of the method.**

## Isolation

- The repository is only read. The work is a copy of its last commit in `~/mistral-relay/<run>/`; uncommitted changes are not included.
- Agent and tests run in bubblewrap without network, GPU, your home folder, or the repository's ignored files. The agent only reaches the
  Mistral server. The tests do not even have that.
- The agent sees the local server key, as in `claude-mistral.sh`. It has no Anthropic key, so nothing can be billed.
- Not supported: tests that need network, GPU, Docker or Git, submodules, and Git LFS files (they appear as pointers).

Run folders are never deleted. Remove old ones from `~/mistral-relay/` by hand.

First run with the real model (2026-12-31, toy repository, two small steps): both accepted first time in 2.7 min, and the agent tested the
1000/1001 limit named in the plan. It has not been used on a real task yet.

Tests of the relay itself, CPU only: `cd scripts && python3 -B -m unittest test_mistral_relay` (about 20 s).
