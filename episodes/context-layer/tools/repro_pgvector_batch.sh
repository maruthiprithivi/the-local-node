#!/usr/bin/env bash
# Rerun the 29 Nov pgvector batch (pgvector-20261129T030041Z) on your own machine: synthetic Nov 14 workload x5, HR feed + IdP log x5 seeds,
# fleet registry x5 seeds, storage at 1,000 / 5,000 / 15,000 people, in the three labelled configs (stock, topk20, hnsw). No GPU, no paid API.
#
#   MODE=docker (default)  a throwaway pgvector/pgvector:0.8.0-pg17 container per config on this machine's Docker, loopback only, torn down at the end.
#   MODE=dsn               you supply a Postgres with the pgvector extension and a role that may create tables:
#                          CTXLAYER_PG_DSN=postgresql://user:pass@127.0.0.1:5432/dbname MODE=dsn ./tools/repro_pgvector_batch.sh
#                          The driver drops and recreates the memory table in that database, so point it at a scratch database.
#                          The cgroup counters (cpu, memory, io) are then read from whatever cgroup the server runs in (often the whole host), so they are not database-only figures.
#                          Postgres version, host and caps then differ from the published batch: correctness must match, storage and timings may not.
# Options (env): OUT=<folder> (default evidence/pgvector-rerun), BATCH=<id>, SEEDS=7,11,13,17,19, SYN_RUNS=5, SCALE=1000,5000,15000, CONFIGS="stock topk20 hnsw",
#                PYTHON=<python with psycopg 3 and PyYAML> (dsn mode; docker mode installs them inside the client container).
# Output: $OUT/$BATCH/<config>/part1/... then results.md, extra.md and CSVs from tools/report_daily.py and tools/report_daily_extra.py.
set -euo pipefail
cd "$(dirname "$0")/.."
MODE="${MODE:-docker}"; OUT="${OUT:-evidence/pgvector-rerun}"; BATCH="${BATCH:-pgvector-$(date -u +%Y%m%dT%H%M%SZ)}"
SEEDS="${SEEDS:-7,11,13,17,19}"; SYN_RUNS="${SYN_RUNS:-5}"; SCALE="${SCALE:-1000,5000,15000}"; CONFIGS="${CONFIGS:-stock topk20 hnsw}"
PYTHON="${PYTHON:-python3}"
DRV=(--batch "$BATCH" --seeds "$SEEDS" --syn-runs "$SYN_RUNS" --scale "$SCALE")
mkdir -p "$OUT/$BATCH"
case "$MODE" in
dsn)
  : "${CTXLAYER_PG_DSN:?set CTXLAYER_PG_DSN to a scratch Postgres with the pgvector extension}"
  "$PYTHON" -c 'import psycopg, yaml' 2>/dev/null || { echo "need psycopg 3 and PyYAML for $PYTHON (pip install 'psycopg[binary]' PyYAML)"; exit 2; }
  export CTXLAYER_PG_DSN
  for cfg in $CONFIGS; do
    D="$OUT/$BATCH/$cfg"; mkdir -p "$D"
    { echo "config: $cfg"; echo "mode: dsn (your own Postgres; not the pinned container)"; echo "postgres: $("$PYTHON" -c 'import os,psycopg;print(psycopg.connect(os.environ["CTXLAYER_PG_DSN"]).execute("show server_version").fetchone()[0])')"
      echo "pgvector: $("$PYTHON" -c 'import os,psycopg;c=psycopg.connect(os.environ["CTXLAYER_PG_DSN"],autocommit=True);c.execute("create extension if not exists vector");print(c.execute("select extversion from pg_extension where extname=%s",("vector",)).fetchone()[0])')"
      echo "embedder: $("$PYTHON" -m ctxlayer.embedder describe)";
      echo "gpu_device_requests: none (no GPU used in this run; any model vectors were computed beforehand, see embed-cache manifest)"; echo "host: $(uname -srm), $(nproc) cores"; echo "batch: $BATCH"; } > "$D/meta.txt"
    "$PYTHON" tools/pgv_driver.py --config "$cfg" --out "$D/part1" "${DRV[@]}"
  done;;
docker)
  [ "${CTXLAYER_EMBEDDER:-hash}" = hash ] || { echo "CTXLAYER_EMBEDDER=cache is only supported with MODE=dsn (the container client does not mount the cache)"; exit 2; }
  command -v docker >/dev/null || { echo "docker not found; use MODE=dsn with your own Postgres + pgvector"; exit 2; }
  docker info >/dev/null 2>&1 || { echo "the Docker daemon is not reachable; start it or use MODE=dsn"; exit 2; }
  export BATCH
  tools/pgv_remote.sh images _
  trap 'for c in $CONFIGS; do tools/pgv_remote.sh down "$c" >/dev/null 2>&1 || true; done; tools/pgv_remote.sh images-down _ >/dev/null 2>&1 || true' EXIT
  for cfg in $CONFIGS; do
    tools/pgv_remote.sh up "$cfg"
    tools/pgv_remote.sh client "$cfg" --seeds "$SEEDS" --syn-runs "$SYN_RUNS" --scale "$SCALE"
    # wait for the client container to finish (it runs the whole job list for this config)
    for _ in $(seq 1 1800); do
      st=$(docker inspect -f '{{.State.Status}}' "ctxl-pgv-cl-$cfg-1" 2>/dev/null || echo gone)
      [ "$st" = running ] || [ "$st" = created ] || break; sleep 2
    done
    ec=$(docker inspect -f '{{.State.ExitCode}}' "ctxl-pgv-cl-$cfg-1"); [ "$ec" = 0 ] || { echo "client for $cfg exited with $ec"; tools/pgv_remote.sh logs "$cfg"; exit 1; }
    OUT="$OUT" tools/pgv_remote.sh fetch "$cfg"
  done;;
*) echo "MODE must be docker or dsn"; exit 2;;
esac
"$PYTHON" tools/report_daily.py "$OUT/$BATCH"
"$PYTHON" tools/report_daily_extra.py "$OUT/$BATCH" >/dev/null
echo "done: $OUT/$BATCH/results.md and extra.md. Compare the correctness table with evidence/pgvector/REAUDIT-20261129.md."
