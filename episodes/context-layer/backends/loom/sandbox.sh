#!/usr/bin/env bash
# Boot Loom v1.3.0 + bundled ClickHouse OSS + llama.cpp inside bwrap and run "$@" in there (cwd = the harness).
# No host network (loopback only inside), no host home, no env inherited (--clearenv), root filesystem read-only.
# Usage: backends/loom/sandbox.sh python -m ctxlayer run --backend loom --out /out/x
set -euo pipefail
KIT="$(cd "$(dirname "$0")" && pwd)"
B="${LOOM_HOME:-$HOME/loom-bl0211}"
STATE="${LOOM_STATE:-$B/state/run}"; mkdir -p "$STATE/chdata" "$STATE/loomvar"
[ -d "$STATE/loomvar/cron" ] || cp -r "$B/images/loom/app/var/." "$STATE/loomvar/"
H="${HARNESS_DIR:-$(cd "$KIT/../.." && pwd)}"
OUT="${OUT_DIR:-$B/out}"; mkdir -p "$OUT"
# LOOM_CPUSET pins the whole stack (bwrap and everything in it) to named cores, e.g. 0-15 to stay off cores 24-27 (another job runs there)
exec ${LOOM_CPUSET:+taskset -c "$LOOM_CPUSET"} bwrap --unshare-all --die-with-parent --uid 999 --gid 999 --hostname loom-sandbox \
  --ro-bind "$B/images/loom" / --proc /proc --dev /dev --tmpfs /tmp --perms 0700 --tmpfs /run/loom \
  --ro-bind "$KIT/config" /cfg --ro-bind "$KIT/config/hosts" /etc/hosts \
  --ro-bind "$B/images/ch/usr/bin/clickhouse" /opt/clickhouse \
  --ro-bind "$B/llama/llama-${LLAMA_TAG:-b12405}" /llama --ro-bind "$B/models" /models \
  --ro-bind "$B/dl/stack/loom-stack/deploy" /lessdb-src \
  --bind "$STATE" /state --bind "$STATE/chdata" /var/lib/clickhouse --bind "$STATE/loomvar" /app/var \
  --ro-bind "$B/corpus" /corpus --ro-bind-try "$B/rg/rg" /usr/local/bin/rg --ro-bind "$H" /harness --bind "$OUT" /out \
  --ro-bind "$KIT/inner.sh" /inner.sh --ro-bind "$KIT/devrunner.sh" /devrunner.sh \
  --clearenv --setenv HOME /state --setenv PATH /opt/venv/bin:/usr/local/bin:/usr/bin:/bin --setenv LANG C.UTF-8 \
  --setenv PYTHONPATH /app:/harness --setenv PYTHONUNBUFFERED 1 --setenv PYTHONDONTWRITEBYTECODE 1 \
  --setenv CTXLAYER_LOOM_ISOLATION "${CTXLAYER_LOOM_ISOLATION:-namespace}" \
  -- /bin/sh /inner.sh "$@"
