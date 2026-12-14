#!/bin/bash
# PREP ONLY (no GPU, no inference): copy the SGLang image BL-0031 used from the host that has it to the benchmark host over the LAN,
# streamed (no tar on disk), exactly as BL-0031 moved it. Run ON the source host.
# Needs: image present on the source host, ~37 GB free on the destination /var/lib/docker, SSH from source to destination over the LAN.
# DEST (user@host of the benchmark host) has no default: it is host-specific and not published.
set -eu
ID=sha256:67510d42555ae5e2d6b070e39ce932cd6c616924c10017a21fc0224a71439e18
: "${DEST:?set DEST=user@benchmark-host}"
docker image inspect "$ID" --format '{{.Id}} {{.Size}}' > /dev/null
ssh -o BatchMode=yes "$DEST" "df --output=avail -BG /var/lib/docker | tail -1" | awk '{ if ($1+0 < 80) { print "refuse: under 80 GiB free on destination"; exit 1 } }'
date '+start %F %T %z'
docker save "$ID" | ssh -o BatchMode=yes "$DEST" "docker load"
date '+end %F %T %z'
ssh -o BatchMode=yes "$DEST" "docker image inspect $ID --format '{{.Id}}' && mkdir -p ~/bench/results/prefix-reuse-followup-20261207 && touch ~/bench/results/prefix-reuse-followup-20261207/sglang-image-loaded-by-followup"
