#!/usr/bin/env bash
# BL-0214 repro, one command from a clean checkout:   ./tools/repro_redis_cache.sh
# Replays the recorded warm answers (evidence/redis-cache/live-20261207/warm-answers.jsonl, no LLM calls) through both cache arms
# (FT.SEARCH HNSW and vector sets, beta) against a throwaway Redis 8.4.8 container, with the pinned Qwen3-Embedding-0.6B embedder in-process,
# then compares hits / correct hits / false hits per threshold with the recorded 7 Dec 2026 run (tools/rcache_compare.py).
# Network use (all free, no sign-ups; nothing needs a login): pip (pinned versions), Docker Hub pull of the digest-pinned image, one pinned Hugging Face snapshot (or SNAPSHOT=<local dir>).
# Env: OUT (must NOT exist, it is claimed atomically; default evidence/redis-cache/repro-<stamp>)  PORT (default 56379)  TOL (allowed |difference| per count, default 0; 2 on CPU/fp32 hosts)
#      VENV (default $OUT/venv, created fresh; an existing VENV is refused unless VENV_ADOPT=1, and its pinned versions are then verified)
#      SNAPSHOT (local HF snapshot dir named by the pinned revision; its file set must equal tools/embedder-manifest.sha256 exactly and every digest must match; the manifest itself is pinned by hash in this script)
#      CTXLAYER_EMBED_DEVICE / CTXLAYER_EMBED_DTYPE (default cuda+bfloat16 if a GPU is visible, else cpu+float32)  RUN_UNIT=0 skips the unit tests
#      GUARD_INTERVAL (seconds between guard checks while a stage runs, default 10)  ALLOW_NO_THERMAL=1 (host with no thermal zones at all; a zone that exists but cannot be read always fails closed)
#      LAUNCH_DEADLINE (120 s, docker run)  READY_DEADLINE (90 s, readiness+identity+metadata)  PULL_DEADLINE (1800 s)  DOCKER_CALL_TIMEOUT (30 s, every short docker call)
#      Test hooks (refused unless BL0214_TEST_HOOKS=1): LOADAVG_FILE, THERMAL_ROOT, MANIFEST, UNIT_ENV_PASS.
# Safety: local Docker daemon only (pinned to the validated unix socket before any other docker call), digest-pinned image, loopback only, 2g/2cpu/256 pids,
# a per-run Redis password (required on every connection) and a per-run identity key that the live run checks BEFORE its first write (it refuses to FLUSHALL anything else),
# only the container this run created and verified (name + per-run label) is removed, 85% start / 95% abort load+memory guard checked before and DURING every stage
# (venv, pip, tests, model fetch and verify, image pull, redis launch and readiness, the run), thermal cut at 85 C, unreadable measurements fail closed. The image stays in the local cache.
set -euo pipefail
cd "$(dirname "$0")/.."
IMAGE="redis:8.4.8@sha256:b9e537e7a39419c7cc2da1b359932a69de48a891c91f3fb605e19021148bc0fb"
EMBED_REPO="Qwen/Qwen3-Embedding-0.6B"; EMBED_REV="97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3"
PINS="redis==8.2.0 sentence-transformers==6.3.0 transformers==5.27.1 huggingface_hub==2.7.0 numpy==2.5.5"
RECORDED="evidence/redis-cache/live-20261207/redis-cache-live.jsonl"; WARM="evidence/redis-cache/live-20261207/warm-answers.jsonl"
MANIFEST_SHA256="843b4a91750483739b42c40032412d1f2e0506dee4352fe37328d16a73656fa1"       # trust root for the snapshot manifest (a changed manifest needs a changed script)
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$$-$RANDOM"; NAME="ctxlayer-redis-$RUN_ID"
OUT="${OUT:-evidence/redis-cache/repro-$RUN_ID}"; PORT="${PORT:-56379}"; TOL="${TOL:-0}"; GUARD_INTERVAL="${GUARD_INTERVAL:-10}"
LAUNCH_DEADLINE="${LAUNCH_DEADLINE:-120}"; READY_DEADLINE="${READY_DEADLINE:-90}"; PULL_DEADLINE="${PULL_DEADLINE:-1800}"; DOCKER_CALL_TIMEOUT="${DOCKER_CALL_TIMEOUT:-30}"
WORKER=""; STAGE_TAG=""; STAGE_N=0; WORK=""; RC=0; DOCKER_PINNED=0; LAUNCHED=0
for v in PORT TOL; do [[ "${!v}" =~ ^[0-9]+$ ]] || { echo "PORT and TOL must be non-negative integers" >&2; exit 2; }; done
for v in GUARD_INTERVAL LAUNCH_DEADLINE READY_DEADLINE PULL_DEADLINE DOCKER_CALL_TIMEOUT; do [[ "${!v}" =~ ^[1-9][0-9]*$ ]] || { echo "$v must be a positive integer" >&2; exit 2; }; done
for h in LOADAVG_FILE THERMAL_ROOT MANIFEST UNIT_ENV_PASS; do [ -z "${!h:-}" ] || [ "${BL0214_TEST_HOOKS:-0}" = 1 ] || { echo "refusing: $h is a test hook and needs BL0214_TEST_HOOKS=1" >&2; exit 2; }; done
MANIFEST="${MANIFEST:-$PWD/tools/embedder-manifest.sha256}"
[ -f "$RECORDED" ] && [ -f "$WARM" ] || { echo "missing recorded evidence ($RECORDED / $WARM): run from a full checkout" >&2; exit 2; }
command -v sha256sum >/dev/null && command -v timeout >/dev/null && command -v od >/dev/null && command -v find >/dev/null && command -v diff >/dev/null || { echo "sha256sum, timeout, od, find and diff are required" >&2; exit 2; }
if [ "${BL0214_TEST_HOOKS:-0}" != 1 ]; then [ "$(sha256sum "$MANIFEST" | cut -d' ' -f1)" = "$MANIFEST_SHA256" ] || { echo "tools/embedder-manifest.sha256 does not match the hash pinned in this script" >&2; exit 2; }; fi
case "$(realpath -m "$OUT")/" in "$(realpath -m evidence/redis-cache/live-20261207)"/*) echo "OUT must not be inside the recorded evidence folder" >&2; exit 2;; esac
mkdir -p "$(dirname "$OUT")"
mkdir "$OUT" 2>/dev/null || { echo "OUT=$OUT already exists (or cannot be created): it must be a new directory" >&2; exit 2; }
WORK="$(mktemp -d "${TMPDIR:-/tmp}/bl0214-repro.XXXXXX")"     # private (0700): container id file and scratch output live here, not in OUT
load_pct() { local n c m
  n=$(nproc --all 2>/dev/null) && [[ "$n" =~ ^[1-9][0-9]*$ ]] || return 1                                   # CPU count validated before any arithmetic
  c=$(awk -v n="$n" '$1 ~ /^[0-9]+(\.[0-9]+)?$/ {printf "%d", 100*$1/n; ok=1} END{exit !ok}' "${LOADAVG_FILE:-/proc/loadavg}") || return 1
  m=$(free 2>/dev/null | awk '$1 == "Mem:" && $2 ~ /^[0-9]+$/ && $7 ~ /^[0-9]+$/ && $2 > 0 && $7 <= $2 {printf "%d", 100*($2-$7)/$2; ok=1} END{exit !ok}') || return 1   # total and available validated first
  [[ "$c" =~ ^[0-9]+$ ]] && [[ "$m" =~ ^[0-9]+$ ]] || return 1; echo $(( c > m ? c : m )); }
temp_c() { local t="" z f v n=0
  for z in "${THERMAL_ROOT:-/sys/class/thermal}"/thermal_zone*; do [ -d "$z" ] || continue; n=$((n+1)); f="$z/temp"
    [ -r "$f" ] || return 1                                                  # a zone that exists but has no readable temp fails closed
    v=$(cat "$f" 2>/dev/null) && [[ "$v" =~ ^[0-9]+$ ]] || return 1
    v=$(( v / 1000 )); { [ -z "$t" ] || [ "$v" -gt "$t" ]; } && t=$v; done
  if [ "$n" = 0 ]; then [ "${ALLOW_NO_THERMAL:-0}" = 1 ] && { echo 0; return 0; }; return 1; fi; echo "$t"; }
guard() { # guard <label> <load/mem limit>; returns 0 ok, 3 load, 4 temp, 5 unreadable
  local p t; p=$(load_pct) || { echo "guard ($1): load/memory unreadable, failing closed" | tee -a "$OUT/guard.log"; return 5; }
  t=$(temp_c) || { echo "guard ($1): thermal zones missing or unreadable (ALLOW_NO_THERMAL=1 only covers a host with no zones), failing closed" | tee -a "$OUT/guard.log"; return 5; }
  echo "guard ($1): load/mem ${p}% max_temp ${t}C" >> "$OUT/guard.log"
  [ "$p" -ge "$2" ] && { echo "guard ($1): load/mem ${p}% >= $2%, stop" | tee -a "$OUT/guard.log"; return 3; }
  [ "$t" -ge 85 ] && { echo "guard ($1): ${t}C >= 85C, stop" | tee -a "$OUT/guard.log"; return 4; }
  return 0; }
need() { guard "$1" "${2:-85}" || exit $?; }
owned_pids() { local p kv   # pids (any depth) whose environment carries the per-stage tag we gave the stage at launch: ownership by marker, never by a saved bare PID or a pgid number
  for p in /proc/[0-9]*; do p=${p#/proc/}; [ "$p" = "$$" ] && continue
    while IFS= read -r -d '' kv; do if [ "$kv" = "BL0214_STAGE_TAG=$1" ]; then echo "$p"; break; fi; done 2>/dev/null < "/proc/$p/environ"
  done; }
stop_worker() { [ -n "$WORKER" ] || return 0
  local p i left
  for p in $(owned_pids "$STAGE_TAG"); do kill -TERM "$p" 2>/dev/null || true; done
  for i in 1 2 3 4 5; do [ -z "$(owned_pids "$STAGE_TAG")" ] && break; sleep 1; done
  for i in 1 2 3; do left=$(owned_pids "$STAGE_TAG"); [ -z "$left" ] && break; for p in $left; do kill -KILL "$p" 2>/dev/null || true; done; sleep 0.2; done   # also reaches members left behind after the leader exited
  wait "$WORKER" 2>/dev/null || true; WORKER=""; }
supervised() { # [STAGE_DEADLINE=s] supervised <label> <limit> <stdout-file|-> -- cmd args... : runs cmd tagged with a per-stage marker (inherited by every descendant); guard (and the optional deadline) checked every GUARD_INTERVAL; a trip signals only the processes carrying that tag
  local label=$1 limit=$2 outf=$3 st=0 t0=$SECONDS i dl="${STAGE_DEADLINE:-0}"; shift 4
  need "$label (start)" "$limit"
  STAGE_N=$((STAGE_N + 1)); STAGE_TAG="$RUN_ID-$STAGE_N"
  if [ "$outf" = - ]; then BL0214_STAGE_TAG="$STAGE_TAG" "$@" >/dev/null 2>&1 & else BL0214_STAGE_TAG="$STAGE_TAG" "$@" > "$outf" 2>&1 & fi
  WORKER=$!
  while kill -0 "$WORKER" 2>/dev/null; do
    for ((i = 0; i < GUARD_INTERVAL * 5; i++)); do kill -0 "$WORKER" 2>/dev/null || break; sleep 0.2; done
    kill -0 "$WORKER" 2>/dev/null || break
    if [ "$dl" -gt 0 ] && [ $((SECONDS - t0)) -ge "$dl" ]; then echo "DEADLINE ${dl}s exceeded during $label: cutting our own stage (tag $STAGE_TAG)" | tee -a "$OUT/guard.log"; stop_worker; exit 9; fi
    guard "$label" "$limit" && continue
    RC=$?; echo "GUARD TRIP (rc $RC) during $label: cutting our own stage (tag $STAGE_TAG)" | tee -a "$OUT/guard.log"
    stop_worker; exit "$RC"
  done
  wait "$WORKER" || st=$?
  WORKER=""; return $st; }
verify_snapshot() { # verify_snapshot <dir> <manifest> <listfile>: every listed digest matches AND the snapshot holds exactly the listed files
  cd "$1" || exit 1; sha256sum -c --quiet "$2" || exit 1
  find . ! -type d | sed 's#^\./##' | LC_ALL=C sort > "$3" || exit 1
  awk '{print $2}' "$2" | LC_ALL=C sort | diff -q - "$3" >/dev/null || { echo "snapshot file set differs from the manifest (unlisted or missing files)" >&2; exit 1; }; }
rcli() { REDISCLI_AUTH="$BL0214_PW" docker exec -e REDISCLI_AUTH "$CID" redis-cli "$@"; }
ready_probe() { local i   # runs as a supervised stage: readiness, port ownership, identity key, metadata
  for i in $(seq 1 60); do rcli ping 2>/dev/null | grep -q PONG && break; sleep 1; done
  rcli ping 2>/dev/null | grep -q PONG || { echo "redis did not start" >&2; exit 6; }
  [ "$(docker port "$CID" 6379/tcp | head -1)" = "127.0.0.1:$PORT" ] || { echo "published port does not belong to our container" >&2; exit 6; }
  rcli set bl0214:identity "$BL0214_IDENT" 2>/dev/null | grep -q OK || { echo "could not set the identity key" >&2; exit 6; }
  { echo "image: $IMAGE"; echo "arch: $(docker image inspect "$IMAGE" --format '{{.Architecture}}')"; echo "host_arch: $(uname -m)"
    echo "redis_version: $(rcli info server | tr -d '\r' | awk -F: '/redis_version/{print $2}')"
    echo "container_arch_uname: $(docker exec "$CID" uname -m)"
    echo "modules: $(rcli module list | tr '\n' ' ')"; } > "$OUT/redis.meta.txt"; }
export -f verify_snapshot rcli ready_probe
remove_own_container() { local id="" own
  [ -s "$WORK/cid" ] && id=$(cat "$WORK/cid")
  [ -z "$id" ] && id=$(timeout "$DOCKER_CALL_TIMEOUT" docker ps -aq --no-trunc --filter "name=^$NAME\$" --filter "label=bl0214-repro-run=$RUN_ID" 2>/dev/null | head -1)   # created but id never written: our unique name AND our run label
  [ -n "$id" ] || return 0
  own=$(timeout "$DOCKER_CALL_TIMEOUT" docker inspect --format '{{.Name}}|{{index .Config.Labels "bl0214-repro-run"}}' "$id" 2>/dev/null)
  if [ "$own" = "/$NAME|$RUN_ID" ]; then timeout "$DOCKER_CALL_TIMEOUT" docker rm -f -v "$id" >/dev/null 2>&1 && echo "removed container $id" || echo "WARNING: could not remove container $id" >&2
  else echo "WARNING: container $id is not verifiably ours ($own); NOT removed" >&2; fi; }
cleanup() { local rc=$?; set +e
  stop_worker
  [ "$DOCKER_PINNED" = 1 ] && [ "$LAUNCHED" = 1 ] && remove_own_container     # no docker call until the local socket is validated and a launch was attempted
  [ -n "$WORK" ] && [ -d "$WORK" ] && rm -rf "$WORK"
  echo "torn down (own container only; image left in cache)"; exit "$rc"; }
trap cleanup EXIT; trap 'exit 143' TERM; trap 'exit 130' INT; trap 'exit 129' HUP
need "before start" 85
# local daemon only: Python talks to this host's loopback, so Docker must run here too
[ -z "${DOCKER_HOST:-}" ] && { [ -z "${DOCKER_CONTEXT:-}" ] || [ "$DOCKER_CONTEXT" = default ]; } || { echo "refusing: DOCKER_HOST set or DOCKER_CONTEXT is not 'default' (needs the local daemon)" >&2; exit 2; }
[ "$(timeout "$DOCKER_CALL_TIMEOUT" docker context show 2>/dev/null)" = "default" ] || { echo "refusing: docker context is not 'default' (or docker did not answer)" >&2; exit 2; }
DSOCK=$(timeout "$DOCKER_CALL_TIMEOUT" docker context inspect default --format '{{.Endpoints.docker.Host}}' 2>/dev/null) && [[ "$DSOCK" == unix://* ]] || { echo "refusing: default docker endpoint is not a local unix socket" >&2; exit 2; }
unset DOCKER_CONTEXT; export DOCKER_HOST="$DSOCK"; DOCKER_PINNED=1   # every later docker call, including cleanup, is pinned to this local socket
echo "goal: engineering/GB10 efficiency; metric: repro hits/false-hits vs recorded; host $(uname -m); run $RUN_ID" > "$OUT/tags.txt"
VENV="${VENV:-$OUT/venv}"
if [ -e "$VENV" ]; then
  [ "${VENV_ADOPT:-0}" = 1 ] || { echo "VENV=$VENV already exists; set VENV_ADOPT=1 to adopt it (its pinned versions are then verified)" >&2; exit 2; }
  echo "venv adopted: $VENV" >> "$OUT/tags.txt"
else supervised "venv" 85 - -- python3 -m venv "$VENV" || { echo "venv creation failed" >&2; exit 5; }; fi
PY="$VENV/bin/python"
supervised "pip install" 85 "$OUT/pip.log" -- "$PY" -m pip install -q $PINS || { echo "pip install failed, see $OUT/pip.log" >&2; exit 5; }
# pin_check: every pinned package must be installed at exactly the pinned version (also for an adopted venv)
"$PY" -c "import importlib.metadata as m, sys
bad = [p for p in '$PINS'.split() if m.version(p.split('==')[0]) != p.split('==')[1]]
sys.exit('pin mismatch: ' + ' '.join(bad) if bad else 0)  # pin_check" || { echo "pinned versions not satisfied" >&2; exit 5; }
"$PY" -c 'import importlib.metadata as m; print("\n".join(sorted(f"{d.name}=={d.version}" for d in m.distributions())))' > "$OUT/pip-freeze.txt"
# entry points must import from a clean checkout with PYTHONPATH unset
env -u PYTHONPATH "$PY" tools/rcache_live.py --help >/dev/null && env -u PYTHONPATH "$PY" tools/rcache_compare.py --help >/dev/null || { echo "entry-point smoke test failed" >&2; exit 5; }
if [ "${RUN_UNIT:-1}" = 1 ]; then
  mkdir -p "$WORK/home" "$WORK/tmp"; pass=("BL0214_STAGE_TAG=$RUN_ID-$((STAGE_N + 1))")
  for v in ${UNIT_ENV_PASS:-}; do pass+=("$v=${!v-}"); done
  # the nested test run starts from an EMPTY environment (no DOCKER_HOST, tokens, user config); its own sandboxes then build their env from scratch
  supervised "unit tests" 85 "$OUT/unit.txt" -- env -i PATH=/usr/local/bin:/usr/bin:/bin LANG=C HOME="$WORK/home" XDG_CONFIG_HOME="$WORK/home" DOCKER_CONFIG="$WORK/home/.docker" TMPDIR="$WORK/tmp" PYTHONPATH="$PWD" "${pass[@]}" "$PY" -m unittest tests.test_rcache tests.test_rcache_identity tests.test_rcache_compare tests.test_repro_admission tests.test_repro_guard tests.test_repro_lifecycle tests.test_repro_isolation || { echo "unit tests failed, see $OUT/unit.txt" >&2; exit 8; }
  tail -4 "$OUT/unit.txt"
fi
if [ -z "${SNAPSHOT:-}" ]; then
  supervised "model fetch" 85 "$WORK/snap.out" -- "$PY" -c "from huggingface_hub import snapshot_download
print(snapshot_download('$EMBED_REPO', revision='$EMBED_REV', token=False))" || { echo "model fetch failed" >&2; exit 5; }
  SNAPSHOT=$(tail -1 "$WORK/snap.out")
fi
[ -d "$SNAPSHOT" ] && [ "$(basename "$SNAPSHOT")" = "$EMBED_REV" ] || { echo "SNAPSHOT is not a local directory named by the pinned revision $EMBED_REV" >&2; exit 5; }
supervised "model verify" 85 "$OUT/model-verify.txt" -- bash -c 'verify_snapshot "$@"' _ "$SNAPSHOT" "$MANIFEST" "$WORK/snapfiles.txt" || { echo "snapshot does not match tools/embedder-manifest.sha256 (digest mismatch, or unlisted/missing files); see $OUT/model-verify.txt" >&2; exit 5; }
if ! timeout "$DOCKER_CALL_TIMEOUT" docker image inspect "$IMAGE" >/dev/null 2>&1; then STAGE_DEADLINE="$PULL_DEADLINE" supervised "image pull" 85 - -- docker pull -q "$IMAGE" || { echo "image pull failed" >&2; exit 5; }; fi
need "before launch" 85
export BL0214_PW; BL0214_PW=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n'); export BL0214_IDENT; BL0214_IDENT=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
[[ "$BL0214_PW" =~ ^[0-9a-f]{32}$ ]] && [[ "$BL0214_IDENT" =~ ^[0-9a-f]{32}$ ]] || { echo "could not generate per-run credentials" >&2; exit 5; }
LAUNCHED=1
STAGE_DEADLINE="$LAUNCH_DEADLINE" supervised "redis launch" 85 "$WORK/run.out" -- docker run -d --name "$NAME" --cidfile "$WORK/cid" --label "bl0214-repro-run=$RUN_ID" --memory 2g --cpus 2 --pids-limit 256 -p "127.0.0.1:$PORT:6379" "$IMAGE" redis-server --requirepass "$BL0214_PW" || { echo "docker run failed" >&2; exit 6; }
export CID PORT IMAGE OUT; CID=$(cat "$WORK/cid")
STAGE_DEADLINE="$READY_DEADLINE" supervised "redis ready" 85 - -- bash -c ready_probe || { echo "redis readiness/identity step failed" >&2; exit 6; }
need "before run" 85
supervised "during run" 95 "$OUT/run.log" -- env CTXLAYER_REDIS_URL="redis://:$BL0214_PW@127.0.0.1:$PORT/0" CTXLAYER_REDIS_IDENTITY="$BL0214_IDENT" "$PY" tools/rcache_live.py --warm "$WARM" --snapshot "$SNAPSHOT" --out "$OUT/redis-cache-live.jsonl" --progress "$OUT/progress.json" || { echo "rcache_live.py failed, see $OUT/run.log" >&2; exit 7; }
tail -3 "$OUT/run.log"
"$PY" tools/rcache_compare.py "$RECORDED" "$OUT/redis-cache-live.jsonl" --tol "$TOL" --out "$OUT/compare.md" | tee "$OUT/compare.stdout"
echo "evidence: $OUT"
