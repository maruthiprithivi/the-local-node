#!/bin/sh
# Runs INSIDE the sandbox after the stack is up (called by inner.sh). BL-0211, daily-use arm: the HR feed + IdP log (people) and Local Node fleet registry
# (agents, MCP servers, skills) workloads, ALL five seeds (7 11 13 17 19), on Loom v1.3.0, namespace isolation (Loom's default), each with
# memory.search (comparable with the pgvector/neo4j arms) and memory.ask (scored on the facts it grounds on). Raw rows to /out/runs, phases to /out/phases.log.
# No code index here: these workloads write and read memories only.
cd /harness
ph() { echo "$(date -u +%FT%TZ) $*" >> /out/phases.log; }
mkdir -p /out/runs
ph "start daily"
python -c "import json,urllib.request;print(urllib.request.urlopen('http://127.0.0.1:7777/v1/health',timeout=20).read().decode())" > /out/health.json
python -c "from ctxlayer import loom_code as l;print(l.rss_by_process())" > /out/ram_idle.json
for op in search ask; do for seed in 7 11 13 17 19; do for kind in hr-idp fleet; do
  id=loom130-daily-$kind-$op-seed$seed
  CTXLAYER_LOOM_ISOLATION=namespace CTXLAYER_LOOM_ASKOP=$op python -m ctxlayer run --backend loom --workload daily/fixtures/$kind-seed$seed/workload.yaml \
    --out /out/runs --run-id $id > /out/runs/$id.log 2>&1; ph "daily $kind seed$seed $op rc=$?"
  python -c "from ctxlayer import loom_code as l;print(l.rss_by_process())" > /out/ram_after_$id.json
done; done; done
python /harness/backends/loom/summarize.py /out/runs > /out/daily_summary.json 2>/out/daily_summary.err; ph "daily summary rc=$?"
cp /state/logs/*.log /state/logs/*.txt /state/logs/llm_wire.jsonl /out/ 2>/dev/null
ph "done"
