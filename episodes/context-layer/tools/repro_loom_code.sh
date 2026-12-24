#!/usr/bin/env bash
# One-command sandboxed run of the Loom v1.3.0 code-index arm + JML rerun (BL-0211). Local only, no keys, no spend, nothing published.
#   ./tools/repro_loom_code.sh                 # LOOM_HOME=$HOME/loom-bl0211  OUT=evidence/loom-code  (code-index arm + synthetic JML, about 2.5-3 h on 8 CPU threads)
#   INNER=daily_inner.sh OUT=evidence/loom-daily ./tools/repro_loom_code.sh   # daily-use arm: HR/IdP + fleet workloads, 5 seeds each, search and ask
# Needs: bwrap, git, curl, python3 >= 3.10 on the host. Everything else is fetched once by backends/loom/fetch.sh (pinned, sha256-checked):
# Loom v1.3.0 image, ClickHouse OSS 26.10.4.207, llama.cpp b12405 + Qwen2.5-3B Q4_K_M, ripgrep 14.1.1, the public the-local-node clone at the pinned commit.
# Inside bwrap there is no network at all. Heavy job: run it detached (tools/loom_code_detached.sh), never on a shared desktop. Load caps 85/95.
set -euo pipefail
cd "$(dirname "$0")/.."
export LOOM_HOME="${LOOM_HOME:-$HOME/loom-bl0211}"
OUT="${OUT:-evidence/loom-code}"; mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
load_pct() { awk -v c="$(nproc)" '{printf "%d", 100*$1/c}' /proc/loadavg > /tmp/.l; free | awk '/Mem:/{printf " %d", 100*($2-$7)/$2}' >> /tmp/.l; set -- $(cat /tmp/.l); echo $(( $1 > $2 ? $1 : $2 )); }
P=$(load_pct); echo "load before start: ${P}%" | tee "$OUT/load.txt"
[ "$P" -ge 85 ] && { echo "load ${P}% >= 85%, not starting"; exit 3; }
backends/loom/fetch.sh | tee "$OUT/fetch.log"
STATE="$(mktemp -d "$LOOM_HOME/state/run-XXXXXX" 2>/dev/null || { mkdir -p "$LOOM_HOME/state"; mktemp -d "$LOOM_HOME/state/run-XXXXXX"; })"
trap 'rm -rf "$STATE"' EXIT
{ echo "date_sgt: $(TZ=Asia/Singapore date '+%F %T')"; echo "harness_git: $(git rev-parse --short HEAD 2>/dev/null || cat .harness_commit 2>/dev/null || echo none)"; echo "cpuset: ${LOOM_CPUSET:-all}"; echo "harness_tree_sha256: $(find ctxlayer backends tools tests -type f ! -name '*.pyc' -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -d" " -f1)"; echo "host: $(uname -srm) cpus=$(nproc) mem_kb=$(awk '/MemTotal/{print $2}' /proc/meminfo)"; cat backends/loom/pins.env; bwrap --version; } > "$OUT/versions.txt"
# watchdog: stop the whole run if load or memory goes past the 95% cap (checked every 30 s).
# Guard (Major ruling 11 Dec 2026 11:52 SGT): samples in the first 60 s (stack boot) never trip; after that the cap
# trips only on 2 consecutive samples >= 95%. The cap stays 95%; the 85% refuse-to-start line above is unchanged.
( WD_START=$(date +%s); OVER=0
  while sleep 30; do P=$(load_pct); NOW=$(date +%s); echo "$(date +%T) $P" >> "$OUT/load-samples.txt"
    if [ $((NOW - WD_START)) -lt 60 ]; then OVER=0; echo "$(date +%T) boot grace (first 60 s): sample ${P}% not counted" >> "$OUT/load-samples.txt"; continue; fi
    if [ "$P" -ge 95 ]; then OVER=$((OVER + 1)); else OVER=0; fi
    if [ "$OVER" -ge 2 ]; then echo "CAP 95% reached on 2 consecutive samples: stopping" >> "$OUT/load.txt"; pkill -f "$STATE" || true; break; fi
  done ) &
WD=$!
LLAMA_THREADS="${LLAMA_THREADS:-8}" LOOM_STATE="$STATE" OUT_DIR="$OUT" backends/loom/sandbox.sh sh "/harness/backends/loom/${INNER:-code_inner.sh}" 2>&1 | tee "$OUT/run.log"
kill $WD 2>/dev/null || true
P=$(load_pct); echo "load after: ${P}%" | tee -a "$OUT/load.txt"
( cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
echo "evidence in $OUT"
