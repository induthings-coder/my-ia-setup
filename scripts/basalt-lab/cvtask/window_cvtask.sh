#!/usr/bin/env bash
# ONE authorised exclusive GPU window: cvtask reference run of stock Basalt 0.12.0 (production settings) on a lab port.
# Stops production, runs a lab copy of the engine on 127.0.0.1:18080 with an ephemeral key, runs run_cvtask.sh, and
# ALWAYS restores production (trap on exit, error or signal) and checks it. Grading runs on CPU after the restore.
#
# usage: window_cvtask.sh --authorised-gpu-window      env: RUNS=~/basalt-cvtask-runs  WINDOW_LIMIT_MIN=120  TASK=cvtask|long24
#        DRY_RUN=1: preflight checks only, against live production, read-only; nothing is stopped.
# Stop criteria: WINDOW_LIMIT_MIN for the whole relay; memory pressure (monitor.py stops the lab engine: GPU free < 700 MiB
# or host RAM available < 1200 MiB for 5 s); a lab engine that dies twice; the operator's Ctrl-C. Each one ends in restore.
set -u -o pipefail
umask 077
HERE=$(cd "$(dirname "$0")" && pwd); LAB=$(dirname "$HERE")
[ "${1:-}" = --authorised-gpu-window ] || { echo "Needs an explicit, current authorisation: --authorised-gpu-window" >&2; exit 2; }
source "$HERE/validation.sh" || exit 4
check_datasets || exit 4
LIMIT=$(( ${WINDOW_LIMIT_MIN:-120} * 60 )); export TASK=${TASK:-cvtask}
source "$HERE/window_lib.sh" || exit 4
J[task]=$TASK
stop_production
lab_up || { say "lab engine did not start"; exit 5; }
say "lab ready in ${J[lab_load_s]} s; relay starts"
t0=$(t); deadline=$(( $(date +%s) + LIMIT )); restarts=0; args=("$RUN")
while :; do
  left=$(( deadline - $(date +%s) )); [ $left -gt 60 ] || { J[stop_reason]=time_limit; break; }
  LAB_KEY_FILE=$WIN/key LAB_PORT=$PORT timeout --signal=TERM "$left" bash "$HERE/run_cvtask.sh" "${args[@]}"; rc=$?
  J[relay_rc]=$rc
  if [ $rc = 0 ]; then J[stop_reason]=finished; break; fi
  if [ -f "$WIN/pressure" ]; then J[stop_reason]=memory_pressure; break; fi
  if [ $rc = 124 ]; then J[stop_reason]=time_limit; break; fi
  if [ $rc = 9 ] && [ $restarts -lt 1 ]; then  # lab engine gone: one restart, then resume the relay
    restarts=$((restarts+1)); say "lab engine lost; restarting it once"; kill "$MON" 2>/dev/null
    docker logs -t "$NAME" > "$WIN/engine-crash.log" 2>&1; docker rm -f "$NAME" >/dev/null
    lab_up || { J[stop_reason]=engine_restart_failed; break; }; args=(--resume "$RUN"); continue
  fi
  J[stop_reason]=relay_error; break
done
J[relay_s]=$(el "$t0"); J[engine_restarts]=$restarts
say "relay ended: ${J[stop_reason]} (rc=${J[relay_rc]:-none})"
restore
trap - EXIT
# ---------------------------------------------------------------- CPU only from here: grading and report
if [ -d "$RUN/work" ]; then
  t0=$(t); bash "$HERE/grade.sh" "$RUN" > "$WIN/grade.out" 2>&1; echo "grade rc=$? in $(el "$t0") s"
  python3 -I "$HERE/report.py" "$RUN" "$WIN"
  say "report: $RUN/report.md"
fi
