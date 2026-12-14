#!/bin/bash
# One engine, start to finish: preflight -> guard -> stock server -> readiness -> run 1 -> run 2 -> logs -> teardown.
# Usage: run_engine.sh ENGINE [NAMED_CONFIG ...]     ENGINE = vllm | sglang | ollama
# NAMED_CONFIG (one each, only after the stock attempt's own log proved the cause; see PREREG.md):
#   vllm-maxlen (--max-model-len 32768) | vllm-enable-prefix-caching | sglang-mamba (--max-mamba-cache-size 64) | ollama-ctx (OLLAMA_CONTEXT_LENGTH=32768)
# Exit: 0 ok | 10 server did not start | 11 render mismatch | 12 run1 failed | 13 run2 failed | 20 refused by preflight | 21 guard tripped
. "$(dirname "$0")/common.sh"
engine=${1:?engine}; shift || true
named="$*"
tag=$engine; if [ -n "$named" ]; then tag="$engine-$(echo "$named" | tr ' ' '+')"; fi
OUT="$RES/$tag"; mkdir -p "$OUT"
srv="pr-fu-$engine"
status() { echo "$(date '+%F %T %z') $*" | tee -a "$OUT/status.txt"; }
has() { case " $named " in *" $1 "*) return 0;; esac; return 1; }
cleanup() {
  docker logs "$srv" > "$OUT/server.log" 2>&1 || true
  docker stop -t 30 "$srv" > /dev/null 2>&1 || true; docker rm -f "$srv" pr-fu-driver > /dev/null 2>&1 || true
  guard_stop
  docker ps -a --filter label=pr-fu=1 --format '{{.Names}}' > "$OUT/containers-after.txt"
  { date; for z in /sys/class/thermal/thermal_zone*; do echo "$z $(cat "$z/temp")"; done; nvidia-smi --query-gpu=temperature.gpu,clocks_throttle_reasons.active,utilization.gpu --format=csv; free -m; } > "$OUT/host-after.txt" 2>&1
}
trap cleanup EXIT

OUTDIR="$OUT"; preflight "$engine" || { status "PREFLIGHT_REFUSED"; exit 20; }
guard_start || exit 20
status "START engine=$engine named='${named}' kit_sha=$(sha256sum "$KIT/SHA256SUMS" | cut -c1-16)"

# ---- build the exact docker command (kept verbatim in launch-cmd.txt) ----
case $engine in
vllm)
  inner="mkdir -p /cache/tmp /cache/home; exec python3 -m vllm.entrypoints.openai.api_server --model /models --served-model-name prefix-local --host 127.0.0.1 --port $PORT --gpu-memory-utilization 0.25"
  if has vllm-maxlen; then inner="$inner --max-model-len 32768"; fi
  if has vllm-enable-prefix-caching; then inner="$inner --enable-prefix-caching"; fi
  args=(docker run -d --name "$srv" $ISOLATION --network none --memory 36g --memory-swap 36g --cpus 8 --gpus all --shm-size 2g --tmpfs /tmp:rw,size=16g
    -v pr-fu-vllm-jit:/cache -e TMPDIR=/cache/tmp -e HOME=/cache/home -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 -e HF_HOME=/cache/hf
    -e XDG_CACHE_HOME=/cache/xdg -e TRITON_CACHE_DIR=/cache/triton -e VLLM_SERVER_DEV_MODE=1 -e VLLM_NO_USAGE_STATS=1
    -v "$MODEL_DIR:/models:ro" -v "$RES:/out" --entrypoint /bin/bash "$IMG_VLLM" -c "$inner") ;;
sglang)
  inner="mkdir -p /cache/tmp /cache/home; exec python3 -m sglang.launch_server --model-path /models --served-model-name prefix-local --host 127.0.0.1 --port $PORT --mem-fraction-static 0.25"
  if has sglang-mamba; then inner="$inner --max-mamba-cache-size 64"; fi
  args=(docker run -d --name "$srv" $ISOLATION --network none --memory 36g --memory-swap 36g --cpus 8 --gpus all --shm-size 2g --tmpfs /tmp:rw,size=16g
    -v pr-fu-sglang-jit:/cache -e TMPDIR=/cache/tmp -e HOME=/cache/home -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 -e HF_HOME=/cache/hf
    -e XDG_CACHE_HOME=/cache/xdg -e TRITON_CACHE_DIR=/cache/triton
    -v "$MODEL_DIR:/models:ro" -v "$RES:/out" --entrypoint /bin/bash "$IMG_SGLANG" -c "$inner") ;;
ollama)
  mkdir -p "$RES/ollama-stock"; cp "$KIT/launch/Modelfile.stock" "$RES/ollama-stock/Modelfile"
  ctx=(); if has ollama-ctx; then ctx=(-e OLLAMA_CONTEXT_LENGTH=32768); fi
  args=(docker run -d --name "$srv" $ISOLATION --network none --memory 28g --memory-swap 28g --cpus 8 --gpus all --tmpfs /tmp:rw,size=4g
    -v pr-fu-ollama-store:/root/.ollama -v "$GGUF_PATH:/gguf/qwen3.5-4b-bf16.gguf:ro" -v "$RES:/out"
    -e OLLAMA_HOST=127.0.0.1:$PORT "${ctx[@]}" "$IMG_OLLAMA") ;;
*) echo "unknown engine"; exit 2 ;;
esac
printf '%q ' "${args[@]}" > "$OUT/launch-cmd.txt"; echo >> "$OUT/launch-cmd.txt"
date +%s > "$OUT/server-start-epoch.txt"
"${args[@]}" > "$OUT/container-id.txt" || { status "SERVER_START_FAILED docker run rc=$?"; exit 10; }
docker inspect --format '{{json .Config.Env}}' "$srv" > "$OUT/docker-env.json"

# ---- readiness (start-up time is recorded as data) ----
timeout_s=1500; if [ "$engine" = ollama ]; then timeout_s=300; fi
so=(); if [ "$engine" = ollama ]; then so=(--server-only); fi
rc=0; driver_run "$srv" /kit/wait_ready.py --engine "$engine" --port "$PORT" --timeout "$timeout_s" "${so[@]}" --out "/out/$tag/ready.json" > "$OUT/wait-ready.txt" 2>&1 || rc=$?
[ $rc -eq 0 ] || { status "SERVER_NOT_READY rc=$rc (root cause is read from server.log, not guessed)"; exit 10; }
if [ "$engine" = ollama ]; then
  docker exec -e OLLAMA_HOST=127.0.0.1:$PORT "$srv" ollama create prefix-local -f /out/ollama-stock/Modelfile > "$OUT/ollama-import.txt" 2>&1 || { status "OLLAMA_IMPORT_FAILED"; exit 10; }
  docker exec -e OLLAMA_HOST=127.0.0.1:$PORT "$srv" ollama show prefix-local > "$OUT/ollama-show.txt" 2>&1 || true
  rc=0; driver_run "$srv" /kit/wait_ready.py --engine ollama --port "$PORT" --timeout 120 --out "/out/$tag/ready.json" > "$OUT/wait-ready2.txt" 2>&1 || rc=$?
  [ $rc -eq 0 ] || { status "OLLAMA_MODEL_NOT_LISTED"; exit 10; }
fi
status "READY $(cat "$OUT/ready.json")"

# ---- run 1 then run 2 (one driver container each; same server instance) ----
rc=0; driver_run "$srv" /kit/render.py --tokenizer /models --passes "$PASSES" --expect-hash "$(cat "$KIT/RENDER_HASH")" --index-out "/out/$tag/rendered-index.json" > "$OUT/render.txt" 2>&1 || rc=$?
[ $rc -eq 0 ] || { status "RENDER_MISMATCH_OR_FAILURE rc=$rc"; exit 11; }
rc1=0; driver_run "$srv" /kit/run1_stock_prefix.py --engine "$engine" --port "$PORT" --tokenizer /models --repeats "$REPEATS" --out "/out/$tag/run1.jsonl" --stop-marker /out/STOP > "$OUT/run1.stdout" 2>&1 || rc1=$?
status "RUN1_DONE rc=$rc1"
dl=(); if [ "$DEADLINE_EPOCH" -gt 0 ]; then dl=(--deadline-epoch "$DEADLINE_EPOCH"); fi
rc2=0; driver_run "$srv" /kit/run2_daily_use.py --engine "$engine" --port "$PORT" --tokenizer /models --passes "$PASSES" --out "/out/$tag/run2.jsonl" --stop-marker /out/STOP "${dl[@]}" > "$OUT/run2.stdout" 2>&1 || rc2=$?
status "RUN2_DONE rc=$rc2"
[ ! -e "$STOP_MARKER" ] || { status "GUARD_TRIPPED: $(cat "$STOP_MARKER")"; exit 21; }
# stock evidence, from the engine's own log
docker logs "$srv" > "$OUT/server.log" 2>&1
python3 "$KIT/stockcheck.py" "$engine" --cmd-file "$OUT/launch-cmd.txt" --env-file "$OUT/docker-env.json" --log "$OUT/server.log" \
  $(for n in $named; do echo --named-config "$n"; done) --json-out "$OUT/stockcheck.json" > /dev/null 2>&1 && sc=0 || sc=$?
status "STOCKCHECK rc=$sc (0 = stock, 1 = see reasons in stockcheck.json)"
[ $rc1 -eq 0 ] || exit 12
[ $rc2 -eq 0 ] || exit 13
status "OK"
