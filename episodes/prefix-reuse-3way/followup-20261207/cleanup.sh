#!/bin/bash
# Remove everything this follow-up created: containers, volumes (names pr-fu-*), and the SGLang image if WE loaded it.
# Never touches resident-vllm, containers it did not create, ports, or other jobs' files.
set -u
RES="${RES:-$HOME/bench/results/prefix-reuse-followup-20261207}"
ids=$(docker ps -aq --filter label=pr-fu=1); [ -z "$ids" ] || docker rm -f $ids
if [ "${KEEP_VOLUMES:-0}" != 1 ]; then for v in pr-fu-vllm-jit pr-fu-sglang-jit pr-fu-ollama-store; do docker volume rm "$v" 2>/dev/null && echo "removed volume $v"; done; fi
if [ -f "$RES/sglang-image-loaded-by-followup" ] && [ "${KEEP_SGLANG_IMAGE:-0}" != 1 ]; then
  docker rmi sha256:67510d42555ae5e2d6b070e39ce932cd6c616924c10017a21fc0224a71439e18 && rm -f "$RES/sglang-image-loaded-by-followup" && echo "removed SGLang image we loaded"
fi
docker ps -a --filter label=pr-fu=1 --format '{{.Names}}' | sed 's/^/STILL PRESENT: /'
echo "cleanup done $(date '+%F %T %z')"
