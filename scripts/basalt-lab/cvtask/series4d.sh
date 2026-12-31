#!/usr/bin/env bash
# Four user-authorised windows, order control/owners/owners/control, from a frozen harness copy. Sequential, grading between.
set -u -o pipefail
F=$HOME/basalt-cvtask-runs/harness-4d; H=$F/basalt-lab/cvtask; S=$F/series.tsv; RUNS=$HOME/basalt-cvtask-runs
export WINDOW_LIMIT_MIN=45
down=0; i=0
(cd "$F" && sha256sum -c --quiet harness.sha256) || { echo "harness changed"; exit 1; }
for v in control owners owners control; do
  i=$((i+1))
  [ $down -lt 7200 ] || { echo "SERIES STOP: accumulated downtime $down s"; exit 1; }
  for try in $(seq 1 30); do                      # production may be serving someone: wait, never interrupt
    DRY_RUN=1 bash "$H/window_cvtask.sh" --authorised-gpu-window && break
    [ $try = 30 ] && { echo "SERIES STOP: preflight"; exit 1; }; sleep 60
  done
  echo "##### window $i variant $v $(date '+%F %T')"; t0=$(date +%s)
  CVTASK_4D=$v bash "$H/window_cvtask.sh" --authorised-gpu-window; rc=$?
  w=$(ls -dt "$RUNS"/2026*.window "$RUNS"/2027*.window 2>/dev/null | head -1)
  [ -f "$w/window.json" ] && [ "$(stat -c %Y "$w/window.json")" -ge $t0 ] || { echo "SERIES STOP: no window result (rc=$rc)"; exit 1; }
  read -r ok reason d < <(python3 - "$w" "$t0" <<'PY'
import json,os,sys
w,t0=sys.argv[1],int(sys.argv[2]); d=json.load(open(w+"/window.json"))
k=("prod_answers","prod_same_container","prod_same_image","prod_same_config","prod_rejects_no_key","prod_context_262144","lab_removed","lab_port_closed","service_enabled")
print(int(all(d.get(x)==1 for x in k)), d.get("stop_reason","none"), int(os.stat(w+"/window.json").st_mtime)-t0)
PY
)
  down=$((down+d)); printf '%s\t%s\t%s\t%s\t%s\t%s\n' $i $v "$(basename "$w" .window)" "$reason" "$d" "$ok" | tee -a "$S"
  [ "$ok" = 1 ] || { echo "SERIES STOP: production restore check failed"; exit 1; }
  case $reason in finished|time_limit) ;; *) echo "SERIES STOP: $reason"; exit 1;; esac
done
echo "SERIES DONE, downtime $down s"
