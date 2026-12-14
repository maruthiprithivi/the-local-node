#!/bin/bash
# Shared settings and checks for the follow-up run. Source it; do not execute it.
# Everything here only touches containers, volumes and files whose names start with pr-fu- / prefix-reuse-followup-20261207.
set -eu
: "${KIT:=$HOME/bench/prefix-reuse-followup-20261207/kit}"
: "${RES:=$HOME/bench/results/prefix-reuse-followup-20261207}"
: "${MODEL_DIR:=$HOME/bench/models/Qwen3.5-4B-BF16}"
: "${GGUF_PATH:=$HOME/bench/results/prefix-reuse-3way-20261114/gguf/qwen3.5-4b-bf16.gguf}"
: "${STOP_MARKER:=$RES/STOP}"
: "${DEADLINE_EPOCH:=0}"          # 0 = none; run_all.sh sets it from DEADLINE_HHMM
: "${PORT:=8100}"                  # inside the container's own network namespace; nothing is published on the host
: "${REPEATS:=10}"
: "${PASSES:=3}"
# Images are the ones BL-0031 used (same digests), so the engines are the same builds.
IMG_VLLM="eugr/spark-vllm-b12x@sha256:03a956544e9f9b4b7ba91690469fbe7848bdbef29a7d2e0f5788368467bb3595"
IMG_SGLANG="sha256:67510d42555ae5e2d6b070e39ce932cd6c616924c10017a21fc0224a71439e18"   # image Id after docker load
IMG_OLLAMA="ollama/ollama@sha256:b2f0122c476bc9fe7ce679d8bb4bd555351e25e2554eefb156f61cb0a89cf429"
# Memory envelope (GiB) the host cap forces on each engine, plus the driver container. Used for the 85% projection.
ENVELOPE_GIB_vllm=31; ENVELOPE_GIB_sglang=31; ENVELOPE_GIB_ollama=24; DRIVER_GIB=2
CONTAINER_LIMIT_vllm=36g; CONTAINER_LIMIT_sglang=36g; CONTAINER_LIMIT_ollama=28g
ISOLATION="--read-only --cap-drop ALL --security-opt no-new-privileges --cgroup-parent bench.slice --oom-score-adj 900 --restart=no --label pr-fu=1"

log() { echo "$(date '+%F %T %z') $*"; }

quiet_window_refuse() {
  # never start or continue inside 01:45-03:00 (SGT, host clock)
  local hm; hm=${QUIET_TEST_HM:-$(date +%H%M)}
  if [ "$hm" -ge 0145 ] && [ "$hm" -lt 0300 ]; then log "REFUSE: inside the 01:45-03:00 no-run window"; return 1; fi
}

mem_projection_ok() {   # $1 = envelope GiB for this engine; exits non-zero if used+envelope+driver > 85% of total
  python3 - "$1" "$DRIVER_GIB" <<'PY'
import sys
env, drv = float(sys.argv[1]), float(sys.argv[2])
d = {}
import os
for line in open(os.environ.get("MEMINFO", "/proc/meminfo")):
    k, v = line.split(":", 1); d[k] = int(v.split()[0])
tot = d["MemTotal"] / 1048576; used = (d["MemTotal"] - d["MemAvailable"]) / 1048576
proj = used + env + drv
print("used_gib=%.1f envelope_gib=%.1f driver_gib=%.1f projected_gib=%.1f (%.1f%%) limit85_gib=%.1f" % (used, env, drv, proj, 100 * proj / tot, 0.85 * tot))
cap = float(os.environ.get("MEM_CAP", "0.85"))  # AMENDMENT 20261211: default unchanged; run sets MEM_CAP=0.95
sys.exit(0 if proj <= cap * tot and used / tot < cap else 2)
PY
}

preflight() {  # $1 = engine
  local e=$1 envvar="ENVELOPE_GIB_$1"
  local d=${OUTDIR:-$RES/$e}
  mkdir -p "$d"
  quiet_window_refuse || return 1
  [ ! -e "$STOP_MARKER" ] || { log "REFUSE: STOP marker present"; return 1; }
  if [ "$DEADLINE_EPOCH" -gt 0 ] && [ "$(date +%s)" -ge "$DEADLINE_EPOCH" ]; then log "REFUSE: past deadline"; return 1; fi
  systemctl is-active --quiet bench.slice bench-memguard earlyoom || { log "REFUSE: bench.slice / bench-memguard / earlyoom not all active"; return 1; }
  mem_projection_ok "${!envvar}" > "$d/mem-projection.txt" || { cat "$d/mem-projection.txt"; log "REFUSE: projected memory over 85%"; return 1; }
  cat "$d/mem-projection.txt"
  local imgvar; case $e in vllm) imgvar=IMG_VLLM;; sglang) imgvar=IMG_SGLANG;; ollama) imgvar=IMG_OLLAMA;; esac
  docker image inspect "${!imgvar}" > /dev/null 2>&1 || { log "REFUSE: image for $e is not on this host (${!imgvar})"; return 1; }
  [ -z "$(docker ps -aq --filter label=pr-fu=1)" ] || { log "REFUSE: a pr-fu container already exists (one heavy job at a time)"; return 1; }
  local g; g=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | head -1 | tr -d ' ')
  [ "${g:-0}" -lt 10 ] || { log "REFUSE: GPU already busy (${g}%)"; return 1; }
  # resident-vllm must be idle too (read-only look at its metrics; we never call it)
  if curl -s -m 5 http://127.0.0.1:8000/metrics > "$d/resident-vllm-metrics-before.txt" 2>/dev/null; then
    local busy; busy=$(awk '/^vllm:num_requests_(running|waiting)\{/ {s+=$NF} END{print s+0}' "$d/resident-vllm-metrics-before.txt")
    [ "${busy%.*}" -eq 0 ] || { log "REFUSE: resident-vllm has requests in flight"; return 1; }
  else log "note: resident-vllm :8000 metrics not readable; recorded as unknown"; fi
  [ "$(df --output=avail -BG "$HOME" | tail -1 | tr -dc 0-9)" -ge 100 ] || { log "REFUSE: under 100 GiB free disk"; return 1; }
  { date; uptime; for z in /sys/class/thermal/thermal_zone*; do echo "$z $(cat "$z/temp")"; done; nvidia-smi --query-gpu=temperature.gpu,clocks_throttle_reasons.active,utilization.gpu,power.draw --format=csv; free -m; docker ps --format '{{.Names}}'; } > "$d/host-before.txt" 2>&1
}

guard_start() {
  nohup env STOP_MARKER="$STOP_MARKER" GUARD_LOG="$RES/guard.log" bash "$KIT/guard.sh" > /dev/null 2>&1 &
  echo $! > "$RES/guard.pid"; sleep 3; kill -0 "$(cat "$RES/guard.pid")" || { log "guard failed to start"; return 1; }
}
guard_stop() { [ -f "$RES/guard.pid" ] && kill "$(cat "$RES/guard.pid")" 2>/dev/null || true; rm -f "$RES/guard.pid"; }

driver_run() {  # $1 = server container to share a network namespace with, rest = command inside the driver
  local srv=$1; shift
  local MEMCAP_ENV=(); [ -n "${MEM_CAP:-}" ] && MEMCAP_ENV=(-e "MEM_CAP=$MEM_CAP")   # DEVIATION 20261211: forward MEM_CAP only when set
  docker run --rm --name "pr-fu-driver" $ISOLATION --network "container:$srv" --memory 2g --memory-swap 2g --cpus 2 \
    --tmpfs /tmp:rw,size=1g -e PYTHONDONTWRITEBYTECODE=1 -e HOME=/tmp -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 \
    "${MEMCAP_ENV[@]}" \
    -v "$MODEL_DIR:/models:ro" -v "$KIT:/kit:ro" -v "$RES:/out" -w /kit --entrypoint python3 "$IMG_VLLM" "$@"
}
# DEVIATION 20261211 08:3x : driver_run forwards MEM_CAP into the driver container when it is set on the host,
# so fu_common.gate uses the run's cap (95% on the benchmark host, set 11 Dec). Unset -> nothing forwarded -> default 0.85 unchanged.

render_check() {  # tokenizer-only container, no server, no GPU: the rendered prompts must hash to the pre-registered value
  docker run --rm --name pr-fu-render $ISOLATION --network none --memory 2g --memory-swap 2g --cpus 2 --tmpfs /tmp:rw,size=1g \
    -e PYTHONDONTWRITEBYTECODE=1 -e HOME=/tmp -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 \
    -v "$MODEL_DIR:/models:ro" -v "$KIT:/kit:ro" -w /kit --entrypoint python3 "$IMG_VLLM" \
    /kit/render.py --tokenizer /models --passes "$PASSES" --expect-hash "$(cat "$KIT/RENDER_HASH")"
}

verify_weights() {  # same bytes as BL-0031 (hash files), and the GGUF
  (cd "$MODEL_DIR" && sha256sum -c MANIFEST.sha256 --quiet) && echo "weights: MANIFEST ok"
  echo "${GGUF_SHA:-4ba990ad6736f2b07691fa5cf9836c4b0eb26498ecdd646c1e76ba597c99ec9f}  $GGUF_PATH" | sha256sum -c --quiet && echo "gguf: sha ok"
}
