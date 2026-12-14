#!/bin/bash
# Watchdog for the follow-up run. Read-only on the host: it reads temperatures, the GPU throttle bits and memory,
# and it can only stop OUR OWN containers (label pr-fu=1). Started before any server container.
#   trips (touches STOP_MARKER, removes pr-fu containers) on:
#     - any ACPI thermal zone >= 85 C on a 1 s-class sample (we sample every INTERVAL, default 1 s)
#     - GPU clocks_throttle_reasons.active with any bit outside THROTTLE_BENIGN (default 0x4: only 0x0 and 0x4 count as fine)
#     - host memory used >= 95%
#     - the sampler blind for BLIND_MAX consecutive failed reads (default 45)
# Memory >= 85% is logged; the Python harness itself refuses new requests at 85%.
# Test hooks: THERMAL_GLOB, NVSMI_CMD, MEMINFO, DOCKER_CMD, INTERVAL, MAX_LOOPS.
STOP_MARKER=${STOP_MARKER:?}; GUARD_LOG=${GUARD_LOG:?}
THERMAL_GLOB=${THERMAL_GLOB:-/sys/class/thermal/thermal_zone*/temp}
NVSMI_CMD=${NVSMI_CMD:-nvidia-smi --query-gpu=clocks_throttle_reasons.active --format=csv,noheader}
MEMINFO=${MEMINFO:-/proc/meminfo}; DOCKER_CMD=${DOCKER_CMD:-docker}
INTERVAL=${INTERVAL:-1}; BLIND_MAX=${BLIND_MAX:-45}; THROTTLE_BENIGN=${THROTTLE_BENIGN:-0x4}; MAX_LOOPS=${MAX_LOOPS:-0}
TEMP_LIMIT_C=${TEMP_LIMIT_C:-85}
blind=0; n=0; last_mem_note=-100
say() { echo "$(date '+%F %T %z') $*" >> "$GUARD_LOG"; }
trip() {
  say "TRIP: $1"
  echo "$(date '+%F %T %z') $1" > "$STOP_MARKER"
  ids=$($DOCKER_CMD ps -aq --filter label=pr-fu=1 2>/dev/null)
  [ -z "$ids" ] || $DOCKER_CMD rm -f $ids >> "$GUARD_LOG" 2>&1
  say "containers removed: ${ids:-none}"
  exit 3
}
say "guard started (limit ${TEMP_LIMIT_C} C, benign throttle mask $THROTTLE_BENIGN, interval ${INTERVAL}s)"
while :; do
  n=$((n+1)); [ "$MAX_LOOPS" -eq 0 ] || [ "$n" -le "$MAX_LOOPS" ] || { say "guard loop limit reached"; exit 0; }
  maxc=""; for f in $THERMAL_GLOB; do v=$(cat "$f" 2>/dev/null) && [ -n "$v" ] && { v=$((v/1000)); [ -z "$maxc" ] || [ "$v" -gt "$maxc" ] && maxc=$v; }; done
  thr=$($NVSMI_CMD 2>/dev/null | head -1 | tr -d ' ')
  mem=$(awk '/^MemTotal:/{t=$2} /^MemAvailable:/{a=$2} END{if(t>0) printf "%d", 100*(t-a)/t}' "$MEMINFO" 2>/dev/null)
  if [ -z "$maxc" ] || [ -z "$thr" ] || [ -z "$mem" ]; then
    blind=$((blind+1)); [ "$blind" -lt "$BLIND_MAX" ] || trip "sampler blind for $blind consecutive reads (temp='$maxc' throttle='$thr' mem='$mem')"
  else
    blind=0
    [ "$maxc" -lt "$TEMP_LIMIT_C" ] || trip "ACPI max ${maxc} C >= ${TEMP_LIMIT_C} C"
    bad=$(( thr & ~THROTTLE_BENIGN )) 2>/dev/null || bad=1
    [ "$bad" -eq 0 ] || trip "GPU throttle bits $thr outside benign mask $THROTTLE_BENIGN"
    [ "$mem" -lt 95 ] || trip "host memory ${mem}% >= 95%"
    if [ "$mem" -ge 85 ] && [ $((n - last_mem_note)) -ge 30 ]; then say "note: host memory ${mem}% >= 85% (harness refuses new requests)"; last_mem_note=$n; fi
    [ $((n % 10)) -ne 1 ] || say "sample acpi_max=${maxc}C throttle=$thr mem=${mem}%"
  fi
  sleep "$INTERVAL"
done
