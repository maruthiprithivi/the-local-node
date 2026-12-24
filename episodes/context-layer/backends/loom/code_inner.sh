#!/bin/sh
# Runs INSIDE the sandbox after the stack is up (called by inner.sh). BL-0211: code-index arm + JML rerun on Loom v1.3.0.
# Each phase writes its own files to /out and a PHASE line to /out/phases.log; a failed phase is recorded, never skipped silently.
cd /harness
ph() { echo "$(date -u +%FT%TZ) $*" >> /out/phases.log; }
mkdir -p /out/code /out/runs
ph "start"
# sandbox proof (no route out, no inherited key-like env, read-only root, no host home)
python - > /out/sandbox-check.txt 2>&1 <<'PY'
import socket, os
for host, port in (("1.1.1.1", 443), ("ghcr.io", 443), ("github.com", 443), ("huggingface.co", 443), ("api.openai.com", 443)):
    try: socket.create_connection((host, port), timeout=4); print("REACHABLE", host)
    except Exception as e: print("blocked", host, type(e).__name__)
print("key-like env inherited:", sorted(k for k in os.environ if k.startswith(("OPENAI", "ANTHROPIC", "GITHUB", "AWS", "ELEVEN", "HF_"))) or "none")
try: open("/etc/probe", "w"); print("root is WRITABLE")
except OSError as e: print("root fs read-only:", e.strerror)
print("home:", os.environ.get("HOME"))
PY
python -c "import json,urllib.request;print(urllib.request.urlopen('http://127.0.0.1:7777/v1/health',timeout=20).read().decode())" > /out/health.json
python -c "from ctxlayer import loom_code as l;print(l.rss_by_process())" > /out/ram_idle.json
# 1. index the pinned public corpus
cd /app && set -a && . /cfg/loom.env && set +a
loom code init --namespace code-tln --org dev > /out/init.log 2>&1; ph "init rc=$?"
loom code backfill --namespace code-tln --org dev --embed > /out/backfill.log 2>&1; ph "backfill rc=$?"
cd /harness
# 2. G17 isolation smoke, G5 token-cap probe (a NO-GO stops the run before anything expensive), unit tests + real-library construction test (G19)
python -m ctxlayer.loom_code_run isolation --out /out/code > /out/isolation.log 2>&1; ph "G17 isolation rc=$?"
python -m ctxlayer.loom_code_run probe --out /out/code > /out/probe.log 2>&1; PR=$?; ph "G5 probe rc=$PR"
if [ $PR -ne 0 ]; then ph "G5 NO-GO: stopping before the long phases"; cp /state/logs/*.log /state/logs/llm_wire.jsonl /out/ 2>/dev/null; exit 4; fi
LOOM_BL0211_RG=/usr/local/bin/rg python -m unittest tests.test_loom_code tests.test_loom_code_eval tests.test_loom_real -v > /out/unit.log 2>&1; ph "unit+real rc=$?"
# 3. retrieval: file@5 / unit@5, prompt tokens, latency, Loom legs vs ripgrep (all text files and code files only); then the code.ask arm
LOOM_BL0211_RG=/usr/local/bin/rg python -m ctxlayer.loom_code_run retrieval --out /out/code > /out/retrieval.log 2>&1; ph "retrieval rc=$?"
python -m ctxlayer.loom_code_run ask --out /out/code > /out/ask.log 2>&1; ph "code.ask rc=$?"
python -c "from ctxlayer import loom_code as l;print(l.rss_by_process())" > /out/ram_after_retrieval.json
# 4. JML arm rerun on v1.3.0, seed 7: memory.search (comparable with the v1.2.0 smoke) and memory.ask (scored on the facts it grounds on)
for op in search ask; do for mode in namespace shared; do
  CTXLAYER_LOOM_ISOLATION=$mode CTXLAYER_LOOM_ASKOP=$op python -m ctxlayer run --backend loom --out /out/runs --run-id loom130-$op-$mode-seed7 > /out/runs/loom130-$op-$mode.log 2>&1; ph "jml $op $mode rc=$?"
done; done
python /harness/backends/loom/summarize.py /out/runs > /out/jml_summary.json 2>/out/jml_summary.err; ph "jml summary rc=$?"
# 5. stale-memory change harness: 60 memories, 6 kinds of change (mutates only the sandbox-local git remote; runs last on purpose)
python -m ctxlayer.loom_code_run stale --out /out/code > /out/stale.log 2>&1; ph "stale rc=$?"
python -c "from ctxlayer import loom_code as l;print(l.rss_by_process())" > /out/ram_end.json
cp /state/logs/*.log /state/logs/*.txt /state/logs/llm_wire.jsonl /out/ 2>/dev/null
ph "done"
