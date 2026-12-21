#!/usr/bin/env bash
# Start Claude Code with Mistral 5 Nano on Basalt as the only model: no ccr, no Anthropic account, nothing billed.
# Meant for executing a plan that Opus 5.5 wrote in a normal Claude Code session (PLAN.md or similar in the project).
#
#   ai-mode mistral                  # first, if the coding model is not running
#   scripts/claude-mistral.sh        # interactive session in the current folder
#   scripts/claude-mistral.sh -p "Do step 3 of PLAN.md ..."   # extra args go to claude
#
# These are the settings measured on 2026-12-21 (LOCAL-QUALITY.md):
# - The session shows claude-sonnet-4-6: Basalt answers to that name, and Claude Code knows its limits.
# - Auto-compact at 150K tokens, although the server takes 262K: quality drops in very long contexts.
# - CLAUDE_CONFIG_DIR is separate, so ~/.claude settings (auto mode, credentials, connectors) do not apply here.
#   User-level memory and settings are therefore not shared; the project's CLAUDE.md still is.
# - No subagents: the server handles one request at a time. ALLOW_AGENTS=1 lifts it.
# - Never auto mode: its safety classifier would be answered by the local model.
set -euo pipefail

API=http://127.0.0.1:8080
KEY=$(cat "$HOME/strata-poc/basalt/secrets/api_key")
PERMISSION_MODE="${PERMISSION_MODE:-acceptEdits}"
[ "$PERMISSION_MODE" = auto ] && { echo "claude-mistral: auto mode is not supported here" >&2; exit 1; }

served=$(curl -s -m 10 -H "Authorization: Bearer $KEY" "$API/v1/models" | python3 -I -c 'import json,sys; print(json.load(sys.stdin)["data"][0]["id"])' 2>/dev/null || true)
[ "$served" = mistral5-nano ] || { echo "claude-mistral: :8080 serves '${served:-nothing}'. Run: ai-mode mistral" >&2; exit 1; }

export CLAUDE_CONFIG_DIR="${CLAUDE_CONFIG_DIR_MISTRAL:-$HOME/.claude-mistral}"
unset ANTHROPIC_API_KEY
export ANTHROPIC_BASE_URL=$API ANTHROPIC_AUTH_TOKEN="$KEY"
export ANTHROPIC_MODEL=claude-sonnet-4-6 ANTHROPIC_SMALL_FAST_MODEL=claude-sonnet-4-6 CLAUDE_CODE_SUBAGENT_MODEL=claude-sonnet-4-6
export CLAUDE_CODE_AUTO_COMPACT_WINDOW="${WINDOW:-150000}" CLAUDE_CODE_MAX_OUTPUT_TOKENS="${MAX_OUTPUT:-32000}"
export CLAUDE_CODE_ATTRIBUTION_HEADER=0 CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 DISABLE_NON_ESSENTIAL_MODEL_CALLS=1
export API_TIMEOUT_MS=1200000

NO_AGENTS=(--disallowedTools Agent)
[ "${ALLOW_AGENTS:-0}" = 1 ] && NO_AGENTS=()
exec claude "${NO_AGENTS[@]}" --permission-mode "$PERMISSION_MODE" "$@"
