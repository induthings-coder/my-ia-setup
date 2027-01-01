# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository purpose

This repo holds the deployment documentation (not code) for a hybrid AI server: an Ubuntu 26.04 host (192.168.1.199, Xeon E5-2695 v4 / 64GB RAM / NVIDIA RTX 5060 Ti 16GB, kernel 7.0) that combines local GGUF models with the Anthropic API, exposed to two client surfaces:

1. Claude Code on Windows → `ccr` (port 3456) → routed per-category to Anthropic or to a local model.
2. Open WebUI in the browser (port 3000) → `llama-swap` (port 8001) → local model.

Edits here are documentation changes. There is no build, lint, or test pipeline. Verify changes by re-reading `README.md` and confirming that commands, ports, paths, and config snippets are internally consistent.

## Hardware and OS change (2026-11-28)

The P100 and GT 730 were replaced by one **RTX 5060 Ti 16 GB** (Blackwell, compute capability 12.0) at `03:00.0`, which drives both the desktop and CUDA. It uses the **open** kernel module (580.178.04 until 2026-12-13, now **620.70.06** server-open, installed by the user) with `nvidia-drm modeset=1`, at PCIe Gen3 x8. The host was release-upgraded to **Ubuntu 26.04.1**. As a result:

- The sections below on the two-GPU layout, `fix-gpu.service`, the P100 udev rule, the GT 730 Xorg pin, `prime-select`, and `CUDA arch 60` describe hardware that is gone. `fix-gpu.service` is disabled and the udev rule is removed. Probe `lspci` and `nvidia-smi` before acting on them.
- `nvidia-persistenced` is still pulled in by `strata.service` and is still worth keeping.
- The release upgrade moved the static-IP netplan file to `/etc/netplan/01-network-manager-all.yaml.dpkg-backup`, so the host came up on DHCP (`192.168.1.141`) instead of `192.168.1.199`. It was restored on 2026-11-29 (`sudo cp -p` back to `01-network-manager-all.yaml`, `chmod 600`, `sudo netplan apply`). The `.dpkg-backup` copy is still there; check `ip -4 -br addr show enp6s0` after any future release upgrade.
- The upgrade disabled the CUDA and `nvidia-container-toolkit` apt sources (`/etc/apt/sources.list.d/*.list.disabled`). Installed packages keep working, but they get no updates.
- Ubuntu 26.04 ships **sudo-rs**, which rejects wildcards in command arguments. The old `llama-server@*.service` lines in `/etc/sudoers.d/ai-stack` broke parsing of the whole alias, so they were removed on 2026-11-29 (source: `~/ai-setup-docs/sudoers.d/ai-stack`). Keep sudoers rules free of `*`, and run `sudo visudo -c` after any change.
- llama.cpp (classic layout) is still built for `CMAKE_CUDA_ARCHITECTURES=60`. Rebuild it for `120` before relying on `ai-mode classic`.
- **The NVIDIA driver comes from prebuilt per-kernel packages, not DKMS** (`dkms` is not installed). Each kernel needs its own `linux-modules-nvidia-580-server-open-<kver>-generic` (modules under `/lib/modules/<kver>/kernel/nvidia-580srv-open/`), pulled in by the metapackage `linux-modules-nvidia-580-server-open-generic-hwe-26.04`. **Incident 2026-12-13:** a system update installed kernel `7.0.0-48` but kept the whole NVIDIA stack back: the `-48` module requires the new userspace (580.196.07, installed was 580.178.04) and the upgrade also had to remove the `-42` module, which `apt upgrade` will not do. The host booted `-48` with no `nvidia` module (`nvidia-smi`: "couldn't communicate with the NVIDIA driver"; `lspci -k` lists only `nvidiafb, nouveau`). Fix: `sudo apt install linux-modules-nvidia-580-server-open-generic-hwe-26.04 linux-modules-nvidia-580-server-generic-hwe-26.04 nvidia-headless-no-dkms-580-server nvidia-utils-580-server xserver-xorg-video-nvidia-580-server` (simulated clean: 23 packages, 580.196.07, `-44` module rebuilt as `44.44+1`, `-42` module removed), then reboot. **Before rebooting after any update**, run `apt list --upgradable 2>/dev/null | grep -i nvidia` and `ls /lib/modules/<new kver>/kernel/nvidia-580srv-open/`; use `sudo apt full-upgrade` instead of `apt upgrade`. If the host already booted without the module, pick the previous kernel in GRUB's "Advanced options" as a stopgap. **Resolved 2026-12-13 by the user installing driver 620.70.06** (server-open) instead of the 580.196.07 set above; Strata works on 620. With 620 the package names carry `620` instead of `580`, so adapt the commands and paths above (`nvidia-620srv-open`, `linux-modules-nvidia-620-server-open-*`) and recheck them with `apt list --installed | grep nvidia` before the next kernel update. **Same incident on 2026-12-29:** an update installed kernel `7.0.0-56` and held back its module, which needs driver 620.70.10. Fixed with `sudo apt install linux-modules-nvidia-620-server-open-generic-hwe-26.04 nvidia-driver-620-server-open nvidia-utils-620-server` (15 upgraded, 2 new, the `-44` module removed) and a reboot. Since then only `-56` has a matching module: `-48` still carries the 620.70.06 one, so it is no longer a working fallback.

## Current layout: Mistral for coding, family chat on demand (since 2026-12-21)

User decision: **Claude Code everywhere (no Aider, no OpenCode), Opus 5.5 plans, Mistral 5 Nano programs, edits and tests locally.** The family chat (Strata) is started only when needed, because the two models do not fit on the GPU together. Evidence and limits: `LOCAL-QUALITY.md`, "Decision day 2026-12-21".

- **`ai-mode mistral | strata | classic | status`.** Each mode disables the other units, so the last one chosen is the one that starts at boot. `mistral` is the default. Verified on 2026-12-29: after a reboot `mistral` starts by itself and answers. It takes about 50 s until the first answer, `strata` about 70 s.
- **`mistral.service`** (source: `systemd/mistral.service`) starts the Docker container `mistral`: image `basalt:0.12.0` (since 2026-12-30; 0.10.0 before), model id `mistral5-nano`, 262,144-token window, published on `127.0.0.1:8080` and `172.17.0.1:8080` (since 2026-12-29), never on the LAN. Create it with `scripts/mistral-create.sh`. Config in `~/strata-poc/basalt/data-prod/`, API key in `~/strata-poc/basalt/secrets/api_key` (same value as Strata's). The benchmark scripts use a different container (`basalt`) and data folder; they need port 8080, so stop `mistral` first.
- **Open WebUI shows `mistral5-nano` in `mistral` mode** (since 2026-12-29), through its existing `http://172.17.0.1:8080/v1` connection: Basalt uses the same key as Strata and the connection has no model filter. The server takes one request at a time, so a chat waits while an agent is working, and the other way round. `ai-mode strata` brings back the family model.
- **`scripts/claude-mistral.sh`** opens Claude Code straight on Basalt: no ccr, nothing billed. It uses its own config folder (`~/.claude-mistral`), so the user's settings, memory and connectors do not apply; the project's `CLAUDE.md` does. The session shows `claude-sonnet-4-6`, a name Basalt accepts. It refuses to start if `:8080` serves another model. `scripts/claude-local.sh` is for Strata through ccr and does not work in this mode.
- **`scripts/mistral-relay.py`** (2026-12-31, guide: `MISTRAL-RELAY.md`) runs an Opus plan on a real repository: one fresh sandboxed Mistral session per step, gated by the project's tests, on a copy of the last commit. It never writes to the repository; the result is a patch plus a review prompt for Opus. It uses production on `:8080` and needs no GPU window.
- **ccr** uses `config.json.mistral`: a copy of `config.json.strata` whose local model is `mistral5-nano`. The Anthropic routes still fail (key disabled on 2026-11-29).
- **Working rules from the tests:** Opus writes a plan in small steps with test expectations; one fresh session per step; the hand-off goes through files; run the tests after every step and retry a rejected step; at most ~150K tokens per session. Let Opus do the final review: Mistral's own reviews missed real defects.
- The healthcheck and backup scripts in `~/ai-setup-docs/scripts/` know the `mistral` unit.
- **Basalt 0.12.0 (2026-12-30).** Built from tag `v0.12.0` of the same repo (source kept in `~/strata-poc/basalt/v0.12.0`, log in `build-0.12.0.log`; the Dockerfile only swaps `nvcr.io/nvidia/cuda` for Docker Hub's `nvidia/cuda` and builds with `-j5`). Same model file, config and API key. Measured on the same prompts before the switch (one run each, `mistral5-nano`, 262,144-token server): decode 70-74 → 117-122 t/s; four coding/tool tasks 501/501 tests on both, total time 24-32 s → 9-18 s; prefill of 57.5K tokens 52.5 s → 15.6 s and of 152K tokens 136 s → 35 s. VRAM use unchanged (~15 GB). After the switch: ready in 47 s, 104 t/s on an 819-token answer, the Anthropic API still accepts `claude-sonnet-4-6`, Open WebUI reaches it, and `claude-mistral.sh -p` fixed a one-line bug in 15 s. The old container is kept stopped as `mistral-0.10.0` with image `basalt:0.10.0`; to go back, stop `mistral.service`, swap the names and start it again. `scripts/mistral-create.sh` takes `IMAGE=` (default `basalt:0.12.0`). The long agent benchmarks in `LOCAL-QUALITY.md` were run on 0.10.0. The cvtask reference was repeated on 0.12.0 on 2026-12-31 (isolated harness `scripts/basalt-lab/cvtask/`, one run): 49/49 hidden tests in 14.8 min against 33.6-36.9 min on 0.10.0, all six steps accepted first time; a blind rubric review by a fresh Opus 5.5 subagent scored 10/10 (9 and 9.5 on 0.10.0). Eight more runs the same day (phases 4B-4D, one cut short by its time limit): all seven complete ones passed 49/49, in 14.6-25.2 min depending on how many tokens the agent generates, so do not quote 14.8 min as typical. Details in `BASALT-OPTIMIZATION.md`. Phase 4E added a CPU-only calibration for Batchtask v1. Read `scripts/basalt-lab/batchtask/README.md` before using it. Give the implementer only the package.py export. Keep the private judge, controls, reference and results outside its sandbox. Phase 4F tested the public relay with a CPU fixture. Use launch.py --simulate for offline checks. Use finish.py only after a real run closes. Phase 4G froze the CPU protocol and tested simulated supervision only. Run freeze.py to check drift. The 4D blind review supersedes the earlier provisional scores. See the 4G section of BASALT-OPTIMIZATION.md. Phase 4H exercised the frozen CLI against synthetic loopback responses and tested the window policy with an in-memory double. Persistent Messages 401s triggered retries until timeout. Phase 4I integrated a sandboxed CLI probe with simulated supervision. Run integrated.py without arguments for CPU tests. The experimental cutoff counts consecutive retry events, not HTTP status codes. Only the simulator produced implementations. Phase 4J found a false cancellation with three transient failures. Keep the frozen client. The single authorized stock Batchtask reference passed 437/437 private cases at 104.65 tokens/s. Production recovery was verified and the authorization is spent. Read the 4J verdict before further work. reference_window.py can stop production and requires fresh permission.
- **[Basalt lab results](BASALT-OPTIMIZATION.md) (2026-12-30).** Keep the stock 0.12.0 image with the desktop reserve and automatic pool and speculation settings. The v3 draft policy took 5.1% longer across ten tasks. All GPU windows are closed. The window controllers for cvtask and Batchtask can stop and restore production. They require fresh authorization. Use only the documented CPU tests for offline checks.
- **Basalt plan status (2026-12-31).** Closed; do not open new phases or GPU windows unless the user asks. The 24-step relay `long24` passed 64/65 hidden tests in 1 h 52 min (0.10.0: 64/65 in 3 h 13 min, with a deliberate engine kill), one run. A blind review scored both deliveries with the same rubric: 7.25/10 on 0.12.0, 7.5 on 0.10.0, no defects in normal use, several with invalid or extreme input, so keep the final Opus review. The user dropped phases 5 (C++/AVX2/CUDA) and 6 (expert and MTP policies). 17 workers with spec 3 was compared with the automatic settings over 8 starts (111.0 against 109.1 t/s, difference within noise), so production keeps the automatic settings. Phase names were reused: see the mapping table at the end of `BASALT-OPTIMIZATION.md`.
- **VRAM reserve for the desktop (2026-12-30).** With `fit-max-tokens` Basalt filled the card and left ~760 MiB free, and the browser stopped repainting smoothly. `"engine": { "vram-reserve-mib": 2048 }` in `data-prod/basalt_config.json` (written by `mistral-create.sh`, `VRAM_RESERVE_MIB=`, default 2048; backup `basalt_config.json.bak-20261230`) leaves ~2.3 GB free; the user confirmed the browser runs smoothly. The context stays at 262,144 tokens: Basalt takes the room from its expert cache. Decode measured 115 t/s with the reserve set at startup (105 t/s without it; 96 t/s when the same reserve was applied live through `POST /v1/vram`). A later cold run with the reserve measured 43.957 s to first token for 152,110 input tokens. A temporary change without restart: `POST /v1/vram` with `{"reserve_mib": N}` (or `null` to go back). GPU tuning reviewed the same day: under load the card runs at 2.83 of 3.12 GHz, memory at 13.8 of 14.0 GHz, ~100 W of a 180 W limit, 47 °C, limited only by NVIDIA's voltage reliability cap; decode is memory-bound, so a higher power limit would not help it, and the user declined a memory overclock. Resizable BAR was unavailable on this X99 board. Basalt’s pcie=0.0% is an internal counter. Physical RX reached median rates of 2350–2893 MB/s during the A1 and B1 Python decode tests. See the PCIe measurements in BASALT-OPTIMIZATION.md.
- **Open WebUI 0.14.3 (2026-12-30).** Upgraded from 0.13.0 by recreating the container with the same port, volume, `--restart always` and `WEBUI_SECRET_KEY`; the old container is kept stopped as `open-webui-0.13.0` (`--restart no`), and a pre-upgrade copy of `webui.db` is in `~/backups/ai-setup/pre-owui-0.14.3-20261230-1022/`. 0.14.x migrates the database schema, so going back means restoring that `webui.db`, not just starting the old container. Everyone has to sign in again after the upgrade. Settings now live in the `config` table as key/value rows (`openai.api_base_urls`, `openai.api_keys`, ...), not in one JSON `data` column. The startup log warns that `CORS_ALLOW_ORIGIN` is `*` (the default); setting it to `http://192.168.1.199:3000` is still open.

## Strata layout (family chat, `ai-mode strata`; default from 2026-11-07 to 2026-12-21)

The host is on a trial where one model replaces Gemma, DeepSeek and Qwen 2.5 for local work. The rest of this file still describes the **classic** layout, which remains installed. Switch with `ai-mode mistral|strata|classic|status` (`scripts/ai-mode.sh`, linked from `/usr/local/bin/ai-mode`).

- **`strata.service`** starts the Docker container `strata` (image `strata:0.2.48-cuda13` since 2027-01-01): Qwen3.8-Flash-Next IQ3_XXS, `PARALLEL=1`, 128K context (since 2026-11-29), CPU vision reader. Published on `127.0.0.1:8080` and `172.17.0.1:8080`, never on the LAN. The API key is in `~/strata-poc/strata.env`.
- **The unit replaces llama-swap as the thing that pulls in `nvidia-persistenced`.** Without `Wants=nvidia-persistenced.service`, disabling llama-swap would break CUDA on the next boot. `strata.service` and `llama-swap.service` declare `Conflicts=` because each needs the whole GPU.
- **Strata 0.2.48 (2027-01-01).** Official image `ghcr.io/niko1221/strata@sha256:0f6952342bcd189cf592fa5b1c63c4a662c6d94d52962c3561184dcb43b9b32f`, tagged `strata:0.2.48-cuda13`. The user keeps Strata as a test only; Basalt is production. Compared with 0.2.11 on copies of the data, two starts each: chat 62.5 against 64.2 t/s, first token 0.58 against 0.76 s, 101K-token prompt 67 against 66 s, load 130 against 92 s (162 s on its first production start). Facts in long prompts, image, tool call and the Anthropic API passed on both. All 0.2.11 images and containers (`strata-64k`, `strata-sm60`) were deleted at the user's request. To go back, rebuild from source (next item) and restore the settings in `~/strata-poc/data-backup-0.2.11-20270101/` (contains the API key, root only). Test scripts and results: `~/strata-poc/bench/upgrade-0248/`.
- **Old image build, for going back only:** Strata v0.2.11 from source in `~/strata-poc/src`:

  ```bash
  docker build -t strata:sm120-vision \
    --build-arg CUDA_IMAGE=nvidia/cuda:13.0.0-devel-ubuntu24.04 \
    --build-arg CUDA_ARCHITECTURES=120 --build-arg BUILD_VISION=1 \
    --build-arg STRATA_COMMIT=$(git rev-parse HEAD) --build-arg STRATA_VERSION=0.2.11 .
  ```

  `STRATA_COMMIT` is required: the source tree has no `.git` inside the build context, and the packaging step fails without it. On 2026-11-29 `archive.ubuntu.com` and `security.ubuntu.com` timed out, so the build also needed `--add-host` for both names pointing at `es.archive.ubuntu.com`. The PR #4274 patch in `dp4a.hpp` is still in the tree but only matters for sm_60 builds. 
- **Container recipe** (from `~/strata-poc/bench/drive_family.sh`): `docker create --name strata --gpus all -p 127.0.0.1:8080:8080 -p 172.17.0.1:8080:8080 --ulimit memlock=-1:-1 --shm-size 2g --stop-timeout 120 -v ~/strata-poc/data:/data -v ~/strata-poc/models/IQ3_XXS:/models:ro --env-file ~/strata-poc/strata.env -e FAMILY=qwen -e MODEL=IQ3_XXS -e MODEL_PATH=/models -e CONTEXT=128k -e PARALLEL=1 -e VISION=cpu -e TUNE=skip -e STRATA_UPDATE_CHECK=0 strata:0.2.48-cuda13`.
- **Other GGUF files:** Strata only runs its own model families (`strata scan FILE` tells). For the rest, `scripts/chat-gguf.sh FILE.gguf` serves the file with llama.cpp (`~/llama.cpp-mistral`, in the `llamacpp-build:cuda13` image, so keep both) and its web chat on `http://127.0.0.1:8090`, loopback only, no key. It refuses to start while `mistral`, `strata` or `llama-swap` is active. Tested 2027-01-01 with `Qwen3.8-27B-Uncensored-AD-IQ3_S.gguf`: loads in 17 s, 18-28 t/s, ~0.8 GB VRAM free at 16K context.
- **ccr** keeps `config.json.strata` and `config.json.classic`. In Strata mode the `local` provider, including the haiku-tier ids, points at Strata.
- **Open WebUI** reaches Strata at `http://172.17.0.1:8080/v1`. Inside its container `localhost:8080` is Open WebUI itself, so a 200 there proves nothing.

### RTX 5060 Ti (2026-11-29, `PARALLEL=2`, one request at a time)

| Image | Decode, 400 tokens | Prefill, 17 K-token prompt | Model load |
| --- | --- | --- | --- |
| `strata:poc-sm60-vision` (PTX JIT) | 34 t/s | not measured | ~255 s |
| `strata:sm120-vision` (native) | 40-43 t/s | 1102 t/s (P100: 306-341) | ~120 s |

Peak use is 15.3 GB VRAM. The Qwen3.8 agent benchmark was rerun on the 5060 Ti on 2026-11-29 (see "Agent benchmark on the RTX 5060 Ti" below); the chat-latency and throughput numbers are still from the P100.

**128K context test (2026-11-29, temporary container with preset `ctxtest`, 120 K-token prompt, no prompt cache).** Production moved to the 128k / 1 row on 2026-11-29:

| `CONTEXT` / `PARALLEL` | Load | Prefill 120 K | Decode, 400 tokens | VRAM | RAM available |
| --- | --- | --- | --- | --- | --- |
| 128k / 2 | 81 s | 108 s (~1110 t/s) | 38.9 t/s | 15.4 GB | 7 GB |
| 128k / 1 | 66 s | 77 s (~1555 t/s) | 58.7 t/s | 15.3 GB | 10 GB |

Both fit. **Production is 128k / `PARALLEL=1` since 2026-11-29**, so Open WebUI chats wait behind agent turns. The launchers default to `CONTEXT=131072` / `-Context 131072`. To use another size, recreate the container with a different `CONTEXT` and run the launchers with the same value. `strata.service` is `RemainAfterExit=yes`, so `systemctl start` is a no-op while it is already active: stop the running container before renaming or recreating it. To repeat the test: `scripts/strata-ctx-test.sh <context> <parallel> <prompt_tokens>`, with `strata.service` stopped first. It runs the container recipe below plus `-e PRESET=ctxtest`, so the saved `docker` preset is not touched. Results are in `~/strata-poc/bench/ctxtest/`.

### Local-only Claude Code sessions (2026-11-29)

- **ccr routing order** (ccr 2.0.0, from `dist/cli.js`): a `provider,model` id goes straight to that provider and skips everything else. Then `longContext` (> threshold), the `<CCR-SUBAGENT-MODEL>` tag, `background` for any id containing `claude` and `haiku`, `webSearch`, `think` (any `thinking` field), and `default`. A bare `qwen3.8-flash-next-iq3_xxs` goes to `default` (Sonnet). Haiku ids reach the local model through the `background` rule, not through the `local` provider's `models` list.
- **Use `local,qwen3.8-flash-next-iq3_xxs`** for a whole local session: `/model local,qwen3.8-flash-next-iq3_xxs`, or the launchers `scripts/claude-local.sh` (server: ccr on `127.0.0.1:3456`, router APIKEY read from `config.json`) and `scripts/claude-local.ps1` (Windows, on top of `settings.json`; not yet tested on Windows). Both start in `acceptEdits` mode, never `auto` (its classifier goes to Opus), and without the `Agent` tool (subagents swamp `PARALLEL=1`); see Known problems.
- **`CLAUDE_CODE_MAX_CONTEXT_TOKENS` must equal Strata's `CONTEXT`.** Claude Code 2.1.332 flags `local,...` as `unrecognized_model` and would otherwise assume a larger window and compact too late.
- **Cap the output reserve with `CLAUDE_CODE_MAX_OUTPUT_TOKENS`** (launchers: `8192`). Without it Claude Code sends `max_tokens: 32000` and keeps that much of the window free, so in the 64K sessions of 2026-11-29 auto-compact fired at 32-42 K tokens, every ~4-5 min, and each compaction took 155-270 s. `CLAUDE_CODE_AUTO_COMPACT_WINDOW` also exists. `DISABLE_MICROCOMPACT` no longer appears in the 2.1.332 binary, so it is a stale setting.
- The server's own Claude Code sessions talk to Anthropic directly with `ANTHROPIC_API_KEY`, not through ccr. `/model` cannot move such a session to the local model; start a new one with `scripts/claude-local.sh`.
- Verified: a `claude -p` run through the launcher read a file with `Read` and answered correctly in 31 s. Every request in the ccr log was `qwen3.8-flash-next-iq3_xxs`.
- Strata itself also serves an Anthropic-compatible API at `http://127.0.0.1:8080` (no `/v1`), so ccr can be bypassed if needed.

### Measured results on the P100 (2026-11-07, one run per case, `~/strata-poc/bench`)

| | Qwen3.8 + Strata | Sonnet 4.6 | Qwen 2.5 7B |
| --- | --- | --- | --- |
| Easy task, hidden tests | 7/7 in 577 s | 7/7 in 57 s | 0/7, no tool calls |
| Hard task, hidden tests | 21/22 in 982 s | 21/22 in 456 s | 5/22, no tool calls |

With a chat every 45 s during an agent run, chat first-token latency is 18 s median and 97 s worst at `PARALLEL=1`, and 2 s and 17 s at `PARALLEL=2`. Agent throughput is 35 t/s alone, 26 at `PARALLEL=1`, 19 at `PARALLEL=2`. Peak use is 15.8 GB VRAM with 9.6 GB RAM left available.

### Agent benchmark on the RTX 5060 Ti (2026-11-29)

Same harness (`~/strata-poc/bench/run.sh strata <task>`: Claude Code 2.1.332 straight to Strata on `:8080`, no ccr, `--permission-mode default`), production container (128k / `PARALLEL=1`, `strata:sm120-vision`). Sonnet was not rerun because the Anthropic key is disabled.

| | P100 (2026-11-07) | RTX 5060 Ti (2026-11-29) |
| --- | --- | --- |
| Easy task, hidden tests | 7/7 in 577 s | 7/7 in 258 s (24 tool calls) |
| Hard task, hidden tests | 21/22 in 982 s | Try 1: stopped after 19 s, no tool call. Try 2: 21/22 in 1008 s (48 tool calls) |

- Same capability as on the P100. The hard task fails the same hidden test as before (`test_s3_expired_lease_rejected_before_redelivery`); its own 37 tests pass.
- The faster card halves the short task but not the long one: over 48 tool calls the context grows every step and the single slot serves one request at a time.
- Hard try 1 is the announce-and-stop defect: one turn, "I'll start by reading ISSUE.md and exploring the repo structure.", `stop_reason: end_turn` after 30 tokens. It hit 1 of 3 runs here.
- The opposite failure also shows up: on 2026-11-29 the same model, asked through `claude-local.sh -p` for a vision-ad architecture diagram, had a good file after ~17 min, then kept verifying and editing until the 45-min `timeout` killed it (159 tool calls). Use Esc interactively, or `--max-turns` with `-p`.
- Results: `~/strata-poc/bench/runs/5060-2026-11-29/` (including `hard-try1-stopped/`); the P100 originals are in `runs/p100-2026-11-07/`, because `run.sh` overwrites `runs/strata-<task>*`.
- Conclusion: keep the model. A replacement has to beat these numbers on this harness, and none of the GGUFs in `~/.models` can: the Qwen 2.5 models cannot call tools, and `Qwen3.6-27B-UD-Q3_K_XL` (14.5 GB) leaves ~1.5 GB of VRAM for KV cache, too little for Claude Code's ~28 K-token system prompt.

### Local quality program (since 2026-11-29)

The user wants local quality close to Opus 5.5 on the current hardware (no purchases). Findings, tools (Aider in `~/miniconda/envs/aider`), measurements and the plan with candidate models live in **`LOCAL-QUALITY.md`**; read it before continuing that work. The 2026-12-13 benchmark program (Coder model `qwen3.8-flash-next-coder-iq1_m`, 1M context, multi-agent pipeline `~/strata-poc/bench/cvtask/run_multi.sh`, hybrid Opus-plans/local-implements, gpt-oss-20b and Flint on llama.cpp built for sm_120 in `~/llama.cpp-sm120`) is in the same file. Final KPIs (2026-12-19): the Coder is a valid implementer, gpt-oss-20b and Flint were rejected, Opus alone is still best at that task size, and production stays on IQ3_XXS. First coding run at ~880K tokens of context: 43/46 hidden tests, one serious defect (the model changed correct code to satisfy its own wrong test). Harder version (`~/strata-poc/bench/ctx1m2`, 2026-12-20): code was mostly right at both ~775K and ~150K tokens, but audits at ~775K found only 17-19 of 29 targets and 4 of 5 reviews were lost because Aider dropped their format; keep agents at ~150K tokens or less. Mistral 5 Nano (llama.cpp in `~/llama.cpp-mistral`) writes good code but took 192 min against 48. On **Basalt** (`basalt:0.10.0`, `~/strata-poc/basalt/`) the same model decodes at 72-78 t/s, as fast as production; only speed and retrieval are tested there, and the cvtask on Basalt is the next step. The agent delivery fixes (`~/strata-poc/bench/handoff/`, 2026-12-20) pass their simulated tests but have not run with a real model yet. Key facts: Claude Code's JSON tool calls break on large file writes with this model, Aider's plain-text edits do not; Strata only turns reasoning off with `chat_template_kwargs.enable_thinking=false` sent directly (not through ccr); Aider's `temperature: 0` overrides Strata's model-card sampling.

### Known problems

- **Qwen 2.5 7B cannot use tools here.** It writes calls as plain text, so `tool_calls` stays empty. As a Claude Code subagent it made no tool calls and once invented file contents that the parent repeated as fact. It is suitable only for tool-free calls.
- **Qwen3.8 subagents may return an empty final report.** They read files correctly, but the report was empty in 2/2 runs through ccr and 1/2 direct, so the cause is not ccr.
- **ccr's built-in `think` rule fires on any `thinking` field** (`e.body.thinking && Router.think`), including `{"type": "disabled"}`. Claude Code 2.1.332 sends `thinking: {"type": "adaptive"}` with `output_config.effort: "high"` on **every** normal turn, so without a fix every Sonnet turn would bill as Opus. **Fixed 2026-11-29 with `plugins/think-router.js`**, installed at `~/.claude-code-router/plugins/think-router.js` and set as `CUSTOM_ROUTER_PATH` in `config.json`, `config.json.strata` and `config.json.classic` (backups `*.bak.think-20261129-*`). It runs before ccr's rules: `disabled` → drops the field and hands back to the built-in rules; `adaptive` at default effort → `Router.default` (keeps the field), unless longContext / subagent tag / haiku background / webSearch apply first; `enabled` or effort `xhigh`/`max` → built-in rules, so `think` (Opus) fires. Verified live through ccr: classifier → `claude-sonnet-4-6` without `thinking`; adaptive/high → `claude-sonnet-4-6`; effort max and `enabled` → `claude-opus-4-7`; haiku disabled → Strata. Not verified: which Claude Code action raises effort to `xhigh`/`max`; `/model anthropic,claude-opus-4-7` is always an explicit way to Opus. After a ccr upgrade, re-check that `CUSTOM_ROUTER_PATH` still runs before the built-in rules (`dist/cli.js`).
- **Auto permission mode bills Opus even in a local session (incident 2026-11-29).** Auto mode runs a safety classifier before each action. It always asks for `claude-sonnet-5` with `thinking: {"type": "disabled"}`, whatever `--model` says, so the `think` rule sends it to Opus 4.7. A session started with `/model local,...` and auto mode on ran from 09:59 to 18:15. All 773 work requests went to Strata, but 95 classifier calls went to Opus (~17.7 MB of prompt, ~4.4 M input tokens estimated from body size; ccr logs no usage for them) until `credit balance is too low` at 17:47. The user then disabled the Anthropic API key in ccr, so every `anthropic` route fails until a new key is set. Since then both launchers pass `--permission-mode acceptEdits` (`claude-local.sh` refuses `PERMISSION_MODE=auto`; `claude-local.ps1` overrides the Windows `"defaultMode": "auto"`). Do not turn on auto mode (Shift+Tab) in a local session, and turn it off before `/model local,...` in a normal one. With `think-router.js` (previous item) these classifier calls now go to Sonnet 4.6 instead of Opus; they are still billed, so the launcher rule stands.
- **The same session never finished.** Up to 10 requests (parallel subagents) hit Strata at `PARALLEL=1`. Requests left waiting more than 300 s for response headers fail in ccr with `fetch failed: Headers Timeout Error` (undici's default `headersTimeout`, not `API_TIMEOUT_MS`): 138 of them. Claude Code retried each one, re-prefilling ~50 K tokens. 26 more replies ended with `finish_reason: length` after the model's reasoning looped to the 8192-token cap. The task was "review the vision-ad repo and draw an architecture diagram". The main thread read the right docs by 11:28, then launched 2 background subagents (4 after the 12:00 Strata restart) that made 53-101 tool calls each and never reported. Twice it ended its turn with "I'll write the page now" and no tool call, which Claude Code treats as done; it never answered the user's later "how long?". Since then both launchers pass `--disallowedTools Agent` (`ALLOW_AGENTS=1` / `-AllowAgents` lift it). If a local turn stops after announcing an action, reply "continúa". Source: `~/.claude-code-router/logs/ccr-20261129084621.log` (840 MB at `LOG: true`; it stores the router APIKEY in plain text in every request).
- **Chrome leaves black or blank rectangles on some pages (2026-11-29).** Desktop Chrome 158 on Wayland (`--ozone-platform=wayland`), GPU-accelerated through ANGLE/OpenGL on the RTX 5060 Ti (580.178.04 open), failed to paint large parts of an SVG-heavy page (zoom/pan, transitions, ~40 paths with markers): black or white rectangles over the content and even over sibling HTML, moving on every repaint. The DOM was correct and the console clean; headless Chrome with `--disable-gpu` rendered it, and the user confirmed `google-chrome --disable-gpu` fixes it. Narrower flags (`--disable-gpu-rasterization`, `--ozone-platform=x11`) are untested; try them before making `--disable-gpu` permanent, since it turns off all GPU acceleration in the browser. Repro page: `~/strata-poc/bench/html-2026-11-29/opus-5.5/vision-ad-arquitectura.html`. The Claude in Chrome extension cannot open `file://` URLs; serve the folder with `python3 -m http.server --bind 127.0.0.1`.
- **Desktop crashes (GT 730 era):** nouveau kills gnome-shell's channel (`CTXSW_TIMEOUT`). Software rendering (`AccelMethod none` plus `LIBGL_ALWAYS_SOFTWARE=1`) left the login screen unresponsive and was reverted. Do not add an Xorg `OutputClass` without a `Driver`: it makes Xorg fail with `no screens found`.

## Architecture (the big picture)

Three services run on the host, each with a fixed role. Get these relationships right before editing anything:

- **`llama-swap`** (port `8001`, systemd unit `llama-swap.service`) — proxy in front of `llama-server`. Reads `~/.config/llama-swap/config.yaml`, which lists every model and its `cmd` line. On each request, llama-swap inspects the `model` field, spawns the matching `llama-server` if needed, proxies the request, and unloads idle models after `ttl` seconds. Models are organized in `groups` so a GPU model and a CPU model can coexist; multiple GPU models share a single slot and swap on demand (~5–10 s cold load).
- **`claude-code-router` / `ccr`** (port `3456`, systemd unit `ccr.service`) — Anthropic-compatible front door for Claude Code clients. Reads `~/.claude-code-router/config.json`. Routes requests by category:
  - `default` → Anthropic Sonnet 4.6
  - `background` → local `qwen2.5-coder-7b` (free, GPU)
  - `think` → Anthropic Opus 4.7
  - `longContext` (>60 K tokens) → Anthropic Opus 4.7
  Loads custom transformer plugins from `~/.claude-code-router/plugins/`.
- **Open WebUI** (port `3000`, v0.14.3 since 2026-12-30, Docker bridge network, `--restart always`, data in the named volume `open-webui-data`) — ChatGPT-style UI. Talks directly to `llama-swap` at `http://192.168.1.199:8001/v1`, not through `ccr`. Only `ccr` brokers Anthropic traffic.

### Models registered in llama-swap

| ID | File | Backend | Use |
| --- | --- | --- | --- |
| `qwen2.5-coder-7b` | `Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf` | GPU (P100) | Default local code model for Claude Code. ~8.6 GB VRAM, ~40 t/s gen, prefill 430 t/s. |
| `qwen2.5-14b-coder` | `Qwen2.5-14B-Instruct-Q4_K_M.gguf` | GPU | Heavier alternative. Slower (~22 t/s gen on P100); kept as opt-in. |
| `gemma-3-4b-familiar` | `google_gemma-3-4b-it-Q5_K_M.gguf` + mmproj-f16 | GPU | Family chat in Open WebUI, with vision (mmproj). |
| `deepseek-r1-distill-7b` | `DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf` | CPU | Reasoning model for non-urgent tasks. Coexists with the GPU model. |

Three groups instead of one big swap-on-everything group:

- `gpu` — `qwen2.5-coder-7b` + `gemma-3-4b-familiar`, `swap: false`. Both coexist permanently on the P100 (~13.5 GB combined, ~2.5 GB headroom). `ttl: 0` and a `hooks.on_startup.preload` list keep them resident from boot.
- `gpu-heavy` — `qwen2.5-14b-coder`, `exclusive: true`. Opt-in only. Requesting it unloads the gpu pair (because the gpu group is non-persistent). After `ttl: 600` the 14B unloads, but the gpu pair does **not** auto-reload — it comes back on the next request. To force the preload state again, `sudo systemctl restart llama-swap`.
- `cpu` — `deepseek-r1-distill-7b`, `persistent: true`. Always resident in RAM. Survives the gpu-heavy eviction because of `persistent: true`. Also preloaded at startup.

Caveat: while the 14B is resident, requesting a non-exclusive group's member (e.g. the 7B) does **not** evict the 14B. The request OOMs and returns 502. This is `llama-swap`'s legacy-groups semantics — only `exclusive: true` triggers cross-group unloads.

### Why the P100 needs special handling

Pascal (compute capability 6.0, no Tensor Cores, no DP4A) is slow for prefill on quantized 14B+ models with `--flash-attn` and quantized KV cache. The 7B coder model with `--flash-attn off` and `f16` KV cache hits ~430 t/s prefill, fast enough for Claude Code's ~28 K-token system prompt to be tolerable when prompt-cache reuse works.

Prompt-cache reuse (the difference between a 70 s turn and a 1 s turn) only works when the prompt prefix is byte-stable between turns. Two known sources of churn:

1. **Claude Code's `x-anthropic-billing-header`** (CC ≥ 2.1.36 injects a per-turn `cch=...` token in the first system block). Disabled by setting `CLAUDE_CODE_ATTRIBUTION_HEADER=0` in the **client's** `~/.claude/settings.json` under `env`. This is the dominant fix.
2. As a server-side fallback, `~/.claude-code-router/plugins/strip-billing-header.js` filters that block on the server. Kept registered in case a client forgets the env var or runs an older version.

### GPU layout and the persistence daemon (load-bearing, easy to break)

The host has **two NVIDIA GPUs**, deliberately split between drivers:

| PCI | GPU | Driver | Role |
| --- | --- | --- | --- |
| `03:00.0` | Tesla P100 16 GB (Pascal) | `nvidia` (`nvidia-headless-no-dkms-580-server`, 580.x) | CUDA / `llama-server` |
| `04:00.0` | GeForce GT 730 (Kepler) | `nouveau` | Local display only |

The GT 730 is Kepler — the proprietary driver explicitly refuses it (`NVRM: ... will ignore this GPU`), which is fine because `nouveau` drives it for the desktop. `prime-select` is set to `on-demand`. **Do not "fix" this by switching `prime-select` to `nvidia` or installing the 470 legacy driver** — both break CUDA on the P100 (the 7B model silently falls back to CPU at ~7 t/s instead of ~40 t/s).

**`nvidia-persistenced` must be running** for CUDA to work at all. Without it, the `nvidia` kernel module unloads whenever no process holds a handle, and the next `cuInit()` races against the unload and fails with `unknown error` (CUDA error 999). The Ubuntu-shipped unit file is wrong for a server: it has `StopWhenUnneeded=true` and `--no-persistence-mode`. Two drop-ins fix that:

- `/etc/systemd/system/nvidia-persistenced.service.d/override.conf`
  - clears `StopWhenUnneeded`
  - replaces `ExecStart` with `/usr/bin/nvidia-persistenced --user nvidia-persistenced --verbose` (no `--no-persistence-mode`)
- `/etc/systemd/system/llama-swap.service.d/nvidia-persistenced.conf`
  - adds `Wants=nvidia-persistenced.service` and `After=nvidia-persistenced.service` so the daemon is pulled up by llama-swap and stays up while it runs

Symptoms that this is broken: `nvidia-smi` looks fine, `qwen2.5-coder-7b` answers correctly, but `predicted_per_second ≈ 7` and `nvidia-smi` shows `0 MiB / 0 %` during inference. `dmesg` shows a tight loop of `nvidia-modeset: Unloading` / `Loading` while a CUDA process is alive.

## Key files and locations on the deployed host

- `~/llama.cpp/` — source checkout; rebuilt with `cmake --build build --config Release -j$(nproc)`. Symlinks `/usr/local/bin/llama-server` and `/usr/local/bin/llama-cli` point into `build/bin/`.
- `~/.models/` — GGUF weights. Currently includes the four files listed above plus the legacy 14B coder GGUF.
- `~/.claude-code-router/config.json` — router config; Anthropic key, router APIKEY, provider list including the local one with the `strip-billing-header` transformer.
- `~/.claude-code-router/plugins/strip-billing-header.js` — custom transformer (fallback for the billing header).
- `~/.claude-code-router/plugins/think-router.js` — `CUSTOM_ROUTER_PATH` module (source: `plugins/think-router.js` in this repo); keeps implicit thinking off the Opus `think` route (see Known problems).
- `~/.claude-code-router/logs/ccr-<timestamp>.log` — per-launch ccr logs (rotates on each restart). `LOG: true` is enabled in config.
- `~/.config/llama-swap/config.yaml` — per-model `cmd` lines, `groups` (gpu / cpu), and `ttl`.
- `/etc/systemd/system/llama-swap.service`, `/etc/systemd/system/ccr.service` — unit files; both run as user `alex`.
- `/etc/systemd/system/nvidia-persistenced.service.d/override.conf` — keeps the persistence daemon alive in real persistence mode (load-bearing for CUDA; see the persistence-daemon section above).
- `/etc/systemd/system/llama-swap.service.d/nvidia-persistenced.conf` — pulls the persistence daemon up as a dependency of llama-swap.
- `/etc/modprobe.d/gt730-fix.conf` — `nouveau modeset=1` so the GT 730 drives the desktop.
- `/etc/modprobe.d/nvidia-graphics-drivers-kms.conf` — Ubuntu package-managed, sets `nvidia-drm modeset=0`. Don't add other `NVreg_*` files here without checking `dmesg` for `unknown parameter ... ignored`; the driver silently drops anything it doesn't recognise.
- `/etc/X11/xorg.conf.d/10-gt730-only.conf` — pins Xorg to the GT 730 (`Driver "modesetting"`, `BusID "PCI:4:0:0"`, `kmsdev=/dev/dri/card0`), and forces `1920x1080` via a `Monitor` + `Screen.Display.Modes` block. The GT 730 is Kepler GK208B with HDMI 1.4 only (~340 MHz pixel clock cap); a 4K display's preferred mode (3840x2160@60Hz, 533 MHz) needs HDMI 2.0/SCDC, so nouveau fails the SCDC handshake (`Failure to read SCDC_TMDS_CONFIG: -6`, `kmsOutp ret:-22`) and the screen stays black even though Xorg reports the modeset succeeded. Without the pin Xorg picks the P100 first by PCI order and dies with `(EE) [drm] Failed to open DRM device for (null): -2` because `nvidia-drm modeset=0`. Use `modesetting`, not the legacy UMS `nouveau` Xorg driver (the latter trips on `xf86EnableIO: failed to enable I/O ports`).
- `gdm` user must be in groups `video` and `render` (`sudo usermod -aG video,render gdm`) so Xorg launched by gdm can open `/dev/fb0` and `/dev/dri/card0`. Symptom of missing membership: `(EE) open /dev/fb0: Permission denied` in `/var/lib/gdm3/.local/share/xorg/Xorg.0.log` and gdm looping on `GdmDisplay: Session never registered, failing`.
- `/etc/udev/rules.d/99-hide-p100-from-desktop.rules` strips the P100's `drm` and `graphics` nodes from `seat0` (`TAG-="seat"` + empty `ID_FOR_SEAT`). Without this, logind tries to expose the P100 as a graphics device for any Xorg session and `(EE) systemd-logind: failed to take device /dev/dri/card1: No such device` shows up in the Xorg log; on some boots this escalates from informational to a startup failure.
- `fix-gpu.service` (oneshot, `Before=display-manager.service`, runs `/usr/local/bin/fix-gpu-drivers.sh`) unbinds the P100 from `nouveau` and `modprobe`s `nvidia` + `nvidia_uvm` before GDM starts. Required because early-boot probing can attach `nouveau` to both GPUs; without this fix-up the P100 sometimes ends up under `nouveau` and CUDA fails until reboot.
- An older `/etc/X11/xorg.conf.d/00-video.conf` is retained alongside `10-gt730-only.conf`. Its only useful section now is `Device "P100" / Driver "nvidia" / Option "Ignore" "yes"`; the `GT730` and `Screen0` sections it also defines are superseded by `10-gt730-only.conf` because of lexical merge order. Do not delete `00-video.conf` without re-homing the `Ignore` somewhere.
- `~/ai-setup-docs/scripts/backup.sh` (`ai-backup.timer`, daily 03:00) writes `~/backups/ai-setup/<date>/`, which contains API keys. Only directories with a `COMPLETE` marker count as backups or get pruned. `my-ia-setup-install.sh` holds a copy of the script as a template. Model weights are not backed up.
- `LOCAL-QUALITY.md` (in this repo) — the local-quality program: findings, measurements, plan. `scripts/ccr-turn-stats.py` measures per-turn TTFT and t/s from a ccr log.
- `INVENTORY.md` (in this repo) holds a full snapshot of the live host (hardware, drivers, modprobe, udev, Xorg, systemd, ports, models). Update it when the deployed state changes.

## Client setup (Windows + Claude Code)

The Windows client should put **all** AI configuration in `C:\Users\<user>\.claude\settings.json` under `env` (not as Windows shell variables — CC reads from settings.json, and the shell takes precedence only if both are set, which is confusing). The intended balance is **Sonnet 4.6 for the main conversation, Qwen 7B for everything cheap (haiku tier, subagents, summarization), Opus 4.7 only when explicitly requested via `/think` or auto-promoted by `longContext`**. ccr already enforces that routing — the client config just rides it:

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "http://192.168.1.199:3456",
    "ANTHROPIC_AUTH_TOKEN": "<router APIKEY from config.json>",
    "ANTHROPIC_API_KEY": "",

    "ANTHROPIC_SMALL_FAST_MODEL": "claude-haiku-4-5",
    "CLAUDE_CODE_SUBAGENT_MODEL": "claude-haiku-4-5",

    "CLAUDE_CODE_ATTRIBUTION_HEADER": "0",
    "CLAUDE_CODE_ENABLE_TELEMETRY": "0",
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
    "DISABLE_NON_ESSENTIAL_MODEL_CALLS": "1",
    "DISABLE_COST_WARNINGS": "1",
    "DISABLE_MICROCOMPACT": "1",
    "CLAUDE_CODE_DISABLE_FINE_GRAINED_TOOL_STREAMING": "1",

    "API_TIMEOUT_MS": "600000",
    "BASH_DEFAULT_TIMEOUT_MS": "120000"
  },
  "permissions": { "defaultMode": "auto" },
  "skipAutoPermissionPrompt": true
}
```

Both `ANTHROPIC_SMALL_FAST_MODEL` and `CLAUDE_CODE_SUBAGENT_MODEL` point at `claude-haiku-4-5`, which the ccr `local` provider claims and routes to Qwen 7B locally — so haiku-tier internal calls (title generation, prompt expansion, summarization) and subagents without an explicit model are free. Anthropic-issued IDs (`claude-haiku-4-5`) are preferred over passing the raw local model id (`qwen2.5-coder-7b`) so the same `settings.json` keeps working if ccr is bypassed or replaced.

**Pitfalls to actively avoid in this file:**

- `CLAUDE_CODE_SUBAGENT_MODEL` set to a haiku-tier id sends subagents to whatever `local` serves. In the classic layout that is Qwen 2.5 7B, which cannot use tools and can invent results (see Known problems). The configuration above predates this finding and is not a recommendation.

- `"permissions": { "defaultMode": "auto" }` makes every action call a `claude-sonnet-5` classifier. `think-router.js` routes it to Sonnet 4.6 (Opus before 2026-11-29), and it is billed even in local sessions (see Known problems). `claude-local.ps1` overrides it with `--permission-mode acceptEdits`.
- A top-level `"model": "claude-haiku-4-5"` (or any haiku-tier id) sends every conversation turn through the local model, because ccr's `background` rule catches every id containing `claude` and `haiku`. That destroys the Sonnet/Opus balance — only set `model` if you truly want all turns local.
- `"DISABLE_PROMPT_CACHING": "1"` looks like a cost-saver but is the opposite: it removes Anthropic's ~90% prefix-cache discount, so every Sonnet/Opus turn pays full input cost. Leave prompt caching enabled.
- `ANTHROPIC_DEFAULT_HAIKU_MODEL` is **not** a Claude Code variable — `ANTHROPIC_SMALL_FAST_MODEL` is the real name. Setting the wrong one is a silent no-op.
- An `API_TIMEOUT_MS` ≤ 120 s will time out long Opus + thinking + tool-use turns, which are the ones it is most worth waiting for. Match the server-side `API_TIMEOUT_MS` in `~/.claude-code-router/config.json` (600 s).

## Editing rules specific to this doc

- **Token placeholders are intentional.** `sk-llama-cpp-CAMBIAR-POR-TOKEN-PROPIO` and `sk-ant-TU-API-KEY-ANTHROPIC` must stay as placeholders — never substitute a real key, even if the user pastes one. If a real key appears, flag it and ask before committing.
- The router APIKEY in `~/.claude-code-router/config.json` and the Windows `ANTHROPIC_AUTH_TOKEN` are the **same value**. Change one → change all uses.
- Ports (`8001`, `3456`, `3000`) and the host IP `192.168.1.199` appear in multiple sections. Treat them as global constants — search-and-replace across the whole doc when changed.
- The legacy `ccr.service` unit declares `Wants=`/`After=llama-server.service`. That unit name does not exist on this host (we use `llama-swap.service`); it's a harmless dangling reference. If you ever recreate the unit file, point it at `llama-swap.service` instead.
- CUDA arch is pinned to `60` (Pascal / P100). Don't change without confirming the target GPU.
- README.md and the install script are in English; keep new content in English.
- The host has a second NVIDIA GPU (GT 730) for the desktop. **Don't propose `prime-select nvidia`, swapping to the 470 legacy driver, or "consolidating" the two drivers** — those changes break CUDA on the P100. The intended layout is `nvidia` for `03:00.0` only, `nouveau` for `04:00.0`.
- `nvidia-persistenced` is part of the runtime contract, not optional. If you see it stopped or `Disabled`, the GPU path is broken regardless of what `nvidia-smi` says.

## Common verification commands

```bash
# Service health (note: nvidia-persistenced is required for GPU inference)
systemctl is-active nvidia-persistenced llama-swap ccr
docker ps --filter name=open-webui

# Confirm GPU is actually being used (not silent CPU fallback)
nvidia-smi --query-gpu=persistence_mode,memory.used,utilization.gpu --format=csv
# After hitting a model: persistence=Enabled, memory ~8.6 GB, util > 0.
# If memory stays at 0 MiB while the model answers, you're on CPU; check
# nvidia-persistenced and `dmesg | grep nvidia-modeset`.

# What models llama-swap exposes and which is loaded
curl -sS http://localhost:8001/v1/models | jq
curl -sS http://localhost:8001/running | jq

# Anthropic-side smoke test through ccr
curl -sS -X POST -H "Authorization: Bearer <router APIKEY>" \
     -H "Content-Type: application/json" -H "anthropic-version: 2023-06-01" \
     http://localhost:3456/v1/messages \
     -d '{"model":"claude-sonnet-4-6","max_tokens":50,"messages":[{"role":"user","content":"hi"}]}'

# Tail ccr's per-turn timings (find prompt_n / cache_n / predicted_per_second)
LOG=~/.claude-code-router/logs/$(ls -t ~/.claude-code-router/logs/ | head -1)
grep '"timings"' "$LOG" | tail

# Live logs
sudo journalctl -u llama-swap -f
sudo journalctl -u ccr -f
docker logs -f open-webui
```
