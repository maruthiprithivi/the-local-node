#!/usr/bin/env python3
"""Pre-registered startup-failure ladder. Prints the ONE named configuration to try next, or 'none'.
It reads only the engine's own log and the stock check, so a config change is made only once the log proves the cause
(evaluation standard section 3). A run that is already a named configuration never climbs further."""
import json, os, re, sys


def decide(engine, tag_dir, already_named=False):
    if already_named:
        return "none", "already a named configuration; no further automatic change"
    status = open(os.path.join(tag_dir, "status.txt")).read() if os.path.exists(os.path.join(tag_dir, "status.txt")) else ""
    log = open(os.path.join(tag_dir, "server.log"), errors="replace").read() if os.path.exists(os.path.join(tag_dir, "server.log")) else ""
    failed = any(k in status for k in ("SERVER_NOT_READY", "SERVER_START_FAILED", "OLLAMA_IMPORT_FAILED", "OLLAMA_MODEL_NOT_LISTED"))
    if engine == "vllm":
        if failed and re.search(r"(larger than the available KV cache|estimated maximum model length|max_model_len.*(KV|cache))", log, re.I):
            return "vllm-maxlen", "log shows the default 262144-token context does not fit the memory envelope"
        sc = os.path.join(tag_dir, "stockcheck.json")
        if not failed and os.path.exists(sc):
            e = json.load(open(sc)).get("expectations", {}).get("init.enable_prefix_caching", {})
            if e.get("actual") is False:
                return "vllm-enable-prefix-caching", "stock log shows prefix caching OFF as shipped; run the named ON configuration as a separate row (stock stays the baseline)"
    if engine == "sglang" and failed and re.search(r"Not enough GPU memory for hybrid", log):
        return "sglang-mamba", "log shows the mamba state cache does not fit the envelope at the auto-computed size"
    if engine == "ollama" and failed and re.search(r"(out of memory|cudaMalloc|failed to allocate|unable to allocate|requires more (system )?memory|insufficient memory)", log, re.I):
        return "ollama-ctx", "log shows the VRAM-tiered default context (262144) does not fit"
    return "none", "no pre-registered trigger matched" + (" (start-up failed: root-cause by hand)" if failed else "")


if __name__ == "__main__":
    engine, d = sys.argv[1], sys.argv[2]
    name, why = decide(engine, d, already_named=len(sys.argv) > 3 and sys.argv[3] == "named")
    print(name); print(why, file=sys.stderr)
