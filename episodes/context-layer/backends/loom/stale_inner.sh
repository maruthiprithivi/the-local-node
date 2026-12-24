#!/bin/sh
# Runs INSIDE the sandbox after the stack is up (called by inner.sh). BL-0211, stale-memory arm on its own fresh stack: index the pinned public corpus,
# then 60 memories x 6 kinds of change (mutates only the sandbox-local git remote). Split from code_inner.sh after the first full run failed at plan time
# (see PLAN.md addendum 2): the plan needs per_path=3 to find 60 applicable targets.
cd /harness
ph() { echo "$(date -u +%FT%TZ) $*" >> /out/phases.log; }
mkdir -p /out/code
ph "start stale"
cd /app && set -a && . /cfg/loom.env && set +a
loom code init --namespace code-tln --org dev > /out/init.log 2>&1; ph "init rc=$?"
loom code backfill --namespace code-tln --org dev --embed > /out/backfill.log 2>&1; ph "backfill rc=$?"
cd /harness
python -c "from ctxlayer import loom_code as l;print(l.rss_by_process())" > /out/ram_idle.json
python -m ctxlayer.loom_code_run stale --out /out/code > /out/stale.log 2>&1; ph "stale rc=$?"
python -c "from ctxlayer import loom_code as l;print(l.rss_by_process())" > /out/ram_end.json
cp /state/logs/*.log /state/logs/*.txt /state/logs/llm_wire.jsonl /out/ 2>/dev/null
ph "done"
