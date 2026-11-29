# Local AI quality program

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

## Download state (stopped by the user at 22:15, resume tomorrow)

`~/strata-poc/models/download-candidates.sh` (log: `download-candidates.log` next to it) downloads,
verifies SHA-256 against the Hugging Face LFS oid, and lays out:

- `~/strata-poc/models/ISTA-CODER-IQ1_M/`: part 2 is a hard link to production's part 2 (byte-identical,
  sha256 `316b46f3a2dbd68c…`). Part 1 is fully downloaded (29,608,446,496 bytes) but still under
  `.hf/.cache/huggingface/download/IQ1_M/*.incomplete`; re-running the script finalizes, renames and
  verifies it without downloading again.
- `~/strata-poc/models/UNSLOTH-UD-IQ2_XS/`: not started (75.8 GB, 3 parts). Chosen instead of
  `UD-Q2_K_XL` because Strata's engine lists IQ1_M/IQ2_XS/IQ3_XXS/IQ4_XS but no Q2_K type.
- Measured download rate 2026-11-29: ~26 MB/s average (~100 MB/s at the start).

Engine: keep Strata for the candidates (same base model, expert offload across GPU/RAM/disk, MTP
speculative decoding; same engine keeps the comparison fair). It builds its own pack from the GGUF
on first launch (~15 min). Fallback: llama.cpp with `--n-cpu-moe`, after rebuilding it for
`CMAKE_CUDA_ARCHITECTURES=120` (the host build is still sm_60).
