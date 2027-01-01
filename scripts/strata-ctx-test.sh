#!/bin/bash
# Usage: sudo systemctl stop strata.service; scripts/strata-ctx-test.sh <context> <parallel> <prompt_tokens_target>
# Starts a temporary Strata container (preset ctxtest), measures VRAM, prefill and decode, then removes it.
# Results go to $OUTDIR (default ~/strata-poc/bench/ctxtest). Afterwards: sudo systemctl start strata.service
set -u
CTX=$1; PAR=$2; TARGET=$3
NAME=strata-ctxtest
D=${OUTDIR:-$HOME/strata-poc/bench/ctxtest}; mkdir -p "$D"; OUT=$D/ctx-$CTX-p$PAR.txt
K=$(grep ^API_KEY= ~/strata-poc/strata.env | cut -d= -f2-)
URL=http://127.0.0.1:8080/v1/chat/completions
exec > >(tee "$OUT") 2>&1

docker rm -f $NAME >/dev/null 2>&1
docker run -d --name $NAME --gpus all -p 127.0.0.1:8080:8080 --ulimit memlock=-1:-1 --shm-size 2g \
  -v ~/strata-poc/data:/data -v ~/strata-poc/models/IQ3_XXS:/models:ro --env-file ~/strata-poc/strata.env \
  -e FAMILY=qwen -e MODEL=IQ3_XXS -e MODEL_PATH=/models -e CONTEXT=$CTX -e PARALLEL=$PAR -e VISION=cpu \
  -e TUNE=skip -e PRESET=ctxtest strata:0.2.48-cuda13 >/dev/null
t0=$(date +%s)
until docker logs $NAME 2>&1 | grep -q "Strata is serving"; do
  sleep 5
  if ! docker ps -q --filter name=$NAME | grep -q .; then echo "CONTAINER EXITED"; docker logs --tail 30 $NAME; exit 1; fi
  [ $(( $(date +%s) - t0 )) -gt 600 ] && { echo "TIMEOUT LOADING"; docker logs --tail 30 $NAME; exit 1; }
done
echo "ctx=$CTX parallel=$PAR load=$(( $(date +%s) - t0 ))s"
docker logs $NAME 2>&1 | grep '\[!\]'
nvidia-smi --query-gpu=memory.used --format=csv,noheader | sed 's/^/VRAM idle: /'
free -g | awk '/Mem/{print "RAM available: "$7" GB"}'

# Long prompt: repo docs repeated, each chunk numbered so it is not trivially repetitive.
python3 -I - "$TARGET" > "$D/ctx_prompt.json" <<'EOF'
import json,sys,glob,os
target=int(sys.argv[1])
src="".join(open(f,errors="replace").read() for f in sorted(glob.glob(os.path.expanduser("~/projects/my-ia-setup/*.md"))))
parts=[];n=0;i=0
while n < target*3.6:   # ~3.6 chars per token
    chunk=f"\n### Section {i}\n"+src; parts.append(chunk); n+=len(chunk); i+=1
text="".join(parts)[:int(target*3.6)]
print(json.dumps({"model":"qwen3.8-flash-next-iq3_xxs","max_tokens":1,"messages":[{"role":"user","content":text+"\n\nReply with OK."}]}))
EOF

req() { curl -sS -m 900 -H "Authorization: Bearer $K" -H "Content-Type: application/json" "$URL" -d @"$1"; }
s=$(date +%s.%N); R=$(req $D/ctx_prompt.json); e=$(date +%s.%N)
echo "$R" | python3 -I -c 'import json,sys; d=json.load(sys.stdin); print("prefill usage:", d.get("usage"), "| error:", d.get("error"))' 2>/dev/null || echo "prefill raw: ${R:0:300}"
echo "prefill wall: $(echo "$e - $s" | bc) s"
nvidia-smi --query-gpu=memory.used --format=csv,noheader | sed 's/^/VRAM after long prompt: /'

echo '{"model":"qwen3.8-flash-next-iq3_xxs","max_tokens":400,"temperature":0,"messages":[{"role":"user","content":"Write a detailed explanation of how a Triton matmul kernel tiles work across program ids. Keep going until you run out of tokens."}]}' > $D/ctx_decode.json
s=$(date +%s.%N); R=$(req $D/ctx_decode.json); e=$(date +%s.%N)
echo "$R" | python3 -I -c 'import json,sys; d=json.load(sys.stdin); u=d.get("usage",{}); print("decode usage:", u, "timings:", d.get("timings"))'
echo "decode wall: $(echo "$e - $s" | bc) s"

docker stop -t 120 $NAME >/dev/null; docker rm $NAME >/dev/null
echo DONE
