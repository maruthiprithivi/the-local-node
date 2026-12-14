#!/usr/bin/env python3
"""Tiny fake vLLM / SGLang / Ollama HTTP servers with a simulated prefix cache, for OFF-BOX self-tests only.
They exist to exercise the probes and analyzers (reset paths, streaming formats, accounting fields, failure rows).
Nothing they return is a measurement of any real engine."""
import argparse, json, re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from fu_common import MockTokenizer

TOK = MockTokenizer()


def lcp(a, b):
    i, n = 0, min(len(a), len(b))
    while i < n and a[i] == b[i]:
        i += 1
    return i


class State:
    def __init__(self, engine, block=16, prefix_cache=True, dev_mode=True, fail_after=None, keep_alive_sim=None,
                 ctx=262144, ttft_per_token=2e-5, ignore_reset=False):
        self.engine, self.block, self.prefix_cache, self.dev_mode = engine, block, prefix_cache, dev_mode
        self.fail_after, self.keep_alive_sim, self.ctx, self.tpt = fail_after, keep_alive_sim, ctx, ttft_per_token
        self.ignore_reset = ignore_reset
        self.cache, self.q, self.h, self.nreq = [], 0.0, 0.0, 0
        self.loaded, self.last_used = (engine != "ollama"), time.time()
        self.lock = threading.Lock()

    def cached_for(self, ids):
        if not self.prefix_cache:
            return 0
        best = max((lcp(ids, c) for c in self.cache), default=0)
        best = min(best, len(ids) - 1)
        if self.engine == "vllm":
            best = (best // self.block) * self.block
        return best

    def touch_unload(self):
        if self.engine == "ollama" and self.keep_alive_sim is not None and self.loaded and time.time() - self.last_used > self.keep_alive_sim:
            self.loaded, self.cache = False, []


def make_handler(S):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"

        def log_message(self, *a):
            pass

        def _json(self, code, obj):
            b = json.dumps(obj).encode() if not isinstance(obj, (bytes, str)) else (obj if isinstance(obj, bytes) else obj.encode())
            self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n) or b"{}") if n else {}

        def do_GET(self):
            with S.lock:
                S.touch_unload()
            p = self.path
            if S.engine == "vllm" and p == "/metrics":
                lines = []
                if S.prefix_cache:
                    lines += ['vllm:prefix_cache_queries_total{engine="0",model_name="prefix-local"} %s' % S.q,
                              'vllm:prefix_cache_hits_total{engine="0",model_name="prefix-local"} %s' % S.h]
                return self._json(200, "\n".join(lines) + "\n")
            if S.engine == "vllm" and p == "/v1/models":
                return self._json(200, {"data": [{"id": "prefix-local"}]})
            if S.engine == "sglang" and p == "/get_model_info":
                return self._json(200, {"model_path": "/models"})
            if S.engine == "ollama" and p == "/api/tags":
                return self._json(200, {"models": [{"name": "prefix-local"}]})
            if S.engine == "vllm" and p == "/version":
                return self._json(200, {"version": "mock"})
            if S.engine == "sglang" and p == "/flush_cache":
                S.cache = S.cache if S.ignore_reset else []
                return self._json(200, "Cache flushed.")
            if S.engine == "sglang" and p == "/get_server_info":
                return self._json(200, {"mock": True})
            if S.engine == "ollama" and p == "/api/ps":
                return self._json(200, {"models": ([{"name": "prefix-local", "context_length": S.ctx}] if S.loaded else [])})
            if S.engine == "ollama" and p == "/api/version":
                return self._json(200, {"version": "mock"})
            self._json(404, {"error": "not found " + p})

        def do_POST(self):
            body = self._body()
            p = self.path
            if S.engine == "vllm" and p == "/reset_prefix_cache":
                if not S.dev_mode:
                    return self._json(404, {"detail": "Not Found"})
                S.cache = []
                return self._json(200, "")
            if S.engine == "ollama" and p == "/api/generate" and body.get("keep_alive") == 0 and not body.get("prompt"):
                with S.lock:
                    S.loaded, S.cache = False, []
                return self._json(200, {"done": True, "done_reason": "unload"})
            if S.engine == "ollama" and p == "/api/generate" and not body.get("prompt"):
                with S.lock:
                    S.loaded, S.last_used = True, time.time()
                return self._json(200, {"done": True, "done_reason": "load"})
            with S.lock:
                S.nreq += 1
                if S.fail_after is not None and S.nreq > S.fail_after:
                    return self._json(500, {"error": "injected failure"})
                S.touch_unload()
                if S.engine == "ollama" and not S.loaded:
                    S.loaded = True  # reload, cold
                prompt = body.get("prompt") or body.get("text") or ""
                ids = TOK.encode(prompt)
                maxn = (body.get("max_tokens") or (body.get("sampling_params") or {}).get("max_new_tokens")
                        or (body.get("options") or {}).get("num_predict") or 16)
                cached = S.cached_for(ids)
                S.q += len(ids); S.h += cached
                S.cache.append(ids) if S.engine != "ollama" else S.cache.__setitem__(slice(None), [ids])
                S.last_used = time.time()
            time.sleep(0.0005 + S.tpt * (len(ids) - cached))
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
            w = lambda o, sse=True: self.wfile.write((("data: " if sse else "") + json.dumps(o) + "\n\n" if sse else json.dumps(o) + "\n").encode()) or self.wfile.flush()
            toks = ["tok%d " % i for i in range(min(maxn, 8))]
            if S.engine == "vllm":
                for i, t in enumerate(toks):
                    w({"choices": [{"text": t, "finish_reason": None}]})
                w({"choices": [{"text": "", "finish_reason": "length"}]})
                w({"choices": [], "usage": {"prompt_tokens": len(ids), "completion_tokens": len(toks)}})
                self.wfile.write(b"data: [DONE]\n\n")
            elif S.engine == "sglang":
                acc = ""
                for i, t in enumerate(toks):
                    acc += t
                    last = i == len(toks) - 1
                    w({"text": acc, "meta_info": {"prompt_tokens": len(ids), "cached_tokens": cached, "completion_tokens": i + 1,
                                                   "finish_reason": {"type": "length", "length": maxn} if last else None}})
            else:
                for t in toks:
                    w({"response": t, "done": False}, sse=False)
                w({"response": "", "done": True, "done_reason": "length", "prompt_eval_count": len(ids) - cached,
                   "prompt_eval_cached_count": cached, "eval_count": len(toks)}, sse=False)
    return H


def serve(engine, port, **kw):
    S = State(engine, **kw)
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(S))
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, S


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("engine"); ap.add_argument("port", type=int); a = ap.parse_args()
    srv, S = serve(a.engine, a.port)
    print("mock", a.engine, "on", a.port, flush=True)
    threading.Event().wait()
