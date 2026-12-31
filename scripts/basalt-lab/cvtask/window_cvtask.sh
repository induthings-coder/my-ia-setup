#!/usr/bin/env bash
# ONE authorised exclusive GPU window: cvtask reference run of stock Basalt 0.12.0 (production settings) on a lab port.
# Stops production, runs a lab copy of the engine on 127.0.0.1:18080 with an ephemeral key, runs run_cvtask.sh, and
# ALWAYS restores production (trap on exit, error or signal) and checks it. Grading runs on CPU after the restore.
#
# usage: window_cvtask.sh --authorised-gpu-window      env: RUNS=~/basalt-cvtask-runs  WINDOW_LIMIT_MIN=120
#        DRY_RUN=1: preflight checks only, against live production, read-only; nothing is stopped.
# Stop criteria: WINDOW_LIMIT_MIN for the whole relay; memory pressure (monitor.py stops the lab engine: GPU free < 700 MiB
# or host RAM available < 1200 MiB for 5 s); a lab engine that dies twice; the operator's Ctrl-C. Each one ends in restore.
set -u -o pipefail
umask 077
HERE=$(cd "$(dirname "$0")" && pwd); LAB=$(dirname "$HERE")
[ "${1:-}" = --authorised-gpu-window ] || { echo "Needs an explicit, current authorisation: --authorised-gpu-window" >&2; exit 2; }
source "$HERE/validation.sh" || exit 4
check_datasets || exit 4
RUNS=${RUNS:-$HOME/basalt-cvtask-runs}; LIMIT=$(( ${WINDOW_LIMIT_MIN:-120} * 60 ))
PROD_CFG=$HOME/strata-poc/basalt/data-prod/basalt_config.json; PROD_KEY=$HOME/strata-poc/basalt/secrets/api_key
MODELS=$HOME/strata-poc/models/basalt-mistral5; IMAGE=basalt:0.12.0; NAME=basalt-cvtask-lab; PORT=18080
stamp=$(date +%Y%m%d-%H%M%S); mkdir -p -m 700 "$RUNS"; RUN=$RUNS/$stamp; WIN=$RUNS/$stamp.window
mkdir -m 700 "$WIN" || exit 3
exec > >(tee -a "$WIN/window.log") 2>&1
t() { date +%s.%N; }; el() { python3 -c "import time;print(round(time.time()-$1,1))"; }
say() { echo "### $* $(date '+%F %T')"; }
declare -A J; J[run]=$stamp

# ---------------------------------------------------------------- preflight, production untouched so far
fail() { say "PREFLIGHT FAILED: $*"; rm -rf -- "$WIN"; exit 4; }
[ "$(systemctl is-active mistral.service)" = active ] || fail "mistral.service is not active"
PROD_ID=$(docker inspect -f '{{.Id}}' mistral) || fail "no mistral container"
[ "$(docker inspect -f '{{.Config.Image}}' mistral)" = "$IMAGE" ] || fail "production does not run $IMAGE"
PROD_IMG=$(docker inspect -f '{{.Image}}' mistral); CFG_SHA=$(sha256sum < "$PROD_CFG")
[ -z "$(ss -Htn state established '( sport = :8080 or dport = :8080 )')" ] || fail "production is busy (connections on 8080)"
[ -z "$(ss -Hltn "sport = :$PORT")" ] || fail "port $PORT is in use"
docker container inspect "$NAME" >/dev/null 2>&1 && fail "a container $NAME already exists"
[ -s "$MODELS/Mistral-5-Nano-Preview-MXFP4.basalt" ] || fail "model file missing"
sudo -n true 2>/dev/null || fail "sudo -n is needed to stop and start mistral.service"
mkdir -m 700 "$WIN/data"; cp "$PROD_CFG" "$WIN/data/basalt_config.json"
python3 -c 'import secrets;print(secrets.token_hex(32))' > "$WIN/key"
if [ "${DRY_RUN:-0}" = 1 ]; then
  say "DRY RUN: preflight passed (production ${PROD_ID:0:12}, $IMAGE, config sha ${CFG_SHA:0:12}); nothing stopped"
  rm -rf -- "$WIN"; exit 0
fi

# ---------------------------------------------------------------- restore, always
RESTORED=; MON=
restore() {
  trap '' INT TERM; [ -n "$RESTORED" ] && return; RESTORED=1; set +e; local t0; t0=$(t)
  say "restore start"
  [ -n "$MON" ] && kill "$MON" 2>/dev/null
  if docker container inspect "$NAME" >/dev/null 2>&1; then
    docker logs -t "$NAME" 2>&1 | grep -E '\bdone\s+pp=|\[server\] (auto|loaded|weights|slots|mistral5)|warning: VRAM|error' > "$WIN/server.log"
    docker stop -t 30 "$NAME" >/dev/null; docker rm "$NAME" >/dev/null
  fi
  : > "$WIN/key"
  sudo -n systemctl start mistral.service
  local ok=0 i r
  for i in $(seq 1 60); do
    r=$(curl -s -m 30 --noproxy '*' -H "Authorization: Bearer $(cat "$PROD_KEY")" -H 'Content-Type: application/json' http://127.0.0.1:8080/v1/chat/completions \
        -d '{"model":"mistral5-nano","max_tokens":300,"messages":[{"role":"user","content":"What is 17*23? Answer with the number only."}]}' |
        python3 -c 'import sys,json;print(json.load(sys.stdin)["choices"][0]["message"]["content"].strip())' 2>/dev/null)
    [ "$r" = 391 ] && { ok=1; break; }; sleep 3
  done
  J[restore_s]=$(el "$t0"); J[prod_answers]=$ok
  J[prod_same_container]=$([ "$(docker inspect -f '{{.Id}}' mistral 2>/dev/null)" = "$PROD_ID" ] && echo 1 || echo 0)
  J[prod_same_image]=$([ "$(docker inspect -f '{{.Image}}' mistral 2>/dev/null)" = "$PROD_IMG" ] && echo 1 || echo 0)
  J[prod_same_config]=$([ "$(sha256sum < "$PROD_CFG")" = "$CFG_SHA" ] && echo 1 || echo 0)
  J[prod_rejects_no_key]=$([ "$(curl -s -o /dev/null -w '%{http_code}' -m 10 --noproxy '*' http://127.0.0.1:8080/v1/models)" = 401 ] && echo 1 || echo 0)
  J[prod_context_262144]=$(curl -s -m 10 --noproxy '*' http://127.0.0.1:8080/health | python3 -c 'import sys,json;d=json.load(sys.stdin);print(int(d.get("max_context")==262144 and d.get("api_key") is True))' 2>/dev/null || echo 0)
  J[lab_removed]=$(docker container inspect "$NAME" >/dev/null 2>&1 && echo 0 || echo 1)
  J[lab_port_closed]=$([ -z "$(ss -Hltn "sport = :$PORT")" ] && echo 1 || echo 0)
  J[service_enabled]=$([ "$(systemctl is-enabled mistral.service)" = enabled ] && echo 1 || echo 0)
  for k in "${!J[@]}"; do printf '%s\t%s\n' "$k" "${J[$k]}"; done | python3 -c '
import json, sys
d = {k: (float(v) if v.replace(".", "", 1).isdigit() and "." in v else int(v) if v.isdigit() else v)
     for k, _, v in (l.rstrip("\n").partition("\t") for l in sys.stdin)}
json.dump(d, open(sys.argv[1], "w"), indent=1, sort_keys=True)' "$WIN/window.json"
  local bad; bad=$(python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));print(" ".join(k for k in ("prod_answers","prod_same_container","prod_same_image","prod_same_config","prod_rejects_no_key","prod_context_262144","lab_removed","lab_port_closed","service_enabled") if d.get(k)!=1))' "$WIN/window.json")
  if [ -z "$bad" ]; then say "PRODUCTION RESTORED AND VERIFIED in ${J[restore_s]} s"; else say "RESTORE CHECK FAILED: $bad"; fi
}
trap 'restore' EXIT
trap 'say "signal received"; exit 130' INT TERM

# ---------------------------------------------------------------- window
lab_up() {  # start the lab engine and wait until it is ready; the stop/start of production is outside
  local t0; t0=$(t); rm -f "$WIN/cid" "$WIN/pressure"
  docker run -d --name "$NAME" --cidfile "$WIN/cid" --gpus all --ulimit memlock=-1:-1 --ulimit core=0 --read-only --tmpfs /tmp \
    --cap-drop ALL --security-opt no-new-privileges --pids-limit 2048 \
    -v "$WIN/data:/data" -v "$MODELS:/models:ro" -v "$WIN/key:/run/labkey:ro" -p 127.0.0.1:$PORT:8080 \
    "$IMAGE" --api-key-file /run/labkey >/dev/null || return 1
  ( cd "$LAB" && python3 monitor.py "$WIN" ) & MON=$!
  ( cd "$LAB" && python3 wait_ready.py $PORT ) || return 1
  J[lab_load_s]=$(el "$t0")
}
say "stop production"; t0=$(t); sudo -n systemctl stop mistral.service; J[prod_stop_s]=$(el "$t0")
# The engine keeps ~49 GB of experts in host RAM; production frees the same amount when it stops.
avail=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo); J[ram_available_after_stop_mib]=$avail
[ "$avail" -gt 50000 ] || { say "only $avail MiB RAM available with production stopped; aborting"; J[stop_reason]=low_ram; exit 5; }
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
