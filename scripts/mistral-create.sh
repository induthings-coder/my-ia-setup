#!/usr/bin/env bash
# Create the production container "mistral": Mistral 5 Nano (MXFP4) on Basalt, 262,144-token window, loopback and the Docker bridge (172.17.0.1, for Open WebUI), never the LAN.
# The benchmark scripts use another container ("basalt") and another data folder, so they cannot change this one.
# Start and stop it with ai-mode, not with docker.
set -euo pipefail
ROOT="$HOME/strata-poc/basalt"
CONTEXT="${CONTEXT:-262144}"
IMAGE="${IMAGE:-basalt:0.12.0}"   # 0.10.0 until 2026-12-30
VRAM_RESERVE_MIB="${VRAM_RESERVE_MIB:-2048}"   # VRAM left free for the desktop and browser (since 2026-12-30)
docker container inspect mistral >/dev/null 2>&1 && { echo "container mistral already exists; remove it first to recreate it" >&2; exit 1; }
mkdir -p "$ROOT/data-prod"; chmod 700 "$ROOT/data-prod"
cat > "$ROOT/data-prod/basalt_config.json" <<J
{ "version": 2, "models": [{ "model": "/models/Mistral-5-Nano-Preview-MXFP4.basalt", "alias": "mistral5-nano", "gpu": 0, "max-context": $CONTEXT, "fit-max-tokens": true }], "engine": { "vram-reserve-mib": $VRAM_RESERVE_MIB }, "server": { "port": 8080 } }
J
docker create --name mistral --gpus all --ulimit memlock=-1:-1 --ulimit core=0 --read-only --tmpfs /tmp \
  --cap-drop ALL --security-opt no-new-privileges --pids-limit 2048 \
  -v "$ROOT/data-prod:/data" -v "$HOME/strata-poc/models/basalt-mistral5:/models:ro" -v "$ROOT/secrets:/run/secrets:ro" \
  -p 127.0.0.1:8080:8080 -p 172.17.0.1:8080:8080 "$IMAGE" --api-key-file /run/secrets/api_key
