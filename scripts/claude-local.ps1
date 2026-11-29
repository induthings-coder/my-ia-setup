<#
.SYNOPSIS
  Start Claude Code with every main-conversation turn on the local Strata model.

.DESCRIPTION
  Your normal %USERPROFILE%\.claude\settings.json still applies (ccr URL, router token,
  haiku-tier ids). This launcher only adds, for this session:

  - --model "local,<id>": ccr sends "provider,model" ids straight to that provider and
    skips its longContext (>60K) and think rules, so no turn escalates to Opus by itself.
  - CLAUDE_CODE_MAX_CONTEXT_TOKENS: Claude Code does not know the local model, so it would
    assume a much larger window and compact too late. With the real window it compacts
    before Strata rejects the request.
  - CLAUDE_CODE_MAX_OUTPUT_TOKENS: otherwise Claude Code asks for max_tokens=32000 and
    reserves that much of the window for the reply, so it compacts far too early.
  - --permission-mode acceptEdits: overrides "defaultMode": "auto" in settings.json. Auto mode
    runs a safety classifier before each action; it always asks for claude-sonnet-5 with a
    "thinking" field, so ccr's think rule sends it to Opus 4.7 (billed). On 2026-11-29 that
    billed ~4.4M Opus input tokens in a "local" session. Do not switch to auto mode
    (Shift+Tab) inside a local session.
  - --disallowedTools Agent: no subagents. With Strata at PARALLEL=1, parallel subagents queue
    behind each other, hit ccr's 300 s headers timeout and retry from scratch; on 2026-11-29
    four of them ran for 6 h without a report and starved the main thread. -AllowAgents lifts it.

  Switch back inside the session with:  /model claude-sonnet-4-6
  Go local from a normal session with:  /model local,qwen3.8-flash-next-iq3_xxs

.EXAMPLE
  .\claude-local.ps1
  .\claude-local.ps1 -Context 65536 -- -c       # extra args after -- go to claude
#>
param(
  [string]$Model   = "local,qwen3.8-flash-next-iq3_xxs",
  # Must match CONTEXT of the strata container (128k = 131072).
  [int]$Context    = 131072,
  [int]$MaxOutput  = 8192,
  # Never "auto": see above.
  [ValidateSet("acceptEdits", "manual", "plan", "dontAsk")]
  [string]$PermissionMode = "acceptEdits",
  [switch]$AllowAgents,
  [Parameter(ValueFromRemainingArguments = $true)] [string[]]$ClaudeArgs
)

# Passed as a file: Windows PowerShell 5.1 mangles the quotes of a JSON string given to a native exe.
$settingsFile = Join-Path $env:TEMP "claude-local-settings.json"
@{
  env = @{
    CLAUDE_CODE_MAX_CONTEXT_TOKENS = "$Context"
    CLAUDE_CODE_MAX_OUTPUT_TOKENS  = "$MaxOutput"
  }
} | ConvertTo-Json -Compress | Set-Content -Encoding ascii $settingsFile

$noAgents = if ($AllowAgents) { @() } else { @("--disallowedTools", "Agent") }

# The variadic --disallowedTools goes before another option so it cannot swallow a prompt.
& claude --model $Model @noAgents --permission-mode $PermissionMode --settings $settingsFile @ClaudeArgs
