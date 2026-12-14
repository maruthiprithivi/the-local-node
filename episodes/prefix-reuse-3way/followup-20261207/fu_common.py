"""Shared client code for the prefix-reuse follow-up (run 1 stock baseline, run 2 daily use).

Python 3 standard library only (the driver container also has transformers for the real tokenizer).
No imputation anywhere: a missing value is None and stays visible in the JSONL and in the analysis.
"""
import json, os, re, time, urllib.request, urllib.error

ENGINES = ("vllm", "sglang", "ollama")
UNKNOWN = None


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def emit(fh, row):
    row = dict(row)
    row.setdefault("ts", now_iso())
    fh.write(json.dumps(row, sort_keys=True) + "\n")
    fh.flush()


def mem_used_frac(meminfo_path="/proc/meminfo"):
    mem = {}
    with open(meminfo_path) as f:
        for line in f:
            k, v = line.split(":", 1)
            mem[k] = int(v.strip().split()[0])
    return 1 - mem["MemAvailable"] / mem["MemTotal"]


class Watermark(RuntimeError):
    """Raised when host memory is at or above the add-no-load line."""


def gate(stop_marker=None, meminfo_path="/proc/meminfo", limit=None):
    if limit is None: limit = float(os.environ.get("MEM_CAP", "0.85"))  # AMENDMENT 20261211: default unchanged; run sets MEM_CAP=0.95
    if stop_marker and os.path.exists(stop_marker):
        raise RuntimeError("STOP marker present: " + stop_marker)
    used = mem_used_frac(meminfo_path)
    if used >= limit:
        raise Watermark("host memory %.1f%% >= %.0f%%: no new inference work" % (used * 100, limit * 100))
    return used


def parse_counter(body, name):
    """Sum a vLLM prometheus counter across label sets. None when the series does not exist."""
    pat = r"^vllm:" + re.escape(name) + r"(?:\{[^\n]*\})? ([0-9.e+-]+)$"
    vals = re.findall(pat, body or "", re.M)
    return sum(float(v) for v in vals) if vals else None


class Client:
    def __init__(self, engine, port, model="prefix-local", host="127.0.0.1", timeout=900):
        assert engine in ENGINES
        self.engine, self.model, self.timeout = engine, model, timeout
        self.base = "http://%s:%d" % (host, port)

    def call(self, path, data=None, method=None, timeout=None):
        req = urllib.request.Request(
            self.base + path,
            data=None if data is None else json.dumps(data).encode(),
            headers={"Content-Type": "application/json"},
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as r:
                return {"status": r.status, "body": r.read().decode()}
        except urllib.error.HTTPError as e:
            return {"status": e.code, "body": e.read().decode()}

    # ---- cache accounting sources -------------------------------------------------
    def vllm_counters(self):
        """prefix_cache queries/hits counters, or None values when prefix caching exposes none."""
        if self.engine != "vllm":
            return None
        try:
            body = self.call("/metrics", timeout=30)["body"]
        except Exception as e:  # visible, never silent
            return {"error": repr(e), "queries": None, "hits": None}
        return {"queries": parse_counter(body, "prefix_cache_queries_total"),
                "hits": parse_counter(body, "prefix_cache_hits_total")}

    # ---- one streamed generation --------------------------------------------------
    def stream(self, prompt, max_tokens):
        e = self.engine
        if e == "vllm":
            path = "/v1/completions"
            data = {"model": self.model, "prompt": prompt, "max_tokens": max_tokens, "temperature": 0,
                    "seed": 0, "stream": True, "stream_options": {"include_usage": True}}
        elif e == "sglang":
            path = "/generate"
            data = {"text": prompt, "sampling_params": {"max_new_tokens": max_tokens, "temperature": 0,
                                                         "skip_special_tokens": True}, "stream": True}
        else:
            path = "/api/generate"
            # stock: no num_ctx / num_batch / keep_alive here. Only per-request sampling controls.
            data = {"model": self.model, "prompt": prompt, "raw": True, "stream": True,
                    "options": {"num_predict": max_tokens, "temperature": 0, "seed": 0}}
        start = time.perf_counter()
        first = None
        n_events = 0
        text = ""
        last = None
        finish = None
        usage = {}
        req = urllib.request.Request(self.base + path, data=json.dumps(data).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            for raw in r:
                line = raw.decode().strip()
                if not line:
                    continue
                if line.startswith("data:"):
                    line = line[5:].strip()
                if line == "[DONE]":
                    continue
                try:
                    j = json.loads(line)
                except Exception:
                    continue
                n_events += 1
                last = j
                t = time.perf_counter() - start
                if e == "vllm":
                    piece = "".join(c.get("text", "") for c in j.get("choices", []))
                    for c in j.get("choices", []):
                        if c.get("finish_reason"):
                            finish = c["finish_reason"]
                    if j.get("usage"):
                        u = j["usage"]
                        usage = {"prompt_tokens": u.get("prompt_tokens"),
                                 "completion_tokens": u.get("completion_tokens"),
                                 "cached_tokens": (u.get("prompt_tokens_details") or {}).get("cached_tokens")}
                    text += piece
                elif e == "sglang":
                    full = j.get("text", "")
                    piece = full[len(text):] if full.startswith(text) else full
                    text = full
                    mi = j.get("meta_info") or {}
                    fr = mi.get("finish_reason")
                    if fr:
                        finish = fr.get("type") if isinstance(fr, dict) else fr
                    usage = {"prompt_tokens": mi.get("prompt_tokens"),
                             "completion_tokens": mi.get("completion_tokens"),
                             "cached_tokens": mi.get("cached_tokens")}
                else:
                    piece = j.get("response", "")
                    text += piece
                    if j.get("done"):
                        finish = j.get("done_reason")
                        usage = {"prompt_tokens": j.get("prompt_eval_count"),
                                 "completion_tokens": j.get("eval_count"),
                                 "cached_tokens": j.get("prompt_eval_cached_count")}
                if first is None and piece:
                    first = t
        wall = time.perf_counter() - start
        return {"ttft_s": first, "wall_s": wall, "n_events": n_events, "text": text, "finish_reason": finish,
                "usage": usage, "final_event": last}

    # ---- cache reset (identical in spirit to BL-0031) -----------------------------
    def reset(self):
        e = self.engine
        if e == "vllm":
            r = self.call("/reset_prefix_cache", {}, "POST")
            body = r["body"].strip().lower()
            ok = r["status"] == 200 and body not in ("false", '{"success":false}')
            try:
                j = json.loads(body)
                if isinstance(j, dict) and j.get("success") is False:
                    ok = False
            except Exception:
                pass
            return r, ok
        if e == "sglang":
            attempts = []
            for _ in range(7):
                r = self.call("/flush_cache", None, "GET")
                attempts.append(r)
                body = r["body"].strip().lower()
                if r["status"] == 200 and "false" not in body:
                    return {"attempts": attempts}, True
                if r["status"] != 400:
                    break
                time.sleep(5)
            return {"attempts": attempts}, False
        # ollama: unload, then load again with server defaults (no options, no keep_alive override)
        r = self.call("/api/generate", {"model": self.model, "keep_alive": 0, "stream": False})
        ps = self.call("/api/ps")
        try:
            ok = json.loads(r["body"]).get("done_reason") == "unload" and not json.loads(ps["body"]).get("models")
        except Exception:
            ok = False
        load = self.call("/api/generate", {"model": self.model, "stream": False})
        loaded = self.call("/api/ps")
        return {"unload": r, "ps_after_unload": ps, "load": load, "ps_after_load": loaded}, ok

    def ollama_loaded_context(self, reset_evidence=None):
        """context_length that Ollama actually loaded (stock default is VRAM tiered)."""
        try:
            body = (reset_evidence or {}).get("ps_after_load", {}).get("body") or self.call("/api/ps")["body"]
            ms = json.loads(body).get("models", [])
            return ms[0].get("context_length") if len(ms) == 1 else None
        except Exception:
            return None

    def version_info(self):
        try:
            if self.engine == "vllm":
                return self.call("/version", timeout=30)
            if self.engine == "sglang":
                r = self.call("/get_server_info", timeout=60)
                return r
            return self.call("/api/version", timeout=30)
        except Exception as ex:
            return {"error": repr(ex)}


# ---- tokenizers: the real one in the driver container, a mock for off-box self-tests ----
class MockTokenizer:
    """Whitespace tokens, ids by position-independent hash. Off-box self-tests only."""
    name = "mock-whitespace"

    def encode(self, text, add_special_tokens=False):
        return [int.from_bytes(__import__("hashlib").md5(w.encode()).digest()[:4], "big")
                for w in re.findall(r"\S+|\n", text)]

    def decode(self, ids):  # not used by the probes with the mock; kept for symmetry
        raise NotImplementedError

    def render(self, messages, tools=None, enable_thinking=False):
        out = []
        if tools:
            out.append("<|im_start|>system\n# Tools\n" + "\n".join(json.dumps(t, sort_keys=True) for t in tools))
            if messages and messages[0]["role"] == "system":
                out.append("\n\n" + messages[0]["content"])
            out.append("<|im_end|>\n")
        elif messages and messages[0]["role"] == "system":
            out.append("<|im_start|>system\n" + messages[0]["content"] + "<|im_end|>\n")
        last_user = max((i for i, m in enumerate(messages) if m["role"] == "user"), default=-1)
        for i, m in enumerate(messages):
            if m["role"] == "system":
                continue
            if m["role"] == "assistant":
                think = "<think>\n\n</think>\n\n" if i > last_user else ""  # mimics the template quirk
                tc = "".join("<tool_call>%s</tool_call>" % json.dumps(c, sort_keys=True) for c in m.get("tool_calls") or [])
                out.append("<|im_start|>assistant\n" + think + (m.get("content") or "") + tc + "<|im_end|>\n")
            elif m["role"] == "tool":
                out.append("<|im_start|>user\n<tool_response>\n" + m["content"] + "\n</tool_response><|im_end|>\n")
            else:
                out.append("<|im_start|>user\n" + m["content"] + "<|im_end|>\n")
        out.append("<|im_start|>assistant\n<think>\n\n</think>\n\n")
        return "".join(out)


class HFTokenizer:
    def __init__(self, path):
        from transformers import AutoTokenizer  # driver container / venv only
        self.tok = AutoTokenizer.from_pretrained(path, local_files_only=True, trust_remote_code=False)
        self.name = "hf:" + type(self.tok).__name__

    def encode(self, text, add_special_tokens=False):
        return self.tok.encode(text, add_special_tokens=add_special_tokens)

    def decode(self, ids):
        return self.tok.decode(ids)

    def render(self, messages, tools=None, enable_thinking=False):
        return self.tok.apply_chat_template(messages, tools=tools, tokenize=False,
                                            add_generation_prompt=True, enable_thinking=enable_thinking)


def load_tokenizer(spec):
    return MockTokenizer() if spec == "mock" else HFTokenizer(spec)


def nearest_rank(vals, p):
    """Nearest-rank percentile (same convention as BL-0031: p95 of n=3 is the max)."""
    s = sorted(vals)
    if not s:
        return None
    import math
    k = max(1, math.ceil(p / 100.0 * len(s)))
    return s[k - 1]


def median(vals):
    s = sorted(vals)
    if not s:
        return None
    m = len(s) // 2
    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2
