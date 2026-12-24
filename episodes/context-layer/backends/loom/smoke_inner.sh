#!/bin/sh
# Runs INSIDE the sandbox after the stack is up (called by inner.sh). Writes to /out (the evidence dir).
cd /harness
# sandbox proof: no route out, no inherited env, read-only root, no host home
python - > /out/sandbox-check.txt 2>&1 <<'PY'
import socket, os
for host, port in (("1.1.1.1", 443), ("ghcr.io", 443), ("huggingface.co", 443), ("api.openai.com", 443)):
    try:
        socket.create_connection((host, port), timeout=4); print("REACHABLE", host)
    except Exception as e:
        print("blocked", host, type(e).__name__)
print("env vars inherited:", sorted(k for k in os.environ if k.startswith(("OPENAI", "ANTHROPIC", "GITHUB", "AWS", "ELEVEN"))) or "none of the key-like ones")
print("OPENAI_API_KEY is the literal placeholder set by loom.env:", os.environ.get("OPENAI_API_KEY"))
try:
    open("/etc/probe", "w"); print("root is WRITABLE")
except OSError as e:
    print("root fs read-only:", e.strerror)
print("home:", os.environ.get("HOME"), "listing:", sorted(os.listdir("/state"))[:6])
PY
cat /out/sandbox-check.txt
for mode in namespace shared; do
  CTXLAYER_LOOM_ISOLATION=$mode python -m ctxlayer run --backend loom --out /out/runs --run-id loom-$mode-seed$(python -c "from ctxlayer import workload;print(workload.load().seed)") || echo "run $mode failed rc=$?"
done
python /harness/backends/loom/summarize.py /out/runs > /out/summary.json; cat /out/summary.json
python /harness/backends/loom/llm_probe.py > /out/llm-probe.json 2>/out/llm-probe.err; echo "llm probe rc=$?"; cat /out/llm-probe.json
python - <<'PY' > /out/health.json
import urllib.request
print(urllib.request.urlopen("http://127.0.0.1:7777/v1/health", timeout=20).read().decode())
PY
cp /state/logs/*.log /state/logs/*.txt /out/ 2>/dev/null
