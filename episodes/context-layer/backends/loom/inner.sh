#!/bin/sh
# Runs INSIDE the bwrap sandbox: starts ClickHouse, llama-server, Loom; runs "$@"; tears down.
set -u
T0=$(date +%s)
up() { python -c "import urllib.request,sys;sys.exit(0 if urllib.request.urlopen(sys.argv[1],timeout=3).status==200 else 1)" "$1" >/dev/null 2>&1; }
S=/state; LOGS=$S/logs; mkdir -p $LOGS $S/chdata/tmp $S/chdata/user_files $S/loomvar /run/loom /tmp
cp -r /lessdb-src/lemmagen3 $S/chdata/lemmagen3 2>/dev/null || true
export CLICKHOUSE_PASSWORD=loomdev
# 0. code-index arm: seed the local git remote (a pinned, already-public clone made by fetch step) once
if [ -d /corpus/src.git ] && [ ! -d /state/remote/the-local-node.git ]; then mkdir -p /state/remote && cp -r /corpus/src.git /state/remote/the-local-node.git; fi
export GIT_CONFIG_GLOBAL=/state/gitconfig GIT_CONFIG_SYSTEM=/dev/null; printf '[safe]\n\tdirectory = *\n[user]\n\tname = loom-bl0211\n\temail = loom-bl0211@invalid\n' > /state/gitconfig
# 1. ClickHouse OSS (bundled image's binary, v26.10.4.207), loopback only
/opt/clickhouse server --config-file=/cfg/ch/config.xml >$LOGS/clickhouse.log 2>&1 &
CH=$!
# 2. local LLM: llama.cpp, CPU only
LD_LIBRARY_PATH=/llama /llama/llama-server -m /models/qwen2.5-3b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 11434 -c ${LLAMA_CTX:-20480} -t ${LLAMA_THREADS:-6} --parallel 1 --alias qwen2.5:3b >$LOGS/llama.log 2>&1 &
LL=$!
for i in $(seq 1 60); do /opt/clickhouse client --user loom --password loomdev -q "select 1" >/dev/null 2>&1 && break; sleep 1; done
/opt/clickhouse client --user loom --password loomdev -q "CREATE DATABASE IF NOT EXISTS loom" || echo "ch db create failed" >&2
for i in $(seq 1 120); do up http://127.0.0.1:11434/health && break; sleep 1; done
# 2b. wire tap in front of the LLM (records what Loom sends: model, temperature, seed, max_tokens)
python /harness/backends/loom/llm_tap.py 11435 >$LOGS/llm_tap.log 2>&1 &
TAP=$!
# 3. Loom server v1.3.0 (image's own launcher), single-user, localhost only
set -a; . /cfg/loom.env; set +a
cd /app && /app/scripts/serve.sh >$LOGS/loom.log 2>&1 &
LM=$!
for i in $(seq 1 150); do up http://127.0.0.1:7777/v1/health/ready && break; sleep 1; done
for u in health/ready health; do python - "$u" >$LOGS/$(echo $u|tr / _).txt 2>&1 <<'PY'
import urllib.request,sys,urllib.error
try: r=urllib.request.urlopen("http://127.0.0.1:7777/v1/"+sys.argv[1],timeout=10); print(r.status, r.read().decode()[:3000])
except urllib.error.HTTPError as e: print(e.code, e.read().decode()[:3000])
except Exception as e: print("ERR",e)
PY
done
echo "stack up: ch=$CH llama=$LL loom=$LM at $(date -u +%FT%TZ) (boot $(( $(date +%s) - T0 ))s)" >&2; echo "boot_s=$(( $(date +%s) - T0 ))" > $LOGS/boot.txt
cd /harness
"$@"; RC=$?
kill $LM $TAP $LL $CH 2>/dev/null; sleep 3; kill -9 $LM $TAP $LL $CH 2>/dev/null
exit $RC
