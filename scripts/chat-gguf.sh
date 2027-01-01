#!/bin/bash
# chat-gguf.sh FILE.gguf [llama-server args]: chat in the browser with any GGUF that llama.cpp supports.
# Opens on http://127.0.0.1:8090 (this computer only, no key). Ctrl+C stops it and frees the GPU.
# CTX=16384 context tokens, MARGIN=768 MiB of VRAM left for the desktop, PORT=8090.
set -euo pipefail
[ $# -ge 1 ] && [ -f "$1" ] || { echo "usage: $0 FILE.gguf [llama-server args]" >&2; exit 2; }
F=$(readlink -f "$1"); shift
for s in mistral strata llama-swap; do
  if systemctl is-active --quiet "$s"; then echo "$s is using the GPU. Stop it first: sudo systemctl stop $s" >&2; exit 3; fi
done
T=(); [ -t 0 ] && T=(-it)
echo "Loading $(basename "$F"). Then open http://127.0.0.1:${PORT:-8090}"
exec docker run --rm "${T[@]}" --name chat-gguf --gpus all --user "$(id -u):$(id -g)" \
  --cap-drop ALL --security-opt no-new-privileges --read-only --tmpfs /tmp -e HOME=/tmp \
  -p "127.0.0.1:${PORT:-8090}:8090" -e LD_LIBRARY_PATH=/src/build/bin \
  -v "${LLAMA_DIR:-$HOME/llama.cpp-mistral}:/src:ro" -v "$(dirname "$F"):/m:ro" \
  llamacpp-build:cuda13 /src/build/bin/llama-server -m "/m/$(basename "$F")" \
  --host 0.0.0.0 --port 8090 -c "${CTX:-16384}" -np 1 -ctk q8_0 -ctv q8_0 \
  --fit on --fit-target "${MARGIN:-768}" --jinja "$@"
