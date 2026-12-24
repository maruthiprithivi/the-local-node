#!/usr/bin/env bash
# Start tools/repro_loom_code.sh detached with an on-host watcher that appends one event when it ends (no LLM polling, G30).
#   tools/loom_code_detached.sh   -> $OUT/detached.pid, $OUT/HEARTBEAT (touched every 60 s while the run lives)
set -euo pipefail
cd "$(dirname "$0")/.."
export OUT="${OUT:-evidence/loom-code}"; mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"; export OUT
setsid nohup bash -c '
  tools/repro_loom_code.sh > "$OUT/driver.log" 2>&1 & P=$!
  while kill -0 $P 2>/dev/null; do touch "$OUT/HEARTBEAT"; sleep 60; done
  wait $P; RC=$?
  if [ $RC -eq 0 ] && grep -q "done$" "$OUT/phases.log" 2>/dev/null; then K=job_done; else K=job_failed; fi
' > /dev/null 2>&1 < /dev/null &
echo $! > "$OUT/detached.pid"; echo "detached pid $(cat "$OUT/detached.pid"); evidence dir $OUT"
