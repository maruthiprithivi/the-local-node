"""Embedders. `HashEmbedder` is for unit tests only (deterministic, not semantic). `HttpEmbedder` calls an OpenAI-compatible /v1/embeddings
endpoint (the pinned real embedder runs on a local GPU; its pin is recorded in PINS.md before any official run)."""
import hashlib
import json
import math
import urllib.request


def normalize(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


class HashEmbedder:
    name = "hash-test-only"

    def __init__(self, dim=64):
        self.dim = dim

    def embed(self, text):
        v = [0.0] * self.dim
        for tok in text.lower().replace("?", " ").split():
            h = int.from_bytes(hashlib.sha256(tok.encode()).digest()[:4], "big")
            v[h % self.dim] += 1.0 if (h >> 8) & 1 else -1.0
        return normalize(v)


class HttpEmbedder:
    def __init__(self, url, model, dim, opener=None):
        self.url, self.model, self.dim, self.name = url, model, dim, model
        self._open = opener or (lambda req: urllib.request.urlopen(req, timeout=60))

    def embed(self, text):
        req = urllib.request.Request(self.url, json.dumps({"model": self.model, "input": text}).encode(), {"Content-Type": "application/json"})
        v = json.load(self._open(req))["data"][0]["embedding"]
        if len(v) != self.dim:
            raise ValueError(f"embedder returned {len(v)} dims, expected {self.dim}")
        return normalize(v)
