#!/usr/bin/env bash
# Run one pgvector config's batch on a Docker host: a database container and a client container on a private network.
# Nothing is published on any host port, nothing is installed on the host, no GPU, a random throwaway password (never printed).
# The Docker host is this machine by default. Set REMOTE=<ssh alias> to use a single separate test host over ssh instead.
# Most readers want tools/repro_pgvector_batch.sh, which calls this script for every config and builds the reports.
#   tools/pgv_remote.sh images _   (once)  then  BATCH=pgvector-<utc> tools/pgv_remote.sh up <stock|topk20|hnsw>; at the end: down <config> for each, then images-down _
#   tools/pgv_remote.sh client <config> [driver args, e.g. --only hr-7]   # create + start a client that runs tools/pgv_driver.py (short; the box only starts and polls it)
#   tools/pgv_remote.sh status <config> | logs <config> | fetch <config> | down <config>
# Images: pgvector/pgvector:0.8.0-pg17 (same pin as the Nov 14 batches) and python:3.12-slim for the client (pip installs go inside that container).
# Load guard: refuses to start at >= 85% host cpu or memory; the driver will not start a job at >= 95%. Caps: db 2g/2 cpus, client 1g/1 cpu.
set -euo pipefail
cd "$(dirname "$0")/.."
DBIMG="pgvector/pgvector:0.8.0-pg17"; CLIMG="python:3.12-slim"
STATE="${STATE_DIR:-$HOME/.ctxlayer-pgv}"; mkdir -p "$STATE"; chmod 700 "$STATE"
cmd="${1:-}"; CFG="${2:-}"; shift 2 || true
CC=(--restart=no); [ -z "${CGROUP_PARENT:-}" ] || CC+=(--cgroup-parent="$CGROUP_PARENT")   # optional cgroup parent for every container
[ -n "$CFG" ] || { echo "usage: up|client|status|logs|fetch|down <config> ..."; exit 2; }
SF="$STATE/$CFG.env"; [ -f "$SF" ] && . "$SF"
REMOTE="${REMOTE:-}"   # empty = local Docker
SSHO=(-o BatchMode=yes -o ControlMaster=no -o ControlPath=none)
dock() { if [ -n "$REMOTE" ]; then ssh "${SSHO[@]}" "$REMOTE" "docker $(printf "%q " "$@")"; else docker "$@"; fi; }
onhost() { if [ -n "$REMOTE" ]; then ssh "${SSHO[@]}" "$REMOTE" "$1"; else bash -c "$1"; fi; }
load_pct() { onhost 'awk -v c=$(nproc) "{printf \"%d \", 100*\$1/c}" /proc/loadavg; free | awk "/Mem:/{printf \"%d\", 100*(\$2-\$7)/\$2}"' | awk '{print ($1>$2)?$1:$2}'; }
OUT="${OUT:-evidence/pgvector}"
case "$cmd" in
up)
  [ -z "${NAME:-}" ] || { echo "$CFG already up: $NAME"; exit 0; }
  BATCH="${BATCH:?set BATCH=pgvector-<utc timestamp>}"
  p=$(load_pct); echo "load check (before start): ${p}%"; [ "$p" -lt 85 ] || { echo "load >= 85%, stopping"; exit 3; }
  [ -f "$STATE/images.env" ] || { echo "run: tools/pgv_remote.sh images _ first"; exit 1; }
  PULLED=""
  NAME="ctxl-pgv-$CFG"
  dock network create "ctxl-pgv-net-$CFG" >/dev/null
  PW=$(head -c 24 /dev/urandom | base64 | tr -dc A-Za-z0-9)
  printf 'POSTGRES_PASSWORD=%s\nPOSTGRES_DB=ctxlayer\n' "$PW" | dock run -d "${CC[@]}" --name "ctxl-pgv-db-$CFG" --network "ctxl-pgv-net-$CFG" --env-file /dev/stdin --memory 2g --cpus 2 --pids-limit 256 "$DBIMG" >/dev/null
  umask 077; { echo "NAME=$NAME"; echo "BATCH=$BATCH"; echo "PULLED='$PULLED'"; echo "PW=$PW"; echo "N=0"; } > "$SF"
  for i in $(seq 1 60); do dock exec "ctxl-pgv-db-$CFG" pg_isready -U postgres -d ctxlayer -q 2>/dev/null && break; sleep 1; done
  D="$OUT/$BATCH/$CFG"; mkdir -p "$D"
  { echo "config: $CFG"; echo "db image: $DBIMG"; echo "db digest: $(dock image inspect "$DBIMG" --format '{{index .RepoDigests 0}}')"; echo "db arch: $(dock image inspect "$DBIMG" --format '{{.Architecture}}')"
    echo "client image: $CLIMG  digest: $(dock image inspect "$CLIMG" --format '{{index .RepoDigests 0}}')"
    echo "postgres: $(dock exec "ctxl-pgv-db-$CFG" psql -U postgres -d ctxlayer -Atc 'show server_version')"
    echo "db caps: memory 2g cpus 2 pids 256; client caps: memory 1g cpus 1; no published ports (private docker network)"
    echo "gpu_device_requests: $(dock inspect "ctxl-pgv-db-$CFG" --format '{{json .HostConfig.DeviceRequests}}') (null = no GPU attached)"
    echo "host: $(onhost 'uname -srm; nproc' | tr '\n' ' ') (kernel, machine, cores); batch: $BATCH"; } > "$D/meta.txt"
  echo "up: ctxl-pgv-db-$CFG (state file $SF, never printed)";;
client)
  [ -n "${NAME:-}" ] || { echo "$CFG not up"; exit 1; }
  N=$((N + 1)); sed -i "s/^N=.*/N=$N/" "$SF"; CN="ctxl-pgv-cl-$CFG-$N"
  ARGS=("$@")
  printf 'CTXLAYER_PG_DSN=postgresql://postgres:%s@ctxl-pgv-db-%s:5432/ctxlayer\n' "$PW" "$CFG" | dock create "${CC[@]}" --name "$CN" --network "ctxl-pgv-net-$CFG" --env-file /dev/stdin --memory 1g --cpus 1 -w /work "$CLIMG" \
    bash -c 'pip install -q --disable-pip-version-check --target /pylib "psycopg[binary]==3.2.3" PyYAML==6.0.2 >/tmp/pip.log 2>&1 || { cat /tmp/pip.log; exit 4; }; for i in $(seq 1 120); do python -c "import sys;sys.path.insert(0,\"/pylib\");import os,psycopg;psycopg.connect(os.environ[\"CTXLAYER_PG_DSN\"],connect_timeout=2)" 2>/dev/null && break; sleep 1; done; PYTHONPATH=/pylib exec python tools/pgv_driver.py "$@"' _ --config "$CFG" --batch "$BATCH" --out "/out/part$N" "${ARGS[@]}" >/dev/null
  tar -c --exclude=__pycache__ --exclude='*.pyc' --transform 's,^,work/,' ctxlayer daily workload backends tools pyproject.toml | dock cp - "$CN":/
  dock start "$CN" >/dev/null; echo "started $CN";;
status)
  dock ps -a --filter "name=$NAME" --format '{{.Names}}  {{.Status}}';;
logs)
  CN="ctxl-pgv-cl-$CFG-${N}"; dock logs --tail 40 "$CN" 2>&1;;
fetch)
  D="$OUT/$BATCH/$CFG"; mkdir -p "$D"
  for i in $(seq 1 "$N"); do dock cp "ctxl-pgv-cl-$CFG-$i:/out" - | tar -x -C "$D" --strip-components=1; done
  echo "fetched into $D"; ls "$D";;
down)
  [ -n "${NAME:-}" ] || { echo "$CFG not up"; exit 0; }
  for i in $(seq 1 "$N"); do dock rm -f "ctxl-pgv-cl-$CFG-$i" >/dev/null 2>&1 || true; done
  dock rm -f "ctxl-pgv-db-$CFG" >/dev/null 2>&1 || true; dock network rm "ctxl-pgv-net-$CFG" >/dev/null 2>&1 || true
  rm -f "$SF"; echo "torn down: $CFG containers and network; state file deleted (images are removed once, by: images-down)";;
images)
  # check each image BEFORE pulling; remember only what we pulled (one shared step, not per config)
  P=""
  for im in "$DBIMG" "$CLIMG"; do if dock image inspect "$im" >/dev/null 2>&1; then echo "already present, will not remove: $im"; else dock pull -q "$im" >/dev/null; P="$P $im"; echo "pulled by us: $im"; fi; done
  umask 077; echo "PULLED_IMAGES='$P'" > "$STATE/images.env";;
images-down)
  . "$STATE/images.env"; for im in $PULLED_IMAGES; do dock rmi "$im" >/dev/null 2>&1 && echo "removed pulled image $im"; done; echo "images we pulled: ${PULLED_IMAGES:-none}"; rm -f "$STATE/images.env";;
*) echo "unknown command $cmd"; exit 2;;
esac
