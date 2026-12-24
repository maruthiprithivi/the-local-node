"""Recording pass-through in front of llama-server (sandbox loopback only). Loom's LOOM_LOCAL_LLM_BASE_URL points here, so every LLM
call Loom makes internally is seen on the wire: model, temperature, seed, max_tokens, stream, tool use, prompt size in characters
(the prompt text itself is not stored), status and latency. One JSON line per call to /state/logs/llm_wire.jsonl (G19)."""
import json
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UP = "http://127.0.0.1:11434"
LOG = "/state/logs/llm_wire.jsonl"
LOCK = threading.Lock()


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *a):
        pass

    def _fwd(self, method):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else None
        t0 = time.time()
        req = urllib.request.Request(UP + self.path, data=body, method=method,
                                     headers={k: v for k, v in self.headers.items() if k.lower() in ("content-type", "accept")})
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                data, code, ctype = r.read(), r.status, r.headers.get("Content-Type", "application/json")
        except urllib.error.HTTPError as e:
            data, code, ctype = e.read(), e.code, "application/json"
        if body and self.path.endswith("/chat/completions"):
            try:
                j = json.loads(body)
                msgs = j.get("messages") or []
                rec = {"t": round(t0, 3), "path": self.path, "status": code, "latency_s": round(time.time() - t0, 3),
                       "model": j.get("model"), "temperature": j.get("temperature"), "seed": j.get("seed"), "max_tokens": j.get("max_tokens"),
                       "max_completion_tokens": j.get("max_completion_tokens"), "top_p": j.get("top_p"), "stream": j.get("stream"),
                       "n_messages": len(msgs), "prompt_chars": sum(len(str(m.get("content", ""))) for m in msgs),
                       "tools": bool(j.get("tools")), "response_format": (j.get("response_format") or {}).get("type")}
                try:
                    d = json.loads(data)
                    u = d.get("usage") or {}
                    rec.update(prompt_tokens=u.get("prompt_tokens"), completion_tokens=u.get("completion_tokens"),
                               finish_reason=((d.get("choices") or [{}])[0]).get("finish_reason"))
                except ValueError:
                    pass
                with LOCK, open(LOG, "a") as f:
                    f.write(json.dumps(rec) + "\n")
            except ValueError:
                pass
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(data))); self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._fwd("GET")

    def do_POST(self):
        self._fwd("POST")


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 11435), H).serve_forever()
