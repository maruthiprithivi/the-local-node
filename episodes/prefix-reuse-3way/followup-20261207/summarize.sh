#!/bin/bash
# Run the analyzers on whatever exists (host python3 is enough; no GPU, no network). Missing arms stay missing.
set -u
KIT="$(cd "$(dirname "$0")" && pwd)"; RES="${RES:-$HOME/bench/results/prefix-reuse-followup-20261207}"
r1=(); r2=()
for d in "$RES"/vllm "$RES"/sglang "$RES"/ollama "$RES"/vllm-* "$RES"/sglang-* "$RES"/ollama-*; do
  [ -d "$d" ] || continue; t=$(basename "$d")
  [ -s "$d/run1.jsonl" ] && r1+=("$t=$d/run1.jsonl"); [ -s "$d/run2.jsonl" ] && r2+=("$t=$d/run2.jsonl")
done
[ ${#r1[@]} -eq 0 ] || python3 "$KIT/analyze_run1.py" "${r1[@]}" --json-out "$RES/run1-summary.json" --md-out "$RES/run1-table.md" > /dev/null
[ ${#r2[@]} -eq 0 ] || python3 "$KIT/analyze_run2.py" "${r2[@]}" --json-out "$RES/run2-summary.json" --md-out "$RES/run2-table.md" > /dev/null
[ ${#r1[@]} -eq 0 ] || python3 "$KIT/compare_bl0031.py" "$RES/run1-summary.json" > "$RES/run1-vs-bl0031.md"
echo "summaries written: run1=${#r1[@]} arms, run2=${#r2[@]} arms"
