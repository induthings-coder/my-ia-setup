#!/bin/bash
# Manual use ONLY inside an authorised exclusive GPU window.
# Does not stop, start or configure any production service.
set -euo pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$0")"
suite=${2:-classic}
if (( $# > 2 )) || [[ $suite != classic && $suite != --v2-short && $suite != --v3-short ]]; then
  echo 'Opción de laboratorio desconocida.' >&2
  exit 1
fi
if [[ ${1:-} != --exclusive-gpu-window ]] || [[ $(systemctl show -p ActiveState --value mistral.service) != inactive ]] ||
    [[ $(docker inspect -f '{{.State.Running}}' mistral) != false ]]; then
  echo 'Se requiere una ventana autorizada con producción detenida.' >&2
  exit 1
fi
lab=$(mktemp -d /tmp/basalt-coder.XXXXXXXX)
echo "$lab"
exec >>"$lab/window.log" 2>&1
name=basalt-coder-${lab##*.}
name=${name,,}
models="$HOME/strata-poc/models/basalt-mistral5"
stamp(){ date -Is; }
cleanup(){
  if docker container inspect "$name" >/dev/null 2>&1; then
    test -s "$folder/cid" && [[ $(docker inspect -f '{{.Id}}' "$name") == "$(cat "$folder/cid")" ]] || return 1
    docker stop -t 25 "$name"
    docker logs "$name" 2>&1 | grep -E 'done .*tg=|\[server\] (auto|loaded|weights|slots)|warning: VRAM' > "$folder/server.txt" || true
    docker rm "$name"
  fi
}
finish_lab(){
  trap - EXIT INT TERM
  set +e
  cleanup
  if [[ -n ${bus_pid:-} ]]; then kill "$bus_pid" 2>/dev/null || true; fi
  : > "$lab/key"
}
function run_case(){
  local id=$1 spec=$2 mode=$3 image=basalt:0.12.0-coder
  local -a opts=() cfg=()
  folder="$lab/$id"
  if [[ -f "$lab/finish" ]]; then exit 0; fi
  test "$(docker inspect -f '{{.State.Running}}' mistral)" = false
  stamp
  echo "case $id"
  if [[ $suite == --v2-short ]]; then
    test -s "$folder/basalt_config.json"
    if [[ $id == diag* ]]; then
      image+=-v2
      opts=(-e BASALT_CODER_STATS=1)
    fi
  elif [[ $suite == --v3-short ]]; then
    image+=-v3
    if [[ $id == diag17 ]]; then
      image=basalt:0.12.0-coder-v2
      opts=(-e BASALT_CODER_STATS=1)
    elif [[ $id == on* ]]; then
      opts=(-e BASALT_CODER_MTP=1)
    fi
  elif [[ $mode == trace ]]; then
    image+=-trace
    opts=(-e BASALT_CODER_TRACE=1)
  elif [[ $id == stock ]]; then image=basalt:0.12.0
  elif [[ $id == B* ]]; then cfg=(--profile "$lab/result/coder.prof"); fi
  if [[ $suite == classic ]]; then
    python3 config.py "$folder" --spec "$spec" "${cfg[@]}"
  fi
  docker run -d --name "$name" --cidfile "$folder/cid" --gpus all --ulimit memlock=-1:-1 --ulimit core=0 --read-only --tmpfs /tmp \
    --cap-drop ALL --security-opt no-new-privileges --pids-limit 2048 \
    -v "$folder:/data" -v "$models:/models:ro" -v "$lab/key:/run/labkey:ro" \
    -p 127.0.0.1:18080:8080 "${opts[@]}" "$image" --api-key-file /run/labkey
  python3 monitor.py "$folder" &
  local monitor=$!
  python3 wait_ready.py 18080
  kill -0 "$monitor"
  python3 experiment.py "$folder" "$mode"
  cleanup
  wait "$monitor"
  test ! -f "$folder/pressure"
  if [[ $suite == --v2-short ]]; then
    python3 v2/screen.py "$folder" --check
  elif [[ $suite == --v3-short ]]; then
    python3 v3/check.py "$folder"
  fi
  stamp
}
stamp
if docker container inspect "$name" >/dev/null 2>&1; then exit 3; fi
if [[ $suite == --v2-short ]]; then
  docker image inspect -f '{{.Id}}' basalt:0.12.0-coder basalt:0.12.0-coder-v2
  python3 v2/matrix.py "$lab/matrix"
  cases=(diag17 diag26 w17s4 w26s3 w26s4 w17s3)
  for case_id in "${cases[@]}"; do
    mv "$lab/matrix/$case_id" "$lab/"
  done
elif [[ $suite == --v3-short ]]; then
  docker image inspect -f '{{.Id}}' basalt:0.12.0-coder basalt:0.12.0-coder-v2 basalt:0.12.0-coder-v3
  python3 v2/matrix.py "$lab/matrix"
  cases=(diag17 onDiag off1 on1 on2 off2)
  for id in "${cases[@]}"; do
    base=w17s4
    if [[ $id == diag17 || $id == onDiag ]]; then base=diag17; fi
    cp -r "$lab/matrix/$base" "$lab/$id"
  done
else
  docker image inspect -f '{{.Id}}' basalt:0.12.0-coder basalt:0.12.0-coder-trace
fi
test -z "$(ss -Hltn 'sport = :18080')"
test -z "$(ss -Htn state established '( sport = :8080 or dport = :8080 )')"
test -s "$models/Mistral-5-Nano-Preview-MXFP4.basalt"
python3 -c 'import secrets;print(secrets.token_hex(32))' > "$lab/key"
folder="$lab"
trap finish_lab EXIT
trap 'exit 1' INT TERM
test "$(docker inspect -f '{{.State.Running}}' mistral)" = false
nvidia-smi dmon -i 0 -s t -o DT > "$lab/pcie.log" &
bus_pid=$!
if [[ $suite != classic ]]; then
  for id in "${cases[@]}"; do
    run_case "$id" configured short
  done
  if [[ $suite == --v2-short ]]; then python3 v2/screen.py "$lab"; fi
  exit 0
fi
run_case stock 4 long
run_case collect 4 trace
slots=$(python3 -c 'import statistics,sys;data=[list(map(int,l.split())) for l in open(sys.argv[1])];print(",".join(str(int(statistics.median(col))) for col in list(zip(*data))[:28]))' "$lab/collect/slots.txt")
python3 profile_lab.py --train "$lab/collect/train.txt" --holdout "$lab/collect/valid.txt" --slots "$slots" --out "$lab/result"
run_case A1 4 long
run_case B1 4 long
run_case s3 3 short
run_case s2 2 short
run_case s0 0 short
run_case B2 4 pair
run_case A2 4 pair
run_case A3 4 pair
run_case B3 4 pair
python3 report.py "$lab" --csv "$lab/requests.csv"
