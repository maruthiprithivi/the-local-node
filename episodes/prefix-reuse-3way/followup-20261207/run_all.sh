#!/bin/bash
# USE AT YOUR OWN RISK. This kit is provided "as is", with no warranty of any kind. Run it only on your own hardware, at your own risk and
# discretion. The results it produced come from one setup (one host, one model, one seed) and may not transfer to yours.
# Whole follow-up on one host, one heavy job at a time: vLLM, SGLang, Ollama, each on its stock settings, each running
# run 1 (stock prefix probe) and run 2 (daily-use workload) against the same server instance.
# Usage: DEADLINE_HHMM=12:45 ./run_all.sh [engine ...]        (nothing starts without a deadline)
# This script is NOT armed by anything. It is started manually, and it refuses to start without a deadline.
set -u
KIT="$(cd "$(dirname "$0")" && pwd)"; export KIT
. "$KIT/launch/common.sh"
set +e
: "${DEADLINE_HHMM:?set DEADLINE_HHMM (hard stop, SGT today), e.g. 12:45}"
DEADLINE_EPOCH=${DEADLINE_EPOCH_OVERRIDE:-$(date -d "today $DEADLINE_HHMM" +%s)}; export DEADLINE_EPOCH   # AMENDMENT 20261211: override allows a deadline past midnight
engines=("$@"); [ ${#engines[@]} -gt 0 ] || engines=(vllm sglang ollama)
mkdir -p "$RES"; cp "$KIT/SHA256SUMS" "$RES/kit-SHA256SUMS" 2>/dev/null
( cd "$KIT" && sha256sum -c SHA256SUMS --quiet ) || { log "kit files do not match SHA256SUMS: refusing"; exit 20; }
[ ! -e "$STOP_MARKER" ] || { log "STOP marker present: refusing"; exit 20; }
quiet_window_refuse || exit 20
verify_weights | tee "$RES/weights-check.txt" || { log "weights check failed"; exit 20; }
render_check | tee "$RES/render-check.txt" || { log "RENDER MISMATCH: refusing before any GPU load"; exit 11; }
declare -A MIN=([vllm]=2400 [sglang]=2400 [ollama]=4200)   # seconds an engine needs at least (start-up + run 1 + run 2 + teardown)
summary="$RES/run_all-summary.txt"; : > "$summary"
for e in "${engines[@]}"; do
  left=$(( DEADLINE_EPOCH - $(date +%s) ))
  if [ "$left" -lt "${MIN[$e]}" ]; then echo "$e SKIPPED_NO_TIME left=${left}s need=${MIN[$e]}s" | tee -a "$summary"; continue; fi
  "$KIT/launch/run_engine.sh" "$e"; rc=$?
  echo "$e stock rc=$rc" | tee -a "$summary"
  [ ! -e "$STOP_MARKER" ] || { echo "STOP marker set: no more engines" | tee -a "$summary"; break; }
  next=$(python3 "$KIT/ladder.py" "$e" "$RES/$e" 2> "$RES/$e/ladder-reason.txt")
  if [ "$next" != none ]; then
    left=$(( DEADLINE_EPOCH - $(date +%s) ))
    if [ "$left" -ge "${MIN[$e]}" ]; then
      echo "$e ladder -> $next ($(cat "$RES/$e/ladder-reason.txt"))" | tee -a "$summary"
      "$KIT/launch/run_engine.sh" "$e" "$next"; echo "$e $next rc=$?" | tee -a "$summary"
    else echo "$e ladder -> $next SKIPPED_NO_TIME" | tee -a "$summary"; fi
  fi
done
"$KIT/summarize.sh" >> "$summary" 2>&1
"$KIT/cleanup.sh" >> "$summary" 2>&1
echo "FINISHED $(date '+%F %T %z')" | tee -a "$summary"
