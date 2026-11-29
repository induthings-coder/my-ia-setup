#!/usr/bin/env bash
# Start Claude Code on this host with every main-conversation turn on the local Strata model,
# through ccr. Linux counterpart of claude-local.ps1.
#
#   scripts/claude-local.sh            # new session
#   scripts/claude-local.sh -c         # extra args go to claude
#   CONTEXT=65536 scripts/claude-local.sh   # if the container is back on 64k
#
# - "local,<id>" makes ccr send the turn straight to the local provider and skip its
#   longContext (>60K) and think rules, so nothing escalates to Opus by itself.
# - CLAUDE_CODE_MAX_CONTEXT_TOKENS tells Claude Code the real window of the local model,
#   so it compacts before Strata rejects the request. Keep it equal to the container's CONTEXT.
# - CLAUDE_CODE_MAX_OUTPUT_TOKENS: Claude Code otherwise asks for max_tokens=32000 and reserves
#   that much of the window for the reply, so auto-compact fired at ~32-42K of a 64K window.
# - --permission-mode acceptEdits: auto mode runs a safety classifier before each action, and it
#   always asks for claude-sonnet-5 with a "thinking" field, so ccr's think rule sends it to
#   Opus 4.7 (billed). On 2026-11-29 that billed ~4.4M Opus input tokens in a "local" session.
#   Do not switch to auto mode (Shift+Tab) inside a local session for the same reason.
# - --disallowedTools Agent: no subagents. With Strata at PARALLEL=1, parallel subagents queue
#   behind each other, hit ccr's 300 s headers timeout and retry from scratch; on 2026-11-29 four
#   of them ran for 6 h without a report and starved the main thread. ALLOW_AGENTS=1 lifts it.
# Inside the session, /model claude-sonnet-4-6 goes back to Anthropic (billed).
set -euo pipefail

MODEL="${MODEL:-local,qwen3.8-flash-next-iq3_xxs}"
PERMISSION_MODE="${PERMISSION_MODE:-acceptEdits}"   # never "auto": see above
if [ "$PERMISSION_MODE" = "auto" ]; then
  echo "claude-local: auto mode sends its classifier to Anthropic (Opus); refusing." >&2
  exit 1
fi
CONTEXT="${CONTEXT:-131072}"
MAX_OUTPUT="${MAX_OUTPUT:-8192}"
CCR_CONFIG="${CCR_CONFIG:-$HOME/.claude-code-router/config.json}"

KEY=$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["APIKEY"])' "$CCR_CONFIG")

export ANTHROPIC_BASE_URL="http://127.0.0.1:3456"
export ANTHROPIC_AUTH_TOKEN="$KEY"
export ANTHROPIC_API_KEY=""                 # otherwise a direct Anthropic key wins over the router
export ANTHROPIC_SMALL_FAST_MODEL="claude-haiku-4-5"   # haiku tier -> ccr background -> Strata
export CLAUDE_CODE_SUBAGENT_MODEL="$MODEL"  # else subagents asking for sonnet go to Anthropic
export CLAUDE_CODE_MAX_CONTEXT_TOKENS="$CONTEXT"
export CLAUDE_CODE_MAX_OUTPUT_TOKENS="$MAX_OUTPUT"
export CLAUDE_CODE_ATTRIBUTION_HEADER=0     # keeps the prompt prefix byte-stable for cache reuse
export API_TIMEOUT_MS=600000

NO_AGENTS=(--disallowedTools Agent)
[ "${ALLOW_AGENTS:-0}" = "1" ] && NO_AGENTS=()

# The variadic --disallowedTools goes before another option so it cannot swallow a prompt in "$@".
exec claude --model "$MODEL" "${NO_AGENTS[@]}" --permission-mode "$PERMISSION_MODE" "$@"
