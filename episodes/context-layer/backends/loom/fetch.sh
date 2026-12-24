#!/usr/bin/env bash
# Download the pinned public artefacts into LOOM_HOME (default $HOME/loom-bl0211). The ONLY step that uses the network;
# the sandbox itself has none. Needs no key. Re-running skips anything already present and verified.
set -euo pipefail
KIT="$(cd "$(dirname "$0")" && pwd)"; . "$KIT/pins.env"
HOME_DIR="${LOOM_HOME:-$HOME/loom-bl0211}"; mkdir -p "$HOME_DIR"/{dl,images,llama,models}; cd "$HOME_DIR"
chk() { echo "$2  $1" | sha256sum -c - >/dev/null; }
[ -f dl/loom-stack.tar.gz ] && chk dl/loom-stack.tar.gz "$LOOM_STACK_SHA256" || { curl -fsSL -o dl/loom-stack.tar.gz "$LOOM_STACK_URL"; chk dl/loom-stack.tar.gz "$LOOM_STACK_SHA256"; }
[ -d dl/stack/loom-stack ] || { mkdir -p dl/stack; tar xzf dl/loom-stack.tar.gz -C dl/stack; }
[ -f llama/llama-$LLAMA_TAG-bin-ubuntu-x64.tar.gz ] || curl -fsSL -o llama/llama-$LLAMA_TAG-bin-ubuntu-x64.tar.gz "$LLAMA_URL"
chk llama/llama-$LLAMA_TAG-bin-ubuntu-x64.tar.gz "$LLAMA_SHA256"; [ -d llama/llama-$LLAMA_TAG ] || tar xzf llama/llama-$LLAMA_TAG-bin-ubuntu-x64.tar.gz -C llama
[ -f models/qwen2.5-3b-instruct-q4_k_m.gguf ] || curl -fsSL -o models/qwen2.5-3b-instruct-q4_k_m.gguf "$MODEL_URL"
chk models/qwen2.5-3b-instruct-q4_k_m.gguf "$MODEL_SHA256"
[ -d images/loom/app ] || python3 "$KIT/pull_image.py" ghcr.io clickhouse/loom "$LOOM_IMAGE_INDEX" images/loom
[ -x images/ch/usr/bin/clickhouse ] || python3 "$KIT/pull_image.py" docker.io "$CH_IMAGE" "$CH_IMAGE_INDEX" images/ch
[ "$CH_BINARY_SHA256" = TBD ] && { echo "CH binary sha256 (record in pins.env):"; sha256sum images/ch/usr/bin/clickhouse; } || chk images/ch/usr/bin/clickhouse "$CH_BINARY_SHA256"
# ripgrep (static musl) for the grep baseline, and the pinned public corpus mirror (bare clone, history included)
mkdir -p rg corpus
[ -x rg/rg ] || { curl -fsSL -o rg/rg.tgz "$RG_URL"; chk rg/rg.tgz "$RG_SHA256"; tar xzf rg/rg.tgz -C rg --strip-components=1 --wildcards '*/rg'; }
[ -d corpus/src.git ] || { git clone --bare -q "$CORPUS_REPO" corpus/src.git; }
[ "$(git -C corpus/src.git rev-parse main)" = "$CORPUS_COMMIT" ] || { echo "corpus main moved off the pinned commit: use refs below"; git -C corpus/src.git update-ref refs/heads/main "$CORPUS_COMMIT" 2>/dev/null || { echo "pinned commit missing from clone"; exit 4; }; }
# mount points the read-only root needs (bwrap cannot create them on a read-only bind)
cd images/loom; mkdir -p corpus cfg state llama models lessdb-src harness out var/lib/clickhouse run/loom; touch inner.sh devrunner.sh opt/clickhouse etc/hosts usr/local/bin/rg
echo "fetch ok: Loom $LOOM_TAG ($LOOM_COMMIT), ClickHouse $CH_VERSION, llama.cpp $LLAMA_TAG, Qwen2.5-3B-Instruct Q4_K_M"
