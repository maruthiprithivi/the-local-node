#!/usr/bin/env python3
"""Verify that an engine really ran on stock settings, and capture the effective defaults from its own logs.

  stockcheck.py ENGINE --cmd-file launch-cmd.txt --env-file docker-env.json --log server.log [--named-config NAME]

stock = nothing set except what the shared host forces: model path, served name, host, port, and ONE memory-envelope
flag. Named configurations (the startup-failure ladder in PREREG.md) add exactly one flag each. Anything else that is
non-default is reported as `not_stock` and the run's label must change. Exit code 0 = stock, 1 = not stock.
"""
import argparse, ast, json, os, re, sys

ALLOWED_FLAGS = {
    "vllm": {"--model", "--served-model-name", "--host", "--port", "--gpu-memory-utilization"},
    "sglang": {"--model-path", "--served-model-name", "--host", "--port", "--mem-fraction-static"},
    "ollama": set(),
}
NAMED = {  # one flag / env each, only after the stock attempt's own log proved the cause
    "vllm-maxlen": {"vllm": {"--max-model-len"}},
    "sglang-mamba": {"sglang": {"--max-mamba-cache-size"}},
    "ollama-ctx": {"ollama": {"OLLAMA_CONTEXT_LENGTH"}},
    "vllm-enable-prefix-caching": {"vllm": {"--enable-prefix-caching"}},
}
ALLOWED_VLLM_NONDEFAULT_KEYS = {"model", "model_tag", "host", "port", "served_model_name", "gpu_memory_utilization"}
ALLOWED_ENV_PREFIX_EXTRAS = {"vllm": {"VLLM_SERVER_DEV_MODE", "VLLM_NO_USAGE_STATS"}, "sglang": set(), "ollama": {"OLLAMA_HOST"}}
HARNESS_ENV = {"HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HOME", "TMPDIR", "HOME", "XDG_CACHE_HOME", "TRITON_CACHE_DIR"}


def flags_in(cmd):
    return set(re.findall(r"(?<![\w-])(--[a-z][a-z0-9-]*)", cmd))


def parse_vllm_log(text):
    out = {"non_default_args": None, "init": {}}
    m = re.search(r"non-default args: (\{.*\})", text)
    if m:
        try:
            out["non_default_args"] = ast.literal_eval(m.group(1))
        except Exception as e:
            out["non_default_args_parse_error"] = repr(e)
    m = re.search(r"Initializing a V1 LLM engine \(([^)]*)\) with config: (.*)", text)
    if m:
        out["version"], cfg = m.group(1), m.group(2)
        for k, conv in (("enable_prefix_caching", lambda s: s == "True"), ("enable_chunked_prefill", lambda s: s == "True"),
                        ("enforce_eager", lambda s: s == "True"), ("max_seq_len", int), ("seed", int)):
            mm = re.search(r"(?<![\w])%s=([^,\s]+)" % k, cfg)
            if mm:
                out["init"][k] = conv(mm.group(1))
        mm = re.search(r"'cudagraph_mode': <CUDAGraphMode\.(\w+)", cfg)
        if mm:
            out["init"]["cudagraph_mode"] = mm.group(1)
            out["init"]["cudagraph_mode_is_none"] = mm.group(1) == "NONE"
    for key, rx in (("attention_block_size", r"attention block size to (\d+) tokens"), ("gpu_kv_cache_tokens", r"GPU KV cache size: ([\d,]+) tokens"),
                    ("available_kv_gib", r"Available KV cache memory: ([\d.]+) GiB")):
        mm = re.search(rx, text)
        if mm:
            out[key] = float(mm.group(1).replace(",", "")) if "." in mm.group(1) else int(mm.group(1).replace(",", ""))
    out["errors"] = re.findall(r"^.*(?:ValueError|RuntimeError|OutOfMemory|CUDA out of memory)[^\n]*$", text, re.M)[:5]
    return out


def parse_sglang_log(text):
    out = {"server_args": None}
    m = re.search(r"server_args=(\{.*\})", text)
    if m:
        try:
            out["server_args"] = ast.literal_eval(m.group(1))
        except Exception as e:
            out["server_args_parse_error"] = repr(e)
    mm = re.search(r"max_total_num_tokens=(\d+), chunked_prefill_size=(\d+), max_prefill_tokens=(\d+), max_running_requests=(\d+), context_len=(\d+)", text)
    if mm:
        out["log"] = dict(zip(("max_total_num_tokens", "chunked_prefill_size", "max_prefill_tokens", "max_running_requests", "context_len"), map(int, mm.groups())))
    out["errors"] = re.findall(r"^.*(?:RuntimeError|Not enough GPU memory|OutOfMemory)[^\n]*$", text, re.M)[:5]
    return out


def parse_ollama_log(text):
    out = {"env": {}, "log": {}}
    m = re.search(r'msg="server config" env="map\[(.*?)\]"\n?', text)
    if m:
        for k, v in re.findall(r"(OLLAMA_[A-Z_]+):(\S*)", m.group(1)):
            out["env"][k] = v
    m = re.search(r'vram-based default context" total_vram="([\d.]+) GiB" default_num_ctx=(\d+)', text)
    if m:
        out["log"] = {"total_vram_gib": float(m.group(1)), "default_num_ctx": int(m.group(2))}
    out["errors"] = re.findall(r"^.*level=ERROR[^\n]*$", text, re.M)[:5]
    return out


def lookup(parsed, key):
    cur = parsed
    for part in key.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def check(engine, cmd_text=None, env_json=None, log_text="", named=()):
    allowed = set(ALLOWED_FLAGS[engine])
    for n in named:
        allowed |= NAMED[n].get(engine, set())
    rep = {"engine": engine, "named_configs": list(named), "reasons": []}
    parsed = {"vllm": parse_vllm_log, "sglang": parse_sglang_log, "ollama": parse_ollama_log}[engine](log_text)
    rep["parsed"] = parsed
    if cmd_text is None:
        rep["reasons"].append("no launch command supplied: the flag allow-list was not verified")
    else:
        extra = sorted(f for f in _server_flags(engine, cmd_text) if f not in allowed)
        rep["cmd_flags_not_allowed"] = extra
        if extra:
            rep["reasons"].append("extra server flags: %s" % extra)
    if engine == "vllm" and parsed["non_default_args"] is not None:
        allowed_keys = set(ALLOWED_VLLM_NONDEFAULT_KEYS)
        if "vllm-maxlen" in named:
            allowed_keys.add("max_model_len")
        if "vllm-enable-prefix-caching" in named:
            allowed_keys.add("enable_prefix_caching")
        extra_keys = sorted(set(parsed["non_default_args"]) - allowed_keys)
        rep["log_non_default_keys_not_allowed"] = extra_keys
        if extra_keys:
            rep["reasons"].append("non-default args in the engine's own log: %s" % extra_keys)
    elif engine == "vllm":
        rep["reasons"].append("engine log has no 'non-default args' line: cannot confirm stock from the log")
    if env_json is not None:
        env = {e.split("=", 1)[0]: e.split("=", 1)[1] if "=" in e else "" for e in env_json}
        okenv = ALLOWED_ENV_PREFIX_EXTRAS[engine] | HARNESS_ENV | set(NAMED_ENV_ALLOWED(named))
        bad = sorted(k for k in env if re.match(r"(VLLM|SGLANG|OLLAMA|SGL)_", k) and k not in okenv)
        if engine == "ollama":  # the official image sets OLLAMA_HOST itself; we only allow that one
            bad = sorted(k for k in env if k.startswith("OLLAMA_") and k not in okenv)
        rep["env_not_allowed"] = bad
        if bad:
            rep["reasons"].append("extra engine env: %s" % bad)
    exp = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "defaults_expected.json"))).get(engine, {})
    results = {}
    for k, spec in exp.items():
        actual = lookup(parsed, k)
        if actual is None and k.startswith("env."):
            actual = parsed.get("env", {}).get(k[4:])
        results[k] = {"expected": spec["expected"], "actual": actual, "status": "not_captured" if actual is None else ("match" if actual == spec["expected"] else "MISMATCH")}
    rep["expectations"] = results
    rep["stock"] = not rep["reasons"]
    return rep


def NAMED_ENV_ALLOWED(named):
    return [e for n in named for e in NAMED[n].get("ollama", set()) if e.startswith("OLLAMA_")]


def _server_flags(engine, cmd_text):
    """Flags that belong to the engine server (not to docker run): everything after the server module/binary name."""
    marker = {"vllm": "vllm.entrypoints.openai.api_server", "sglang": "sglang.launch_server", "ollama": "ollama serve"}[engine]
    if marker in cmd_text:
        return flags_in(cmd_text.split(marker, 1)[1])
    if engine == "ollama":
        return []  # official image runs its default entrypoint: a docker run line carries no ollama server flags
    return flags_in(cmd_text)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("engine", choices=["vllm", "sglang", "ollama"])
    ap.add_argument("--cmd-file"); ap.add_argument("--env-file"); ap.add_argument("--log", required=True)
    ap.add_argument("--named-config", action="append", default=[])
    ap.add_argument("--json-out")
    a = ap.parse_args(argv)
    rep = check(a.engine, open(a.cmd_file).read() if a.cmd_file else None,
                json.load(open(a.env_file)) if a.env_file else None, open(a.log, errors="replace").read(), a.named_config)
    s = json.dumps(rep, indent=2, sort_keys=True, default=str)
    if a.json_out:
        open(a.json_out, "w").write(s + "\n")
    print(s)
    return 0 if rep["stock"] else 1


if __name__ == "__main__":
    sys.exit(main())
