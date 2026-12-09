#!/usr/bin/env bash
# Rebuild every daily-use fixture from its seed. Same seeds => byte-identical files (the manifests carry sha256).
# daily/fixtures/hr-idp-seed<N>/   Workday-style HR feed + Okta System Log-style IdP stream + truth + workload.yaml (people)
# daily/fixtures/fleet-seed<N>/    Local Node fleet registry audit log (pseudonymised roster, assumed events) + workload.yaml (agents, MCP servers, skills)
set -euo pipefail
cd "$(dirname "$0")/.."
for s in ${SEEDS:-7 11 13 17 19}; do
  d=daily/fixtures/hr-idp-seed$s
  ${PYTHON:-python3} daily/gen_jml_exports.py --seed "$s" --out "$d" >/dev/null
  ${PYTHON:-python3} daily/exports_to_workload.py --exports "$d" --out "$d/workload.yaml" --verify "$d/truth.json" >/dev/null
  ${PYTHON:-python3} daily/fleet_registry.py --seed "$s" --out "daily/fixtures/fleet-seed$s" >/dev/null
  echo "seed $s: $(${PYTHON:-python3} -c "import json;d=json.load(open('$d/workload.derivation.json'));v=d['verify_against_truth'];print(f\"{d['entities']} people, {d['events']} events, {d['traps']} traps / {d['probes']} probes, replay==truth final {v['final_state_match']}/{v['workers']}, settled {v['settled_checkpoints_match']}/{v['settled_checkpoints']}\")")"
done
