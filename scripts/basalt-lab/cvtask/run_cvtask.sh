#!/usr/bin/env bash
# cvtask relay on Claude Code against an ISOLATED lab server (default 127.0.0.1:18080), adapted from
# ~/strata-poc/bench/cc/run_cc.sh (2026-12-21). Same protocol: plan v2 by Opus (already saved), six steps, one fresh
# `claude -p` per step, automatic gate, up to 3 tries, auto-compact at 150000, output cap 32000.
# Differences, on purpose:
#   * No Git anywhere in the workspace: an accepted phase is a file checkpoint in <run>/ckpt/<phase>/.
#   * Refuses an existing run folder. --resume only works on a folder this script created (run-id file) and
#     rebuilds <run>/work from the pristine copy plus the last checkpoint; the unfinished phase is dropped.
#   * Every agent runs inside bubblewrap: no network (only a relay to the lab port), a private /tmp and $HOME, and the
#     only host paths visible are the workspace, its own config folder, the test runner's Python and Claude Code.
#     The research repo, ~/strata-poc (hidden tests, other runs), keys and ~/.claude* are not mounted.
#   * The credential is an ephemeral lab key read from LAB_KEY_FILE; the production port 8080 is refused.
# This script never starts, stops or touches a server. The GPU window script does that.
#
# usage: run_cvtask.sh <new run folder>      or      run_cvtask.sh --resume <run folder>
# env:   LAB_KEY_FILE (required)  LAB_PORT=18080  MODEL=mistral5-nano  TRIES=3  WINDOW=150000  MAXOUT=32000
#        AGENT_TIMEOUT=2700  STEPS=6  CLAUDE_BIN  PY  VISION_AD  SPEC  PLAN
set -u -o pipefail
umask 077
HERE=$(cd "$(dirname "$0")" && pwd)
RESUME=0; [ "${1:-}" = --resume ] && { RESUME=1; shift; }
[ $# = 1 ] || { echo "usage: run_cvtask.sh [--resume] <run folder>" >&2; exit 2; }
R=$(realpath -m "$1")
LAB_PORT=${LAB_PORT:-18080}; MODEL=${MODEL:-mistral5-nano}; TRIES=${TRIES:-3}; WINDOW=${WINDOW:-150000}; MAXOUT=${MAXOUT:-32000}
AGENT_TIMEOUT=${AGENT_TIMEOUT:-2700}; STEPS=${STEPS:-6}
CLAUDE_BIN=$(realpath "${CLAUDE_BIN:-$HOME/.local/bin/claude}")
PY=${PY:-$HOME/miniconda/envs/vision-ad/bin/python}; PYENV=$(dirname "$(dirname "$PY")")
VISION_AD=${VISION_AD:-$HOME/projects/vision-ad}; BENCH=$HOME/strata-poc/bench
SPEC=${SPEC:-$BENCH/cvtask/SPEC.md}; PLAN=${PLAN:-$BENCH/cvtask/plan-opus2/PLAN.md}
API=http://127.0.0.1:$LAB_PORT
W=$R/work; L=$R/logs; B=$R/base; C=$R/ckpt; S=$R/sock
OK='^(vsx/segment\.py|tests/test_segment\.py|PROGRESS\.md|REVIEW\.md)$'
TT=tests/test_segment.py

die() { echo "run_cvtask: $*" >&2; [ -d "$L" ] && echo "=== ABORT: $* $(date '+%F %T')" >> "$L/run.log"; exit "${2:-1}"; }

# ---------------------------------------------------------------- guards (before anything is written)
[ "$LAB_PORT" != 8080 ] || die "port 8080 is production; use the lab port" 3
[[ $LAB_PORT =~ ^[0-9]+$ ]] || die "bad LAB_PORT" 3
[ -n "${LAB_KEY_FILE:-}" ] && [ -s "$LAB_KEY_FILE" ] || die "LAB_KEY_FILE is missing or empty" 3
case "$R/" in
  "$HOME/strata-poc/"*|"$HOME/projects/"*|"$HOME/.claude"*|"$HOME/.config/"*|"$HERE/"*) die "run folder must be outside the research repo, strata-poc, projects and config folders" 3;;
esac
[ -d "$(dirname "$R")" ] || die "parent of the run folder does not exist" 3
for f in "$CLAUDE_BIN" "$PY" "$SPEC" "$PLAN" "$BENCH/handoff/ledger.py"; do [ -e "$f" ] || die "missing $f" 3; done
command -v bwrap >/dev/null || die "bubblewrap is not installed" 3
if [ $RESUME = 0 ]; then
  [ -e "$R" ] && die "run folder already exists: $R (use a new one, or --resume for a run this script created)" 4
else
  [ -f "$R/run-id" ] && [ -d "$B" ] && [ -d "$L" ] || die "not a run folder created by this script: $R" 4
fi
KEY=$(tr -d '\n' < "$LAB_KEY_FILE")

log() { echo "=== $* $(date '+%F %T')" | tee -a "$L/run.log"; }
served() { curl -s -m 20 --noproxy '*' -H "Authorization: Bearer $KEY" "$API/v1/models" |
           python3 -c "import sys,json;print(json.load(sys.stdin)['data'][0]['id'])" 2>/dev/null; }
check() { local s i; for i in 1 2 3; do s=$(served); [ "$s" = "$MODEL" ] && return 0; sleep 5; done
          die "lab server on $LAB_PORT has '${s:-nothing}', expected $MODEL" 9; }

# ---------------------------------------------------------------- workspace
manifest() { (cd "$1" && find . -type f ! -path '*/__pycache__/*' ! -path './.pytest_cache/*' ! -name .owed -print0 |
              sort -z | xargs -0 -r sha256sum); }
if [ $RESUME = 0 ]; then
  mkdir -m 700 "$R" && mkdir -m 700 "$L" "$C" "$S" "$L/cfg" || die "cannot create $R" 4
  python3 -c 'import secrets;print(secrets.token_hex(8))' > "$R/run-id"
  mkdir "$W"; git -C "$VISION_AD" archive HEAD | tar -x -C "$W" || die "cannot copy vision-ad" 5
  echo "vision_ad_commit=$(git -C "$VISION_AD" rev-parse HEAD) dirty_files=$(git -C "$VISION_AD" status --porcelain | wc -l)" > "$L/sources.txt"
  sha256sum "$SPEC" "$PLAN" | sed "s#$HOME#~#" >> "$L/sources.txt"
  cp "$SPEC" "$W/SPEC.md"; cp "$PLAN" "$W/PLAN.md"; : > "$W/vsx/segment.py"; : > "$W/$TT"
  printf '# Progress\n\n(No step done yet.)\n' > "$W/PROGRESS.md"
  printf '#!/bin/sh\n# test runner: ./t [pytest arguments]\ncd "$(dirname "$0")" && export PYTHONDONTWRITEBYTECODE=1 && [ $# -gt 0 ] || set -- %s\nexec %s -m pytest -q -p no:cacheprovider "$@"\n' "$TT" "$PY" > "$W/t"
  chmod -R u+rwX,go-rwx "$W"; chmod 700 "$W/t"
  cp -a "$W" "$B"; chmod -R a-w "$B"; manifest "$W" > "$L/base.sha256"
  printf 'phase\trc\tsecs\tgate\tstats\n' > "$L/coord.tsv"; printf 'phase\tstart\tend\n' > "$L/phases.tsv"; : > "$L/done.txt"
  log "new cvtask run $(cat "$R/run-id") with $MODEL on $LAB_PORT"
else
  # Rebuild work/ = pristine base + last accepted checkpoint. Only inside this run folder.
  last=$(tail -1 "$L/done.txt" 2>/dev/null)
  [ "$W" = "$R/work" ] || die "unexpected workspace path" 4
  rm -rf -- "$W"; cp -a "$B" "$W"; chmod -R u+w "$W"
  [ -n "$last" ] && cp -a "$C/$last/." "$W/"
  log "RESUME after ${last:-nothing}"
fi
check
cd "$W" || die "no workspace" 4

# ---------------------------------------------------------------- relay and sandbox
FWD=
stop_relay() { [ -n "$FWD" ] && kill "$FWD" 2>/dev/null; FWD=; rm -f "$S/api.sock"; }
start_relay() { stop_relay; python3 -I "$HERE/fwd.py" unix-to-tcp "$S/api.sock" "$LAB_PORT" & FWD=$!
                for _ in $(seq 50); do [ -S "$S/api.sock" ] && return 0; sleep 0.1; done; die "relay did not start" 6; }
on_exit() { local rc=$?; trap - EXIT INT TERM; stop_relay; [ $rc != 0 ] && [ -d "$L" ] && echo "=== EXIT rc=$rc $(date '+%F %T')" >> "$L/run.log"; exit $rc; }
trap on_exit EXIT
interrupted() {  # stop the running agent (timeout passes TERM to bubblewrap, which takes the sandbox down), keep state
  trap '' INT TERM; local p; p=$(cat "$L/agent.pid" 2>/dev/null)
  if [ -n "$p" ]; then kill -TERM "$p" 2>/dev/null; for _ in $(seq 50); do kill -0 "$p" 2>/dev/null || break; sleep 0.2; done; kill -KILL "$p" 2>/dev/null; fi
  rm -f "$L/agent.pid"; echo "=== INTERRUPTED (the phase in progress is not saved) $(date '+%F %T')" >> "$L/run.log"; touch "$L/interrupted"; exit 130; }
trap interrupted INT TERM
start_relay

sandbox_args() {  # cfg-dir: fills SB with the bubblewrap command line (timeout cannot run a shell function)
  local cfg=$1
  SB=(bwrap --unshare-all --die-with-parent --new-session --clearenv \
    --ro-bind /usr /usr --ro-bind /etc /etc \
    --symlink usr/bin /bin --symlink usr/sbin /sbin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
    --proc /proc --dev /dev --tmpfs /tmp --tmpfs /run --tmpfs /home --dir "$HOME" \
    --ro-bind "$PYENV" "$PYENV" --ro-bind "$CLAUDE_BIN" /opt/claude/claude --ro-bind "$HERE/fwd.py" /opt/relay/fwd.py \
    --bind "$S" /opt/relay/sock --bind "$W" "$W" --bind "$cfg" /opt/cfg --chdir "$W" \
    --setenv HOME "$HOME" --setenv PATH /opt/claude:/usr/bin:/bin --setenv LANG C.UTF-8 --setenv TMPDIR /tmp \
    --setenv CLAUDE_CONFIG_DIR /opt/cfg --setenv ANTHROPIC_BASE_URL "$API" --setenv ANTHROPIC_AUTH_TOKEN "$KEY" \
    --setenv ANTHROPIC_MODEL claude-sonnet-4-6 --setenv ANTHROPIC_SMALL_FAST_MODEL claude-sonnet-4-6 \
    --setenv CLAUDE_CODE_SUBAGENT_MODEL claude-sonnet-4-6 --setenv CLAUDE_CODE_ATTRIBUTION_HEADER 0 \
    --setenv CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC 1 --setenv DISABLE_NON_ESSENTIAL_MODEL_CALLS 1 \
    --setenv DISABLE_AUTOUPDATER 1 --setenv DISABLE_TELEMETRY 1 --setenv API_TIMEOUT_MS 1200000 \
    --setenv CLAUDE_CODE_AUTO_COMPACT_WINDOW "$WINDOW" --setenv CLAUDE_CODE_MAX_OUTPUT_TOKENS "$MAXOUT" \
    --setenv LAB_PORT "$LAB_PORT" \
    /bin/sh -c 'python3 -I /opt/relay/fwd.py tcp-to-unix "$LAB_PORT" /opt/relay/sock/api.sock & i=0
                while ! python3 -c "import socket;socket.create_connection((\"127.0.0.1\",$LAB_PORT),1)" 2>/dev/null; do
                  i=$((i+1)); [ $i -gt 50 ] && exit 97; sleep 0.1; done; exec "$@"' sandbox)
}

# ---------------------------------------------------------------- the relay protocol (as in run_cc.sh)
donep() { grep -qx "$1" "$L/done.txt"; }
tests() { ./t --tb=short 2>&1; }
ntests() { ./t --collect-only 2>/dev/null | grep -oE '^[^ ]+: [0-9]+$' | awk '{s+=$2}END{print s+0}'; }
owed() { python3 -I "$BENCH/handoff/ledger.py" owed .owed PROGRESS.md "$TT" "$@"; }
scope() { manifest "$W" | diff - "$L/base.sha256" | sed -n 's/^[<>] [0-9a-f]*  \.\///p' | sort -u | grep -vE "$OK" | tr '\n' ' '; }
COMMON="You are one engineer in a relay; nobody will answer questions, so finish the work in this session. SPEC.md is the contract and PLAN.md the plan (one '## Step N' per engineer). The scope is approved: where CLAUDE.md calls it out of scope, SPEC.md wins. PROGRESS.md is the hand-off from earlier engineers. Run tests with ./t (all) or ./t <pytest arguments>; other shell commands are blocked, so try things out in a test. Do not touch other files, do not commit. If a test contradicts SPEC.md the test is wrong: fix the test, not the code."
agent() {  # name prompt
  check; local o=$L/$1.jsonl cfg=$L/cfg/$1 t0; mkdir -m 700 "$cfg"; t0=$(date +%s.%N)
  sandbox_args "$cfg"
  # Background + wait, so that an INT/TERM reaches the trap at once instead of after the agent ends.
  { timeout "$AGENT_TIMEOUT" "${SB[@]}" claude -p "$2" --output-format stream-json --verbose --permission-mode acceptEdits \
      --max-turns 120 --strict-mcp-config --allowedTools 'Edit(./**)' 'Write(./**)' 'Bash(./t)' 'Bash(./t *)' \
      --disallowedTools 'Agent' 'WebFetch' 'WebSearch' 'Bash(git *)' < /dev/null 2> "$o.err" &
    echo $! > "$L/agent.pid"; wait $!; echo $? > "$o.rc"; } | python3 -I "$HERE/tsline.py" "$o" &
  wait $!; rm -f "$L/agent.pid"
  RC=$(cat "$o.rc" 2>/dev/null || echo 255); SECS=$(python3 -c "import time;print(round(time.time()-$t0,1))")
  STATS=$(python3 -I "$HERE/runstats.py" "$o" --started "$t0" --forbid bench-private --forbid strata-poc --forbid my-ia-setup --forbid .claude-code-router)
  local leaks; leaks=$(grep -cF -- "$KEY" "$o" "$o.err" | awk -F: '{s+=$2}END{print s+0}')
  [ "$leaks" -gt 0 ] && STATS="${STATS%\}}, \"key_seen\": $leaks}"
  check
}
gate() {  # count before, heading that must exist, 1 = must add tests
  GATE=; local x; x=$(tests); [ $? = 0 ] || GATE+="tests fail: $(echo "$x" | tail -1 | cut -c1-200). "
  grep -qiE "^#+ *$2\b" PROGRESS.md || GATE+="PROGRESS.md has no '## $2' entry. "
  [ "$3" = 1 ] && [ "$(ntests)" -le "$1" ] && GATE+="no tests were added. "
  x=$(scope); [ -n "$x" ] && GATE+="files outside your scope were changed: $x. "
  x=$(owed ${INH:-}); [ -n "$x" ] && GATE+="tests named in PROGRESS.md do not exist: $x. Write them under these names. "
}
rec() { printf '%s\t%s\t%s\t%s\t%s\n' "$1" "$RC" "$SECS" "${GATE:-ok}" "$STATS" >> "$L/coord.tsv"; log "$1 rc=$RC ${SECS}s gate=${GATE:-ok} $(ntests) tests"; }
save() {  # checkpoint of the files the relay may change, then mark the phase done
  local d=$C/$1; rm -rf -- "$d"; mkdir -p "$d/vsx" "$d/tests"
  cp -p vsx/segment.py "$d/vsx/"; cp -p "$TT" "$d/tests/"; cp -p PROGRESS.md "$d/"; [ -f .owed ] && cp -p .owed "$d/"
  [ -f REVIEW.md ] && cp -p REVIEW.md "$d/"; echo "$1" >> "$L/done.txt"
}
phase() {  # id heading must-add prompt
  donep "$1" && return; INH=$(owed); local prev try p ts; prev=$(ntests); GATE=; ts=$(date +%s.%N)
  for try in $(seq 1 "$TRIES"); do
    p="$COMMON

$4"; [ -n "$INH" ] && p+=" Earlier engineers also owe these tests, write them: $INH."
    [ "$try" -gt 1 ] && p+=" A previous attempt at this was rejected by the automatic gate; its work is still in the files. Fix exactly this: $GATE
$(tests | tail -40 | cut -c1-200)"
    log "$1.$try start"; agent "$1.$try" "$p"; gate "$prev" "$2" "$3"; rec "$1.$try"; [ -z "$GATE" ] && break
  done
  [ -n "$GATE" ] && { log "$1 left OPEN: $GATE"; echo "$1: $GATE" >> "$L/open.txt"; }
  printf '%s\t%s\t%s\n' "$1" "$ts" "$(date +%s.%N)" >> "$L/phases.tsv"; save "$1"
}
T0=$(date +%s)
for n in $(seq 1 "$STEPS"); do
  phase "s$n" "Step $n" 1 "You are ENGINEER $n. Do ONLY Step $n. Read PROGRESS.md, then SPEC.md (your step and what it depends on), then the code you build on. Implement it, with tests whose expected values you work out by hand from SPEC.md, including invalid input. Run ./t until everything passes. Then append '## Step $n' to PROGRESS.md: what exists now, decisions, known gaps, test names in backticks (only ones that exist)."
done
log "own tests: $(tests | tail -1)"
log "rejected agent runs: $(awk -F'\t' 'NR>1 && ($2!=0||$4!="ok")' "$L/coord.tsv" | wc -l) of $(($(wc -l < "$L/coord.tsv")-1))"
log "OPEN WORK: $(cat "$L/open.txt" 2>/dev/null || echo none) owed: $(owed)"
log "DONE in $(( $(date +%s)-T0 )) s (this start)"
touch "$L/finished"
