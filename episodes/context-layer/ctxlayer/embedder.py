"""Embedders for the pgvector adapter.

Two modes, chosen by environment, so the old hash batch stays reproducible and a real model can be swapped in:

  CTXLAYER_EMBEDDER=hash   (default) the deterministic 64-dim hashed bag of tokens (no model, no network).
  CTXLAYER_EMBEDDER=cache  vectors computed ONCE by tools/embed.py for every text and probe the harness can ask for, read from a cache
                           folder (CTXLAYER_EMBED_CACHE=<folder>): manifest.json, keys.txt, vectors.f32.

The cache is keyed by the content hash sha256(role + newline + text). The role matters: the model embeds a question with an instruction
prefix and a stored fact without one, so the same string has two different vectors. A text that is not in the cache raises
MissingEmbedding; it never falls back to the hash embedder or to a guess. The vector dimension is whatever the manifest says.

    python -m ctxlayer.embedder verify --cache <folder> --inputs <inputs.jsonl> [--revision <sha>]
"""
import argparse
import array
import hashlib
import json
import math
import os
import sys
from pathlib import Path

HASH_DIM = 64
ROLES = ("document", "query")
MANIFEST, KEYS, VECTORS = "manifest.json", "keys.txt", "vectors.f32"
VECTOR_HNSW_LIMIT = 2000   # pgvector 0.8.0: HNSW on `vector` indexes up to 2000 dimensions, on `halfvec` up to 4000


def column_type(dim):
    """Column type for an embedding size: `vector` (float32) up to 2000 dimensions, `halfvec` (float16 storage) above, so HNSW can index it.
    CTXLAYER_PG_VECTOR_TYPE=vector|halfvec forces one (halfvec rounds every value to float16 in the database; the manifest still holds float32)."""
    forced = os.environ.get("CTXLAYER_PG_VECTOR_TYPE")
    if forced:
        if forced not in ("vector", "halfvec"):
            raise SystemExit("CTXLAYER_PG_VECTOR_TYPE must be vector or halfvec")
        return forced
    return "vector" if dim <= VECTOR_HNSW_LIMIT else "halfvec"


class MissingEmbedding(KeyError):
    pass


def text_key(role, text):
    if role not in ROLES:
        raise ValueError(f"role must be one of {ROLES}, got {role!r}")
    return hashlib.sha256(f"{role}\n{text}".encode()).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def literal(vec):
    """pgvector text form. Nine significant digits round trip a float32 exactly."""
    return "[" + ",".join(f"{x:.9g}" for x in vec) + "]"


class HashEmbedder:
    name = "hash64"
    dim = HASH_DIM

    def vector(self, text, role="document"):
        v = [0.0] * HASH_DIM
        for tok in text.lower().replace("_", " ").replace(":", " ").split():
            h = int.from_bytes(hashlib.sha256(tok.encode()).digest()[:4], "big")
            v[h % HASH_DIM] += 1.0 if (h >> 8) & 1 else -1.0
        n = sum(x * x for x in v) ** 0.5 or 1.0
        return [x / n for x in v]

    def embed(self, text, role="document"):
        # the Nov 14 and 4 Dec batches wrote six decimals; keep that text exactly
        return "[" + ",".join(f"{x:.6f}" for x in self.vector(text, role)) + "]"

    def describe(self):
        return {"embedder": "hash", "dim": HASH_DIM}


class CacheEmbedder:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.manifest = json.loads((self.folder / MANIFEST).read_text())
        self.dim = int(self.manifest["dim"])
        self.name = f"{self.manifest['model']}@{self.manifest['revision'][:12]}"
        keys = (self.folder / KEYS).read_text().split()
        vec = array.array("f")
        with open(self.folder / VECTORS, "rb") as f:
            vec.frombytes(f.read())
        if sys.byteorder == "big":
            vec.byteswap()
        if len(keys) != int(self.manifest["n"]) or len(vec) != len(keys) * self.dim:
            raise ValueError(f"cache {self.folder} is inconsistent: {len(keys)} keys, {len(vec)} floats, manifest n={self.manifest['n']} dim={self.dim}")
        self._row = {k: i for i, k in enumerate(keys)}
        self._vec = vec
        self._lit = {}

    def vector(self, text, role="document"):
        k = text_key(role, text)
        i = self._row.get(k)
        if i is None:
            raise MissingEmbedding(f"no cached embedding for a {role} text (key {k[:12]}, text {text[:60]!r}); rebuild the inputs file and re-embed")
        return self._vec[i * self.dim:(i + 1) * self.dim].tolist()

    def embed(self, text, role="document"):
        k = text_key(role, text)
        s = self._lit.get(k)
        if s is None:
            s = self._lit[k] = literal(self.vector(text, role))
        return s

    def describe(self):
        m = self.manifest
        return {"embedder": "cache", "model": m["model"], "revision": m["revision"], "dim": self.dim, "truncated_dim": m.get("truncated_dim"),
                "n": m["n"], "inputs_sha256": m["inputs_sha256"], "vectors_sha256": m["vectors_sha256"], "compute_dtype": m.get("compute_dtype")}


_ACTIVE = {}


def get():
    mode = os.environ.get("CTXLAYER_EMBEDDER", "hash")
    if mode == "hash":
        return _ACTIVE.setdefault(("hash", ""), HashEmbedder())
    if mode == "cache":
        folder = os.environ.get("CTXLAYER_EMBED_CACHE")
        if not folder:
            raise SystemExit("CTXLAYER_EMBEDDER=cache needs CTXLAYER_EMBED_CACHE=<folder made by tools/embed.py>")
        if ("cache", folder) not in _ACTIVE:
            _ACTIVE[("cache", folder)] = CacheEmbedder(folder)
        return _ACTIVE[("cache", folder)]
    raise SystemExit("CTXLAYER_EMBEDDER must be hash or cache")


def embed(text, role="document"):
    return get().embed(text, role)


def dim():
    return get().dim


def pg_type():
    return column_type(get().dim)


def read_inputs(path):
    """Inputs file: one JSON object per line {key, role, text}. Keys are recomputed, never trusted."""
    rows = []
    for ln, line in enumerate(Path(path).read_text().splitlines(), 1):
        r = json.loads(line)
        if r["key"] != text_key(r["role"], r["text"]):
            raise ValueError(f"{path}:{ln}: key does not match the content hash")
        rows.append(r)
    return rows


def verify(folder, inputs_path, revision=None, expect_dim=None):
    """Check a copied-back cache against the inputs it was made from. Returns a list of problems (empty means good)."""
    folder = Path(folder)
    bad = []
    try:
        m = json.loads((folder / MANIFEST).read_text())
    except (OSError, ValueError) as e:
        return [f"manifest unreadable: {e}"]
    if revision and m.get("revision") != revision:
        bad.append(f"revision {m.get('revision')} is not the pin {revision}")
    if expect_dim and int(m.get("dim", -1)) != expect_dim:
        bad.append(f"dim {m.get('dim')} is not the expected {expect_dim}")
    if m.get("inputs_sha256") != sha256_file(inputs_path):
        bad.append("inputs sha256 in the manifest is not the sha256 of the inputs file")
    for fname, field in ((KEYS, "keys_sha256"), (VECTORS, "vectors_sha256")):
        if m.get(field) != sha256_file(folder / fname):
            bad.append(f"{fname} sha256 differs from the manifest")
    if bad:
        return bad
    c = CacheEmbedder(folder)
    want = [r["key"] for r in read_inputs(inputs_path)]
    have = set(c._row)
    if set(want) != have or len(want) != len(have):
        bad.append(f"keys differ from inputs: {len(set(want) - have)} missing, {len(have - set(want))} extra")
    n, d = len(c._row), c.dim
    nonfinite = sum(1 for x in c._vec if not math.isfinite(x))
    if nonfinite:
        bad.append(f"{nonfinite} non finite values")
    else:
        worst = 0.0
        for i in range(n):
            nn = math.sqrt(sum(x * x for x in c._vec[i * d:(i + 1) * d]))
            worst = max(worst, abs(nn - 1.0))
        if worst > 1e-3:
            bad.append(f"vectors are not unit length (worst norm error {worst:.4g})")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify")
    v.add_argument("--cache", required=True)
    v.add_argument("--inputs", required=True)
    v.add_argument("--revision")
    v.add_argument("--dim", type=int)
    sub.add_parser("describe")
    a = ap.parse_args(argv)
    if a.cmd == "describe":
        print(json.dumps(dict(get().describe(), pg_column_type=pg_type()), sort_keys=True))
        return 0
    problems = verify(a.cache, a.inputs, a.revision, a.dim)
    if problems:
        print("VERIFY FAILED:\n  " + "\n  ".join(problems))
        return 1
    print("verify ok:", json.dumps(CacheEmbedder(a.cache).describe(), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
