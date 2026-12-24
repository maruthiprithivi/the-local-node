#!/usr/bin/env bash
# One-command sandboxed smoke of the loom adapter (BL-0129). Local only, no keys, no spend, nothing published.
#   ./tools/repro_loom.sh                # OUT=evidence/loom
# Loom v1.2.0 + bundled ClickHouse OSS 26.10.3.7 + llama.cpp b12405 (Qwen2.5-3B Q4_K_M, CPU) run inside bwrap with no network.
# The only network step is backends/loom/fetch.sh (pinned public downloads, sha256 checked). Pins: backends/loom/pins.env.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="${OUT:-evidence/loom}"; mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
load_pct() { awk -v c="$(nproc)" '{printf "%d", 100*$1/c}' /proc/loadavg > /tmp/.l; free | awk '/Mem:/{printf " %d", 100*($2-$7)/$2}' >> /tmp/.l; set -- $(cat /tmp/.l); echo $(( $1 > $2 ? $1 : $2 )); }
P=$(load_pct); echo "load before start: ${P}%" | tee "$OUT/load.txt"
[ "$P" -ge 85 ] && { echo "load ${P}% >= 85%, not starting"; exit 3; }
backends/loom/fetch.sh | tee "$OUT/fetch.log"
STATE="$(mktemp -d "${LOOM_HOME:-$HOME/loom-bl0211}/state/run-XXXXXX")"
trap 'rm -rf "$STATE"' EXIT
{ echo "date_sgt: $(TZ=Asia/Singapore date '+%F %T')"; echo "harness_git: $(git rev-parse --short HEAD 2>/dev/null || echo none)"; cat backends/loom/pins.env; bwrap --version; } > "$OUT/versions.txt"
LOOM_STATE="$STATE" OUT_DIR="$OUT" backends/loom/sandbox.sh sh /harness/backends/loom/smoke_inner.sh 2>&1 | tee "$OUT/run.log"
P=$(load_pct); echo "load after: ${P}%" | tee -a "$OUT/load.txt"
( cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
echo "evidence in $OUT"
