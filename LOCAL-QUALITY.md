# Local AI quality program

**2026-12-31 · Basalt 0.12.0.** [Batchtask reference](scripts/basalt-lab/results/2026-12-31/batchtask-4j.json) passed 437/437 private checks in one real run with 1110.905 s of agent attempts including public checks and 104.65 decode tokens/s. The four cvtask 4D submissions all passed 49/49, but the stricter [4G review](BASALT-OPTIMIZATION.md) yielded 6.5–8/10. The [Batchtask reviews](scripts/basalt-lab/results/2026-12-31/revision-batchtask-4j.md) scored 9.0 and 9.5/10. The second was a static review.

[Long24](scripts/basalt-lab/results/2026-12-31/long24-4d.json) passed 64/65 hidden tests in 6713 s at 113.86 decode tokens/s. The same reviewer scored 0.12.0 at 7.25/10 and 0.10.0 at 7.5/10 using a common rubric. Both failed the same table alignment case. One run per version, different validation schedules and a deliberate interruption on 0.10.0 limit the comparison. The target of 135–150 tokens/s with sustained quality of at least 9.5/10 remains unmet. See the [final decision](BASALT-OPTIMIZATION.md#cierre-definitivo-del-plan--31-de-diciembre-de-2026).

Goal set by the user on 2026-11-29: a local AI that handles repo analysis, document and diagram
generation (e.g. an interactive HTML architecture diagram) and programming, at a quality close to
Opus 5.5, **with the current hardware**. Buying RAM, a GPU or other chips is ruled out.

Realistic target: Opus-level quality is not expected on 16 GB VRAM + 64 GB RAM. The program measures
how close each change gets and keeps the best combination. Everything here was measured on the RTX
5060 Ti host with Strata (`strata:sm120-vision`, 128k / `PARALLEL=1`) unless stated.

Artifacts from 2026-11-29: `~/strata-poc/bench/html-2026-11-29/` (HTML, logs, per-turn CSV).

## Findings so far (2026-11-29)

### Same task, four ways: "review the vision-ad repo and generate an interactive HTML architecture diagram"

| Run | Time | Model calls | Output tokens | Result |
| --- | --- | --- | --- | --- |
| Opus 5.5 (cloud, reference) | minutes | — | — | Complete, correct, themed page: https://claude.ai/artifact/6rd9zd6JcjGWYzqVuzzoVH |
| Claude Code + `claude-local.sh -p` (`cc-local-html/`) | 28 min, killed | 46 | 106 K | 39 KB, good design and content in 3 of 6 tabs; 3 tabs, the main view's nodes/edges and all JavaScript left as placeholders |
| Aider, thinking on (`aider-thinking/`) | 8 min | 1 | 32 K (cap) | Nothing saved: 21 K reasoning tokens + 10 K of HTML hit `max_tokens` |
| Aider, thinking off (`aider-nothink/`) | 3 min 36 s | 2 (answer + lint fix) | 11.8 K | Complete, valid, clickable, but low quality: misplaced arrows, invisible legend, missing components. User verdict: "very low quality" |

Earlier the same day a Markdown/Mermaid version through `claude-local.sh -p` (`cc-local-md/`) had a
good file after ~17 min and kept verifying until the 45-min timeout (159 tool calls).

### Why each failed

- **Claude Code writes files as JSON tool calls.** The whole file content is escaped inside the call.
  At ~3 bits per weight the model broke the JSON in 5 of ~12 large `Write`/`Edit` calls
  (`InputValidationError ... could not be parsed as JSON`). 15 turns with 3-8 K output tokens took
  78 % of the run (1286 of 1648 s); 6 hit the 8192-token cap set by the launcher. A compaction at
  80 K tokens (21:11) lost the thread.
- **Aider edits in plain text** (fenced whole-file or SEARCH/REPLACE blocks), so no JSON errors at all.
- **Reasoning eats the output budget on single-shot generation.** With thinking on, 66 K characters
  of planning came before the file.
- **Thinking off finishes but lowers quality.** Layout and SVG geometry are where it fails most.
- **Aider sent `temperature: 0`.** Strata applies the model card's sampling when a request sends none
  (thinking: temperature 1.0, top_p 0.95, top_k 20; non-thinking: 0.7 / 0.8 / 20, presence_penalty
  1.5; see `serve/test_model_card_sampling.py` in the container), but an explicit 0 is greedy. Greedy
  decoding on a reasoning model favours loops. Claude Code sends no temperature (or 1). **Not yet
  re-tested with card sampling.**

### Thinking controls on Strata (tested 2026-11-29)

| Sent to | Field | Effect |
| --- | --- | --- |
| Strata `/v1/chat/completions` | `chat_template_kwargs: {"enable_thinking": false}` | Reasoning off (13 output tokens vs 118 for a one-line function) |
| Strata | `reasoning_effort: "low"` | Reasoning reduced (42 tokens) |
| Strata | `reasoning_budget: 0` | Ignored |
| ccr (Anthropic format) | `thinking: {"type": "disabled"}` | ccr forwards `reasoning: {enabled: false}`; **Strata ignores it** (110 tokens) |
| ccr | `thinking: {"type": "enabled", "budget_tokens": 1024}` | ccr forwards `reasoning: {effort: "low"}`; reduced (87 tokens) |

So a local Claude Code session through ccr always reasons. To turn reasoning off, talk to Strata
directly.

### Strata engine settings in production

`--kv int8 --kv-resident 32768 --spec 4 --spec-min-p 0.5 --mtp ... --expert-cache auto --prefill auto
--max-context 131072`, vision on CPU (16 threads). Read from `/data/state/strata/launch/docker.json`
inside the container (the host copy is root-only).

### Per-turn latency and throughput

`scripts/ccr-turn-stats.py <ccr-log> [HH:MM:SS-from] [HH:MM:SS-to] [--csv out.csv]` prints TTFT,
end-to-end time, prefill and decode t/s per request from a ccr log (`LOG: true`). llama.cpp backends
report a prefill/decode split; for Anthropic only wall-clock values exist, so decode t/s is estimated
as output tokens / (end − first token). The Anthropic path is untested (key disabled).

| Run | TTFT p50 / p90 | Decode t/s p50 | Prefill t/s p50 | Prompt / turn p50 |
| --- | --- | --- | --- | --- |
| Claude Code local, HTML task (46 turns) | 4.6 / 7.9 s | 71 | 367 (new tokens) | 48 K (94 % cached) |
| Aider thinking on via ccr (1 turn) | 25.3 s | 71 | 1467 | 37 K (cold) |
| Aider thinking off, direct (2 turns) | — | ~64 (estimated) | — | 35 K / 47 K |

Cloud comparison measured so far is task-level only (agent benchmark, Nov 2026): Sonnet 4.6 easy 57 s
vs local 258 s; hard 456 s vs local 1008 s, same 7/7 and 21/22.

## Tools installed for the program

- **Aider 0.86.2** in conda env `~/miniconda/envs/aider` (Python 3.12; the system Python is 3.14).
  Not on `PATH`: run `~/miniconda/envs/aider/bin/aider`.
- Direct-to-Strata settings (`aider-nothink/.aider.model.settings.yml`): model
  `openai/qwen3.8-flash-next-iq3_xxs`, `OPENAI_API_BASE=http://127.0.0.1:8080/v1`,
  `OPENAI_API_KEY` from `~/strata-poc/strata.env`, `extra_params.extra_body.chat_template_kwargs`.
  A metadata file declares 131072 input tokens and the output cap. Use `--no-show-release-notes`
  (otherwise it opens a browser) and `--no-auto-lint` (the HTML lint pass rewrote the whole file).
- Through ccr: model `anthropic/local,qwen3.8-flash-next-iq3_xxs`, `ANTHROPIC_API_BASE=http://127.0.0.1:3456`,
  `ANTHROPIC_API_KEY` = router APIKEY. Measurable with `ccr-turn-stats.py`, but reasoning cannot be
  turned off.
- Aider does not explore a repo by itself. Pass context with `--read` (2026-11-29: README, CLAUDE.md,
  `docs/01-08`, `docker/compose.yml`, ~120 KB / ~35 K tokens).

## Plan (next session)

### Lever 1: free changes, current model

1. Done 2026-11-29: stepwise completion of the `cc-local-html` file with Aider (thinking on, diff format, 7 steps), the best local result so far;
   see "Stepwise completion run" below.
2. Card sampling for Aider: stop sending `temperature: 0` (`use_temperature: false` in the model
   settings) and repeat the best configuration.
3. Templates made once with Opus: a reusable interactive-diagram page (layout, theme, renderer, detail
   panel) whose content is a JSON the local model fills in. Layout and geometry, the local model's
   weakest area, then come from fixed code.

### Lever 2: other models that fit the current hardware (download only)

Production model: `Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS` (ISTA-DASLab pruned build, 76 GB). Sizes read
from the Hugging Face API on 2026-11-29:

| Candidate | Size | Why |
| --- | --- | --- |
| `ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF`, `IQ1_M` | 58.4 GB | Same producer as production, coding-tuned. Authors report 79.2 vs 82.8 (BF16) on SWE-bench Verified for the ~1.89 bpw build. Smaller, so more of it fits in RAM |
| `unsloth/Qwen3.8-Flash-Next-GGUF`, `UD-Q2_K_XL` (or `UD-IQ2_XS`, 75.8 GB) | 79.6 GB | Full model, not pruned, dynamic ~2-bit. Unsloth reports agentic results for its quants on DeepSWE, not SWE-bench |
| `AtomicChat/Qwen3.8-Flash-Next-GGUF`, `AD-3.84bpw-IQ4_XS` | 84.9 GB | Highest precision. Above 80 GB: works only if Strata streams the rest from disk. Highest risk |

Smaller families that fit in 16 GB (gpt-oss-20b, Qwen3-Coder-30B-A3B, Devstral Small) are clearly
smaller than production and are not expected to beat it.

Cost per candidate: 60-85 GB download (464 GB free on `/`), ~15 min Strata pack build on first launch
(`engine_ready_s` was 946 s), 1-1.5 h of tests. Strata runs one model at a time, so **Open WebUI
family chat is down during each model test**; restore production afterwards. A new model needs its
own `MODEL_PATH` mount and `MODEL=` name in the container recipe (see `drive_family.sh`).

**Decisions:** the user approved the downloads on 2026-11-29 and stopped them for the night (see "Download state"). Strata downtime for model tests still to schedule;
the user offered to run them at night.

### Lever 3: a fixed evaluation suite

- Programming: `~/strata-poc/bench/run.sh strata easy|hard`, 2-3 runs each (one run per case is too
  noisy: hard was 0/22 then 21/22 on 2026-11-29). `run.sh` overwrites `runs/strata-<task>*`, so copy
  results out after each run.
- Generation: the vision-ad interactive HTML diagram, scored with an explicit rubric (correct
  content vs the docs, working interactivity, no overlapping layout, completeness, theme), against
  the Opus 5.5 reference artifact above.
- Record per-turn latency with `ccr-turn-stats.py` where the run goes through ccr.

## Stepwise completion run (2026-11-29, 21:47-22:28) — best local result so far

Input: the incomplete `cc-local-html` file (39 KB). Aider, thinking **on**, `diff` (SEARCH/REPLACE)
edit format, direct to Strata, `max_tokens: 40000`, `--no-auto-lint`, the 11 docs as `--read`, one
aider call per step. Script, logs, final HTML and screenshots: `~/strata-poc/bench/html-2026-11-29/aider-steps/`.

| Step | What | Time | Sent / received | Applied |
| --- | --- | --- | --- | --- |
| 1 | Nodes, edges and labels of the main "Procesos" view | 477 s | 51 K / 27 K | yes |
| 2 | "Ruta fría" tab (artifact chain + coldpath table) | 378 s | 55 K / 21 K | yes |
| 3 | "Canales IPC" tab (channels + OPC UA tags) | 111 s | 59 K / 5.5 K | yes |
| 4 | "Límites" tab (one card per boundary) | 119 s | 61 K / 5.3 K | yes |
| 5 | Footer with sources | 62 s | 62 K / 1.4 K | yes |
| 6 | JavaScript: tabs, click → detail panel, highlight, reset; DETAILS for 2 views | 597 s | 63 K / 36 K | yes |
| 7 | DETAILS for the other 4 views | 702 s | 70 K / 36 K | yes |

Total 41 min, 7/7 edits applied, no failed SEARCH blocks. Result: 121 KB, valid HTML (no unclosed
tags), `node --check` passes, 6 tabs with content, 120 `data-id`s and 120 DETAILS entries. Step 7
found that step 6 read `d.p` while its own entries used `text`, and added a `get p()` alias itself.

Runtime check (headless Chrome, a script that clicks every `data-id` in every tab): 140/140 clicks
show a detail panel, tabs switch, every reset empties the panel, 0 JavaScript errors.

Visual check (screenshots per tab): close to the Opus reference in structure and content. Remaining
defects: in "Procesos" some edge labels are clipped against boxes (`eTri…`, `mpc`) and `model.plan`
overlaps `capsules`; a few long orthogonal edges cross; the boundary-card title buttons in "Límites"
render with the browser's default button style. Content claims match the docs (it also repeats the
docs' P100-era facts, e.g. "TRT 8.6.1 is the last branch for SM 6.0").

Conclusion: with this model, quality comes from **decomposition + plain-text edits + thinking on**.
Small, well-specified steps each fit in the output budget, so reasoning can stay on. Next: card
sampling (Aider still sent `temperature: 0` here), a geometry-fix step, and the same pipeline on the
candidate models.

## Opus 5.5 on the same task (2026-11-29, 22:34-22:41)

A fresh Claude Code session (`claude -p --model claude-opus-5-5`, claude.ai subscription login, no
`ANTHROPIC_*` env), with the **same prompt and flags** as the `cc-local-html` run: read-only access to
vision-ad, the same allowed read-only Bash commands, `--disallowedTools Agent`, `acceptEdits`,
`--max-turns 80`. Results: `~/strata-poc/bench/html-2026-11-29/opus-5.5/`.

| | Opus 5.5, one shot | Local: Claude Code run + 7 Aider steps |
| --- | --- | --- |
| Wall time | **6.8 min** | 28 min (CC, killed) + 41 min (Aider) ≈ 69 min |
| Who planned the work | the model alone | the 7 step prompts were written by Opus in this session |
| Turns / output tokens | 35 / 46 K | 46 + 7 / 106 K + 131 K |
| Cost | $2.18 API-equivalent (subscription) | 0 API (electricity only) |
| Size | 49 KB | 121 KB |
| Valid HTML, JS syntax | yes, yes | yes, yes |
| Click test | 22/22 nodes, 20/20 edges, 13/13 cycle steps, 9/9 boundary cards, 6 latency rows; 0 JS errors | 140/140 elements in 6 tabs; 0 JS errors |
| Views | Explore, cycle step by step (prev/next/play, highlights the path), boundaries, latency | Processes, cycle, orchestrator M1-M5, cold path, IPC channels, boundaries |
| Extras | zoom/pan, light/dark toggle, hover tooltips, links between side panel and diagram | — |
| Visual defects | text overflowing 4 boxes (Triton, model repo, runs, console_hmi); a bundle of edges between host and containers with labels on the lines; parallel edges behind runs/hmi.db; ~170 px empty band above the diagram; tiny text in narrow windows | clipped edge labels, `model.plan` overlaps `capsules`, crossing edges, default-styled buttons |
| Self-verification | could not run Chrome/node (10 permission denials); said so in its final answer | — |

Verdict (judged by Opus, so biased; objective checks above): Opus's page is the better product —
better interaction design (animated cycle, zoom, theme) — in a tenth of the time and with no outside
help. Layout quality is closer than first reported: both pages have overflowing or clipped text and
crossing edges.

**The user's "it does not render" (2026-11-29) was not the page.** In the desktop Chrome 158
(Wayland, GPU-accelerated on the RTX 5060 Ti, driver 580.178.04) the Opus page showed large black or
blank rectangles over the diagram and side panel. The DOM was correct, there were no console errors,
headless Chrome with `--disable-gpu` rendered it fine, the black area moved when layers were hidden,
and `google-chrome --disable-gpu` fixed it for the user. The local page did not trigger it (simpler
SVG, no zoom/transitions). See the Chrome GPU entry in CLAUDE.md "Known problems". The local page has **more content** (six tabs incl.
orchestrator internals, cold-path chain and the OPC UA tag table) and passes every functional check,
but its layout is rougher and it only got there because Opus decomposed the task. Local is now
"usable with a planner"; it is not yet "Opus-like on its own".

## Download state (updated 2026-12-13)

- `~/strata-poc/models/ISTA-CODER-IQ1_M/`: complete and verified (part 1 sha256 `bfa3644d…`; part 2 is a
  hard link to production's identical part 2). `download-candidates.sh` now takes `ista|unsloth|all`
  and handles non-LFS files.
- `~/strata-poc/models/UNSLOTH-UD-IQ2_XS/`: not downloaded.
- **Deleted on 2026-12-20:** `~/strata-poc/models/flint/Flint-v1.1-NVFP4.gguf` (22.6 GB) and `~/strata-poc/models/gpt-oss-20b/gpt-oss-20b-MXFP4.gguf`
  (12.1 GB), from `ggml-org`, sha256-verified by `~/strata-poc/models/dl-ggml.sh <repo> <file> <dir>` (curl, resumable).
- **Deleted on 2026-12-20:** `~/strata-poc/models/mistral5-nano/` (53.4 GB), see "Mistral 5 Nano on llama.cpp (2026-12-20)".

## Benchmark program 2026-12-13 (Coder model, 1M context, agent coordination)

The user took the family service down for the day to validate the setup for long programming and
computer-vision tasks: 1M context, precise agent coordination with context hand-off, graded by an
adversarial evaluator (an Opus subagent that never shares its material with the implementers).
Everything lives in `~/strata-poc/bench/`; private grading material in `~/strata-poc/bench-private/`.

**Accidental reboot at 15:28.** After it, `strata.service` started **production** Strata (IQ3_XXS,
128K) on the same port, not the test container. So the runs marked *(prod)* below used the production
model, not the Coder. They are kept as valid production data; the Coder reruns are in "Rerun and final KPIs (2026-12-19)".

### Model under test

[`ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF`](https://huggingface.co/ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF)
IQ1_M (58.4 GB), Strata families `coder`. Containers (same recipe as production, image `strata:sm120-vision`):
`strata-coder` (256k, `PARALLEL=2`; Strata warns only 1 slot fits) and `strata-coder-1m`
(`CONTEXT=1m`, `PARALLEL=1`, ready in 195 s, 15.5 GB VRAM, 14 GB RAM free). Strata: trained for 256K;
512K and 1M use experimental RoPE scaling. Model id `qwen3.8-flash-next-coder-iq1_m`.

### Block 1: agent harness (`run.sh strata easy|hard`, Claude Code straight to Strata, `strata-coder`)

| | Run 1 | Run 2 |
| --- | --- | --- |
| Easy, hidden tests | 7/7 in 275 s | 7/7 in 205 s |
| Hard, hidden tests | **22/22 in 930 s** (first ever 22/22) | 21/22 in 1081 s (usual `test_s3_expired_lease…`) |

No announce-and-stop in 4 runs. Decode 43.5 t/s at `PARALLEL=2` (production: 58.7 at 1 slot).
Results: `~/strata-poc/bench/runs/coder-iq1m-2026-12-13/`.

### Block 2: long context (`bench/longctx/longctx.py`, needles at 5/25/50/75/95 %, one run per size)

| Container | Real tokens | Score | Time | Prefill |
| --- | --- | --- | --- | --- |
| 256k | 34K | 4/4 answerable | 106 s | 1290 t/s |
| 256k | 67K | 5/5 | 56 s | 1627 t/s |
| 256k | 128K | 5/5 | 87 s | 1686 t/s |
| 256k | 213K | 5/5 | 153 s | 1581 t/s |
| 1m | 432K | 5/5 | 322 s | 1419 t/s |
| 1m | 682K | 4/5 (multi-hop Q3 stopped at hop 1) | 567 s | 1221 t/s |
| 1m | 899K | 5/5 | 845 s | 1101 t/s |

### Block 3/4: computer-vision coding task (`bench/cvtask/`)

`SPEC.md` (written by the adversary): new `vsx/segment.py` for vision-ad (bilinear upsample with
half-pixel alignment, per-tile gaussian, max-fusion, 8-connected segmentation, canonical ordering,
validation). Grading: 49 hidden tests, differential fuzz against a private reference (15,000
power-of-two-cell cases + 6,000 odd-cell cases), probes, production geometry (30 tiles, 5328x4608),
rubric 0-10. Drivers:

- `run_local.sh <dir>`: local model plans `PLAN.md`, then one Aider call per step (diff format,
  `use_temperature: false`, `--auto-test`), `PROGRESS.md` as the hand-off.
- `run_multi.sh <dir> [max_steps] [review_rounds]`: roles in fresh contexts talking only through files
  (planner, one implementer per step, optional local reviewer + fixer), strict rules in every prompt
  (literal SPEC formulas, no dead code, independent test oracles, public-API tests, honest hand-off),
  and an **orchestrator gate** after each step: tests green, test count went up, the step's
  `## Step N` entry exists in `PROGRESS.md`, every backticked test name exists. A failed gate re-runs
  the step once with the findings. Env: `PLAN_FILE` (use a given plan, e.g. Opus's), `EFFORT_PLAN`,
  `EFFORT_STEP`, `EFFORT_REVIEW` (Aider `--reasoning-effort`), `MODEL`, `EXTRA_PARAMS`. Per-run
  `coord.tsv` lists every agent run with rc, seconds and gate result.

| Run | Local model | Plan | Wall time | Paid tokens | Local sent / received | Fuzz mismatches (p2 / odd) | Prod. runtime | Score |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `work-coder` (`run_local.sh`) | Coder IQ1_M | local, 9 steps | 1 h 36 min | 0 | 541k / 282k | 0 / 235 | 7-9 s | 9.0 |
| `work-multi-v1` (`run_multi.sh`, 2 empty review rounds) | Coder IQ1_M | local, 9 steps | ~2 h 03 min (~1 h 15 min useful) | 0 | 511k / 374k | 27 / 36 (axis order, not penalised) | 1.2-2.4 s | **10** |
| `work-multi` (+ fix with recovered review) | Coder IQ1_M | local | +13 min | 0 | 592k / 410k | 27 / 36 | 4-5 s | 9.5 |
| `work-fast` *(prod)* | IQ3_XXS | local, medium effort for steps | 1 h 05 min | 0 | 730k / 211k | not graded: 48/49 hidden | - | - |
| `work-hybrid` *(prod)* | IQ3_XXS | Opus v1, 7 steps, 3,276 words | ~52 min | 81.8k | 240k / 163k | 27 / 36 | 1.4-2.5 s | 9.0 |
| `work-hybrid2` *(prod)* | IQ3_XXS | Opus v2, 6 steps, 1,669 words | ~50 min | 70.6k | 259k / 167k | **0 / 0** | 1.4-2.5 s | 9.5 |
| `work-opus` | - (Opus 5.5 alone, Claude Code) | Opus, 8 steps | ~4 min | ~89k | 0 | 0 / 0 | 1.5-2.8 s | **10** |

All runs passed 49/49 hidden tests except `work-fast`. Findings:

- **The gate and the strict rules are what raised local quality** (9.0 to 10). The local reviewer made
  the code worse: one false positive (vectorised upsample replaced by a per-row loop, 2.5x slower,
  identical output) and one spec divergence (`ValueError` on overflow of valid input). Do not use a
  local review round with this model, or only accept review items that come with a failing test.
- **Coordination failures found were all in the orchestrator**, now fixed in `run_multi.sh`: the test
  counter read pytest's `-q --collect-only` output wrong (always 0); Aider printed the review in chat
  instead of editing `REVIEW.md` (now recovered from the log's last fenced block, or the run stops);
  a step whose edit never landed passed the gate (now: `## Step N` entry and test-count increase required).
- **Reasoning effort:** on a short prompt (production model) `high` gave 6,333 tokens / 100 s,
  `medium` 1,366 / 15 s, `low` 1,086 / 12 s. On the real task medium halved reasoning per step but
  caused more mistakes, fix loops and gate retries: -12 % time, and a real defect reached the end
  (`fuse_tiles` accepted a negative `sigma`). Keep high reasoning for implementers.
- **Hybrid (Opus plans, local implements):** about 30 % less time and local tokens than all-local,
  0 retries. But the plan cost 70-82k paid tokens against ~89k for Opus doing the whole task, because
  most of Opus's tokens are reading SPEC and context. For a task this size, Opus alone is better.
  The hybrid only pays off when implementation is much larger than the spec (not yet measured).
- **Time is bounded by decode speed:** ~200k generated tokens (about 90 % reasoning) at 50-60 t/s.
- The adversary's next-plan advice (plan v3): ~1,200 words, signatures and choices only, no code
  bodies, 5 steps, plus a hygiene line ("private helpers take validated inputs and never call public
  functions; no guards for impossible states; no step changelog in docstrings").

### Other models (setup)

Web research 2026-12-13 for 16 GB VRAM + 64 GB RAM: Recursive Flint v1.1 (40B MoE, 2.5B active,
vendor SWE-bench Verified 74.2 %, slows down at long context), gpt-oss-20b (MXFP4, vendor 60.7 %,
fits in VRAM), Qwen3.8-27B (only 16-32K context on 16 GB, rejected), Devstral Small 2 (tight).
Engine: llama.cpp `5dbb191` (2026-12-13) built for sm_120 with CUDA 13 in a container, in
`~/llama.cpp-sm120` (the old `~/llama.cpp` sm_60 build is untouched):

```bash
# image llamacpp-build:cuda13 = nvidia/cuda:13.0.0-devel-ubuntu24.04 + cmake/build-essential (es mirror)
docker run --rm -u $(id -u):$(id -g) -v ~/llama.cpp-sm120:/src -w /src llamacpp-build:cuda13 bash -c \
  "cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=120 -DGGML_NATIVE=OFF -DLLAMA_CURL=OFF \
   -DCMAKE_EXE_LINKER_FLAGS='-Wl,--allow-shlib-undefined' \
   -DCMAKE_SHARED_LINKER_FLAGS='-L/usr/local/cuda/lib64/stubs -lcuda' && cmake --build build -j32 --target llama-server llama-bench"
```

`~/strata-poc/bench/llamacpp-serve.sh <alias> <gguf> [args]` serves it on `127.0.0.1:8080` with
Strata's API key, so the drivers need no change (stop Strata first). `--no-mmap` is no longer a flag.
gpt-oss-20b with `-ngl 99 -c 131072` runs out of VRAM (KV 3 GB, the desktop holds ~1.2 GB); with
`-ctk q8_0 -ctv q8_0` it fits (14.9 GB): **decode 114 t/s, prefill 4,635 t/s on 25K tokens** (production
model: ~58-63 and ~1,550). Pass `chat_template_kwargs.reasoning_effort` for gpt-oss (`EXTRA_PARAMS`).

The queue planned for that night died at 19:42 when the host was rebooted. It was rerun on 2026-12-19:
see the next section.

### Rerun and final KPIs (2026-12-19)

`~/strata-poc/bench/cvtask/queue_rerun.sh` ran 05:43-13:44 as the transient unit `cvqueue.service`
(`sudo systemd-run --uid=alex`: independent of the terminal, killed by a reboot). It is resumable
(finished runs are skipped), stops production Strata and restarts it from an EXIT trap. Log: `queue.log`.

Harness fixes in `run_multi.sh` made before or during the queue:

- The run aborts (rc 9) if `:8080` does not serve `$MODEL`, checked around every agent run. This is what
  let the 2026-12-13 hybrid runs hit the production model unnoticed.
- A retry after failing tests now gets the last 60 lines of the traceback, not just the last pytest line.
- The gate accepts a bullet or a heading as the hand-off entry (`^[#*-]+ *\**Step N\b`). The prompt never
  asked for a heading. `work-gptoss` ran with the older check; it cost one needless retry (~3 min).

| Configuration | Run | Wall time | Paid tokens | Local sent / received | Hidden | Failed agent runs | Fuzz (p2 / mixed) | Prod. runtime | Score |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Opus 5.5 alone | `work-opus` | ~4 min | ~89k | 0 | 49/49 | - | 0 / 0 | 1.5-2.8 s | **10** |
| Coder + Opus plan v1 | `work-coder-hybrid1` | **38 min** | 81.8k | 201k / 116k | 49/49 | **0 of 7** | 27 / 36 | 1.3-2.0 s | 9.5 |
| Production + Opus plan v2 | `work-hybrid2` | 48 min | 70.6k | 259k / 167k | 49/49 | 0 of 6 | 0 / 0 | 1.4-2.5 s | 9.5 |
| Coder + Opus plan v2 | `work-coder-hybrid2` | 62 min | 70.6k | 367k / 181k | 49/49 | 1 of 7 | 0 / 0 | 1.3-2.1 s | 9.5 |
| Production + Opus plan v1 | `work-hybrid` | 48 min | 81.8k | 240k / 163k | 49/49 | 0 of 7 | 27 / 36 | 1.4-2.5 s | 9.0 |
| Coder + local plan, medium steps | `work-coder-fast` | 48 min | **0** | 513k / 142k | 49/49 | 2 of 9 | 0 / 0 | 1.2-1.8 s | 8.5 |
| Production + local plan, medium steps | `work-fast` | 65 min | 0 | 730k / 211k | 48/49 | 6 of 14 | not graded | - | - |
| Flint + Opus plan v2 | `work-flint` | 210 min | 70.6k | 654k / 289k | 49/49 | 12 of 12 | 0 / 0 | **62 s** | 7.5 |
| gpt-oss-20b + Opus plan v2 | `work-gptoss` | 107 min | 70.6k | 772k / 355k | 47/49 | 8 of 12 | 12,022 / 5,297 | 3.1-3.8 s | 5.5 |

Wall time here is the driver's own; with an Opus plan, add the few minutes of planning (the ~52 and
~50 min in the 2026-12-13 table include it). "Mixed" is the set that table calls "odd": its cell sizes
are 1, 2, 3, 4, 5 and 7. The 27 / 36 cases are 1-ULP differences from plan v1's axis order, which SPEC
leaves open, so they are not penalised. gpt-oss failed runs exclude heading-only rejections.

Speed (`bench/probe.py`, streaming, one request):

| Model | Decode, short prompt | Prefill, ~30K prompt | Decode at ~30K |
| --- | --- | --- | --- |
| Production IQ3_XXS | 70.1 t/s | 1,564 t/s | 58.1 t/s |
| Coder IQ1_M (1M container) | 56.5 t/s | 1,535 t/s | 44.0 t/s |
| gpt-oss-20b | 99.7 t/s | 4,391 t/s | 76.3 t/s |
| Flint NVFP4 | 53.2 t/s | 339 t/s | 45.4 t/s |

Findings:

- **gpt-oss-20b: rejected.** It hit the 32,000-token output limit in 5 of 12 runs, so it was slower
  despite the fastest decode. `upsample_map` rejects cell sizes that are not powers of two, `peak_xy`
  holds NumPy ints, and 11 of its 60 own tests fail. `PROGRESS.md` names 6 tests that do not exist.
- **Flint: rejected in this setup.** Steps 1-4 landed nothing in 8 attempts; one call in step 5 wrote
  the whole module. Values are correct, but per-pixel Python loops take 62 s on the production canvas
  (limit 30 s). It hit the output limit 8 times. It also leaked tool-call and edit-format text, so part
  of the failure may be its fit with Aider's diff format.
- **Coder: a valid implementer.** 49/49 in all three runs. In `work-coder-fast` the one failing own test
  has a wrong expectation (`test_segment_view_nondefault_gsd_mm_area_mm2`); the code is right.
- **The hybrid saves only 8-21 % of paid tokens** against Opus alone, at 10 times the wall time or more.
- The adversary regraded `work-hybrid2` as calibration and got the same result (9.5).

Recommendation: Opus alone for tasks of this size; Coder with a local plan when no paid tokens may be
spent (Open WebUI is down meanwhile); keep IQ3_XXS in production (faster decode, no clear Coder advantage).

Limits: one run per configuration, so half-point and ~10 min differences are noise. Block 2 covers
retrieval up to 899K tokens, and the next section has the first coding run at that length.

### Coding with ~880K tokens of context, first test (2026-12-19)

`~/strata-poc/bench/ctx1m/` (`TASK.md`, `build.py`, `run_ctx.sh`, `queue.sh`, `grade.sh`); hidden tests and
reference in `~/strata-poc/bench-private/ctx1m/`. Task: `vsx/panel_report.py`, which turns detections from
three cameras into a graded, sealed panel report. Five steps, a fresh Aider agent each, the whole
`CORPUS.txt` in every prompt, hand-off in `PROGRESS.md`. The rules are in small files at 2-97 % depth of
2.92 M characters. The control has only those files. Model: Coder IQ1_M on `strata-coder-1m`. One run each.

| | Control (`small1`) | Full context (`full1`) |
| --- | --- | --- |
| Prompt, measured by the engine | 7.8-15.4K tokens | 879-912K tokens |
| Hidden tests | 46/46 | 43/46 (one defect, counted three times) |
| Audit (functions that use a deprecated helper) | 9/9, 0 false | 9/9, 0 false |
| Gate rejections | 2 of 7 agent runs | 0 of 5 |
| Wall time | 36 min | 66 min |
| Decode, long replies | 56-62 t/s | 46-48 t/s |
| Adversary: correctness / code / tests / hand-off | 9.5 / 9 / 8 / 8.5 | 7 / 7 / 5 / 4 |

- **The defect is serious and is not a recall failure.** A critical panel must always be rejected. The
  model found the rule and coded it correctly, wrote two tests with wrong expected values, and when they
  failed it quoted the rule again and changed the *code* to satisfy its tests. The next agent saw the
  conflict and kept it, partly because the prompt said to keep earlier work intact. The gate only checks
  that the agents' own tests pass, so it passed. `PROGRESS.md` still claims that the rule is applied.
- Loading the context takes ~13 min (1,108 t/s). Later steps reuse 861,696 tokens if the prompt prefix does
  not change. Step 5 read everything again, probably because the driver left out `--test-cmd`, which Aider
  writes into its system prompt.
- **What it supports:** in one run the model found and applied rules from ~20 small, clearly labelled files
  spread over the whole depth. **What it does not:** "a task that *uses* 880K tokens" (only 0.5 % of the text
  was needed), no loss against a short context, or any success rate.
- The reference had a bug of its own: pairs exactly 2.4 mm apart were kept because of float subtraction.
  Both runs handled them correctly. It does not change the counts above.

### Harder long-context test (2026-12-20)

`~/strata-poc/bench/ctx1m2/`, private part in `~/strata-poc/bench-private/ctx1m2/`. Model: Coder IQ1_M on
`strata-coder-1m`. Ran 08:10-14:21 as the transient unit `ctx1m2.service`. Design:

- **Rules hidden in ordinary files:** sections inside the vision-ad docs and reports, docstrings, YAML. The
  task names no paths. Distractors: rules of another line, older decisions, a draft recipe, a bench rig table.
- **File order shuffled per seed**, so every run has the rules at other depths.
- **Audit over real code:** 29 functions in 21 files that call `np.ascontiguousarray`.
- **Prompts:** recorded rules outrank the agents' own tests and earlier work. After step 5 come an
  independent reviewer and a fixer; `panel_report.pre_review.txt` lets their effect be measured.

| Run (number = seed) | Prompt | Wall time | Hidden tests | Audit, of 29 | Failed agent runs | Adversary: correctness / code / tests / hand-off / audit |
| --- | --- | --- | --- | --- | --- | --- |
| `full1` | 756-775K | 118 min | 48/48 | 17 + 116 false, invalid JSON | 3 of 7 | 9.5 / 8.5 / 8 / 5 / 1 |
| `full2` | 771-785K | 79 min | 46/48 | 19, 0 false | 1 of 6 | 7 / 7.5 / 6 / 7 / 6.5 |
| `reduced1` | 142-158K | 61 min | 48/48 (46 before review) | 28, 1 false (added by the fixer) | 0 of 7 | 9.5 / 8.5 / 8 / 8 / 9.5 |
| `reduced2` | 142-157K | 64 min | 48/48, **but has a defect** | 27, 0 false | 1 of 6 | 8.5 / 8.5 / 6 / 7 / 9 |
| `reduced3` | 142-160K | 49 min | 48/48 | 25, 0 false | 1 of 6 | 9.5 / 8.5 / 8 / 7.5 / 8.5 |

Prompt sizes are Aider's estimates. `full3` was skipped because it did not fit in the time limit.

- **Two rules were broken, in both arms.** `full2` and `reduced1` (before its review) put off-panel findings
  last instead of first. `full2` and `reduced2` compare the raw distance with 2.4 mm instead of rounding it
  first, so a pair 2.4002 mm apart counts twice. The hidden tests miss the second one
  (`test_dup_distance_rounded` only checks float noise); the adversary's fuzzing found it.
- **Reviews were lost in delivery in 4 of 5 runs.** The reviewer wrote `REVIEW.md` as a whole file instead of
  a SEARCH/REPLACE block, Aider dropped it, and the driver neither kept nor retried it, so the fixer never
  ran. This is a harness fault that also happens at 150K. The lost reviews of `full2` and `reduced2` named
  the real defects: with all reviews applied, all five modules match the reference in the fuzzing.
- **Exhaustive audits are not reliable at ~775K tokens:** 17-19 of 29, against 25-28 at ~150K. In `full1` the
  first try claimed the audit was done and left the file empty. Use a search tool for inventories.
- **Not proven: that length is the cause.** In the reduced arm every `third_party` file contains a target; in
  `full1`, 185 of 203 do not, so target density changes too. With 2 against 3 runs the smallest possible
  one-sided p is 0.10. No effect on rule-following in code was seen, but the sample could miss a large one.
- **Cost of the long context:** 98 min on average against 58, probably inflated: the engine dumped core at 08:18,
  during step 1 of `full1` (1,715 s against 1,197 s in `full2`), and kept serving afterwards. The cause is unknown.
  The 44 GB dump was deleted; `strata-coder-1m` was recreated with the same settings plus `--ulimit core=0`.

Recommendation: at most ~150K well-chosen tokens per agent (production allows 128K).

```bash
~/strata-poc/bench/ctx1m2/start.sh now                      # or a date; starts every run from scratch
tail ~/strata-poc/bench/ctx1m2/queue.log                    # progress
~/strata-poc/bench/ctx1m2/grade.sh ~/strata-poc/bench/ctx1m2/full1 /tmp/g-full1                              # final code
~/strata-poc/bench/ctx1m2/grade.sh ~/strata-poc/bench/ctx1m2/full1 /tmp/g-full1-pre panel_report.pre_review.txt  # before review
```

It takes production Strata (and so Open WebUI) down for up to 7 h 10 min and starts it again at the end. A
reboot loses the run in progress. Evaluator scripts: `bench-private/ctx1m2/review-2026-12-20/`.

### Mistral 5 Nano on llama.cpp (2026-12-20)

95.2B MoE with 6.7B active, preview release. Unsloth UD-Q4_K_XL (53.4 GB, `~/strata-poc/models/mistral5-nano/`,
sha256-verified by `dl-mistral5-nano.sh`). llama.cpp `80d05b1` (2026-12-19) built for sm_120 in
`~/llama.cpp-mistral`; `llamacpp-serve.sh` takes it through `LCDIR`. Served with `-c 131072 --temp 1.0
--top-p 1.0 --top-k 0 --min-p 0.005`: 14.7 GB VRAM. Driver: `bench/cvtask/queue_mistral.sh`, which restores
production at the end. Same task and Opus plan v2 as the table in "Rerun and final KPIs":

| Configuration | Run | Wall time | Paid tokens | Local sent / received | Hidden | Failed agent runs | Score |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Mistral 5 Nano + Opus plan v2 | `work-mistral` | 192 min | 70.6k | 425k / 163k, plus one run cut at the 32K output limit | 49/49 | 4 of 9 | 9.0 |

| Speed | Decode, short prompt | Prefill, ~30K prompt | Decode at ~30K |
| --- | --- | --- | --- |
| Mistral 5 Nano | 26.5 t/s | 116 t/s | 25.9 t/s |

- **Too slow on this engine** (llama.cpp with default offload and batch size; Basalt, below, is far faster). Four times the wall time of production, 13 times slower prefill; a 57K
  prompt waits 8 min for its first token.
- **The code is as good as the others'** (0 divergences in 2,400 fuzz cases). The half point is for tests: the
  step 2 tests never landed, so `fuse_tiles` and `sigma` are almost untested. Own tests kill 13 of 20 mutants.
- Retrieval at 30K: 4/4 of the facts present. It reported the fifth, which was not in the text, as missing.
- **Rejected attempts (~89 min):** one native tool-call token and stop, one output-limit hit, and two where the
  model wrote a literal `\n` after `<<<<<<< SEARCH`. Aider dropped that block silently and applied the rest.
- **Gate hole:** after two tries the driver moves on with the step incomplete, and the model passed the next
  gate by deleting the missing test names from `PROGRESS.md`.
- Not tuned or tested: batch size (`-ub` left at its default; a larger one may speed up prefill), the MTP head,
  vision, and prompts above 57K.

### Conclusions and next steps (2026-12-20)

- **Keep IQ3_XXS in production.** Coder only when more than 128K of context is needed. Flint and gpt-oss-20b
  are rejected. Mistral 5 Nano is open again: see "Mistral 5 Nano on Basalt".
- **Short or urgent tasks: Opus alone** (~4 min against 48; the hybrid saved only 8-21 % of paid tokens).
  Local models suit unattended work and code that must stay in the network; then the plan is local as well.
- **Always check with independent tests.** The agents' own tests sometimes assert the wrong behaviour.
- **Fault-free coordination was not reached.** Correct work was lost between agents in both tests of this day.
- Nearly every configuration has a single run: large speed gaps are solid, half-point score gaps are not.
- The vision input of these models was not tested; the task only involved writing computer-vision code.

**Open items:**

1. Harness delivery fixes: **written on 2026-12-20, not yet tried with a real model** (next section).
2. Add the 2.4002 mm pair to the ctx1m2 hidden tests.
3. If the length question matters: a ~150K arm with the target density of the full arm, 5 or more paired seeds.
4. Rotate the Strata API key (it was printed in a local session log on 2026-12-19; ccr and Open WebUI use it too).

### Agent delivery fixes (2026-12-20)

In `~/strata-poc/bench/handoff/`, used by `cvtask/run_multi.sh` and `ctx1m2/run_ctx.sh` (previous versions:
`*.bak-20261220`):

- **`aider_handoff.py`** wraps Aider 0.86.2. It repairs markers with a known slip (literal `\n` or a fence after
  the marker), accepts a whole-file listing for `REVIEW.md`, `PLAN.md` or `AUDIT.json` (`HANDOFF_WHOLE`) and for
  empty files, and sends any other lost edit back to the model. It patches `EditBlockCoder`: recheck it after
  an Aider upgrade.
- **`ledger.py`** keeps the tests that `PROGRESS.md` ever named and that do not exist, in `.owed`, which no agent
  is given. Deleting a name does not settle the debt. It also tells the retry why nothing landed.
- **Drivers:** 3 tries per step (`TRIES`), later steps are asked for owed tests, a catch-up agent gets what is
  left, a lost review is asked for again, and the log ends with an `OPEN WORK` line.

Checks, without GPU: `replay.py` ran 226 old answers through the new parsing. 215 are unchanged; the other 11 are
the lost deliveries (8 reviews, 3 Mistral answers), all recovered except one that was cut at the output limit.
`fault_server.py`, a fake model that delivers in these broken ways, ends with no open work in both drivers.

Limits: this fixes delivery, not judgement (a wrong test or a false audit entry still gets through), and times
are no longer strictly comparable with the KPI table, because a step may now take 3 tries and a catch-up.

### Mistral 5 Nano on Basalt (2026-12-20)

[Basalt](https://github.com/jesdga95/basalt) is an MIT engine for Blackwell cards that keeps the experts that do
not fit in VRAM in page-locked RAM. It needs AVX2 and driver R580 or newer, speaks the OpenAI and Anthropic APIs,
and reads its own `.basalt` packs, not GGUF (`tools/convert` makes packs).

- Image `basalt:0.10.0`: tag v0.10.0, only the `mistral5` and `qwen4exp` engines, 6 build jobs so that production
  keeps its RAM (`~/strata-poc/basalt/build.sh`, source in `~/strata-poc/basalt/v0.10.0`).
- Pack: `jesdga/Mistral-5-Nano-Basalt`, MXFP4 as released by Mistral, vision included, 59.2 GB, sha256-verified by
  `~/strata-poc/models/dl-basalt-mistral5.sh`, in `~/strata-poc/models/basalt-mistral5/`.
- `~/strata-poc/basalt/measure_mistral.sh` stops production, measures, and restores it. The container is hardened
  (read-only root, no capabilities) and takes the API key from a file. Log: `measure.log`.

Measured with `probe.py`, 131,072 context, default `--kv`. Loads in 43-50 s, 14.4-14.6 GB VRAM, **8-9 GB of RAM
left**:

| | llama.cpp | Basalt, MTP drafter (default) | Basalt, no drafter | Production (Qwen, Strata) |
| --- | --- | --- | --- | --- |
| Decode, short code | 26.5 t/s | 77.9 t/s | 60.6 t/s | 70.1 t/s |
| Decode at ~30K | 25.9 t/s | 71.9 t/s | 58.9 t/s | 58.1 t/s |
| Prefill, ~30K | 116 t/s | 2,923 and 1,064 t/s | 1,758 t/s | 1,564 t/s |
| Prefill, 58K | 119 t/s | 1,090 t/s | 1,908 t/s | not measured |

- Retrieval (`longctx.py`): 4/4 of the facts present at 30K, the missing one reported as missing; 5/5 at 106K in 95 s
  (1,195 t/s prefill).
- The prefill with the drafter varies almost threefold at the same size. Not explained yet.
- **Speed only.** Code quality, coordination, vision and stability over hours are not tested on Basalt.
- vLLM was ruled out: keeping only the hot experts on the card is still
  [a proposal](https://github.com/vllm-project/vllm/issues/38256).
- For Qwen, Basalt's
  [community runs](https://github.com/jesdga95/basalt/blob/main/docs/community.md) include a near twin of this host
  (RTX 5060 Ti, PCIe 3.0 x8, Xeon E5-2680 v4, but 171 GB RAM) with an ISTA IQ3_S pack: 1,764 t/s prefill at 16K,
  60 t/s decode in conversation, 90 in structured output. A modest gain over Strata at most.

**Next:** done on 2026-12-21, see "Decision day 2026-12-21".

**Host change:** `vm.swappiness=10` in `/etc/sysctl.d/99-swappiness.conf` (was 60). Swap stays on as a safety net.

**Disk cleanup (2026-12-20, approved by the user):** 105 GB free before, 301 GB after. Deleted: the core dump, the pip
and apt caches, Flint, gpt-oss-20b, the llama.cpp Mistral GGUF, `llama-2-70b` and both `mistral-7b` versions. The
download scripts (`dl-ggml.sh`, `dl-mistral5-nano.sh`) are kept.

## Decision day 2026-12-21

**Decision:** Mistral 5 Nano on Basalt is the local coding model, inside Claude Code, under plans written by Opus 5.5.
The user dropped Aider and OpenCode. Deployment: `CLAUDE.md`, "Current layout".

All Mistral runs: Basalt 0.10.0, 262,144-token server, no engine crash of its own, no swap used. Harness:
`~/strata-poc/bench/cc/run_cc.sh` (one fresh `claude -p` per step, straight to `:8080`, auto-compact at 150K, automatic
gate, up to 3 tries, one commit per accepted step). Results: `~/strata-poc/bench/{decide,cc}-2026-12-21/`. Scores come
from the same adversarial evaluator (Opus) as the earlier ones.

| Task | Model, harness | Time | Hidden tests | Rejected runs | Score |
| --- | --- | --- | --- | --- | --- |
| cvtask, Opus plan v2 | Mistral, Aider | 24.7 min | 49/49 | 0 of 6 | 9.0 |
| cvtask, Opus plan v2 | Mistral, Claude Code | 33.6 min | 49/49 | 0 of 6 | 9.0 |
| cvtask, Opus plan v2, repeat | Mistral, Claude Code | 36.9 min | 49/49 | 0 of 6 | 9.5 |
| cvtask, Opus plan v2 | Qwen IQ3_XXS on Strata, Claude Code | 155.8 min | 49/49 | 4 of 10 | 9.5 |
| ctx1m2 reduced (~150K) | Mistral, Aider | 41 min | 48/48, audit 29/29 | 0 of 6 | 9.5 |
| 24-step relay (`long24`) | Mistral, Claude Code | 3 h 13 min | 64/65 | 2 of 34 | 8.5 |
| the same after one more fixer pass | Mistral, Claude Code | +8 min | 64/65 | 3 of 36 | 9.0 |
| `run.sh` easy / hard | Mistral, Claude Code | 206 s / 1,221 s | 7/7, 22/22 | - | - |

Cancelled when the user dropped Aider: a second Aider cvtask (stopped in step 2), a second 150K run, the Qwen control on
Aider, and the ~775K task.

**24-step relay.** 1,781 lines of code, 3,700 of tests. In step 8 the engine and the agent were killed on purpose; the
engine was back in 45 s and the run resumed after the last accepted step. Peak context 86K when coding, 113K when
reviewing. Agent time: steps 99 min, reviews 59, fixes 15. The one failing hidden test passes `align` as the string
`"lr"`, which Mistral rejects; the evaluator considers the spec ambiguous there.

**Coordinator bug (mine, fixed the same day).** `git checkout -- .` after each review restored the committed `REVIEW.md`, so
reviews 2-4 reached the fixer as copies of review 1. The real texts were recovered from the logs: review 2 found
nothing, 3 found one defect and 4 found two; a later pass fixed all three. The fix was checked on a small repo and in
that pass, **not in a full relay**, so fault-free coordination is still not proven.

**1M window.** Fits (1,048,576 tokens). 5/5 facts found in a 675K-token prompt, 19.7 min in total (~586 t/s); decode
51-56 t/s against 72-78. This tests retrieval, not coding. Keep the server at 262K and agents at 150K or less.

**Defects found by the evaluator in the relay code:** the CLI replaces its output file, so an existing 0644 file becomes
0600 and a symlink becomes a file; an iterable guard is written about a dozen times against the spec's "no second
version" rule, and no review noticed; a recipe built from a set gets an identity that depends on hash order.

**What this does not show:**

- That Mistral writes better code than Qwen: the cvtask is at its ceiling, and Qwen's module is as good.
- That Mistral is 4-5 times faster under equal limits. Qwen had one run, a smaller window (110K against 150K), wrote
  3-4 times more output and compacted 13 times. Three of its four rejections were announce-and-stop endings.
- Handling of late spec changes: every agent saw the whole spec, amendments included, from the start.
- Dependable self-review, work without a detailed plan, C++ or CUDA, vision input, or stability over days.

**Observed habits:** the fixer renames tests that the hand-off already lists (caught by the gate both times). The reviewer
invoked Claude Code's `/code-review` skill by itself in review 1, which took 19 min. RAM available fell to 4.9 GB in the
morning queue and 8.2 GB in the afternoon one; avoid heavy programs while the model runs.

**Open items:** a real task of the user as the final test; a coordinator for the user's own projects (`run_cc.sh` only knows the
two benchmark tasks); amendments revealed only at their step; the 2.4002 mm pair in the ctx1m2 hidden tests (the
evaluator confirmed that `mis-red1` merges it); rotation of the Strata API key, which Basalt and ccr also use.

**Disk cleanup (2026-12-21, approved by the user), about 43 GB:** deleted the Coder model (`ISTA-CODER-IQ1_M`) with its containers
`strata-coder` and `strata-coder-1m`, `Qwen3.6-27B-UD-Q3_K_XL.gguf`, and the two ccr logs of 2026-11-29 (they held the
router key in plain text; no other ccr log does, checked). `~/strata-poc/models/download-candidates.sh` is kept.
