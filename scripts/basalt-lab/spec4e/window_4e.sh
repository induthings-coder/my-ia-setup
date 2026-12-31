#!/usr/bin/env bash
# ONE authorised exclusive GPU window for phase 4E: 8 starts of stock Basalt 0.12.0 on 127.0.0.1:18080, alternating the
# production settings (auto) and 17 workers with spec 3 (s3) in balanced order. Production is always restored and checked.
# usage: window_4e.sh --authorised-gpu-window     env: RUNS=~/basalt-spec4e-runs  WINDOW_LIMIT_MIN=45  DRY_RUN=1
set -u -o pipefail
umask 077
HERE=$(cd "$(dirname "$0")" && pwd); LAB=$(dirname "$HERE")
[ "${1:-}" = --authorised-gpu-window ] || { echo "Needs an explicit, current authorisation: --authorised-gpu-window" >&2; exit 2; }
RUNS=${RUNS:-$HOME/basalt-spec4e-runs}; LIMIT=$(( ${WINDOW_LIMIT_MIN:-45} * 60 ))
source "$LAB/cvtask/window_lib.sh" || exit 4
deadline=$(( $(date +%s) + LIMIT ))
stop_production
J[stop_reason]=finished; i=0
for arm in auto s3 s3 auto s3 auto auto s3; do
  i=$((i+1)); d=$WIN/$i-$arm; left=$(( deadline - $(date +%s) ))
  # A start needs about 4.5 min; do not begin one that cannot finish.
  [ $left -gt 300 ] || { J[stop_reason]=time_limit; break; }
  mkdir -p "$d/data"
  python3 -I - "$PROD_CFG" "$d/data/basalt_config.json" "$arm" <<'PY' || { J[stop_reason]=config; break; }
import json, sys
cfg = json.load(open(sys.argv[1]))
if sys.argv[3] == "s3":
    cfg["models"][0].update({"pool-workers": 17, "spec": 3})
json.dump(cfg, open(sys.argv[2], "w"), indent=2)
PY
  say "start $i: $arm"
  lab_up "$d" || { J[stop_reason]=engine_start; break; }
  LAB_PORT=$PORT timeout --signal=TERM "$left" python3 -B "$HERE/bench4e.py" "$d" "$WIN/key"; rc=$?
  lab_down "$d/server.log"
  [ -f "$d/pressure" ] && { J[stop_reason]=memory_pressure; break; }
  [ $rc = 0 ] || { J[stop_reason]=bench_error; break; }
done
J[starts]=$i
say "bench ended: ${J[stop_reason]}"
restore
trap - EXIT
[ "${J[stop_reason]}" = finished ] && python3 -B "$HERE/summary4e.py" "$WIN"
