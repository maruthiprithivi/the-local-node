"""BL-0214 stage 2: both cache arms over the frozen set against a loopback Redis 8.4.8, replaying the recorded warm answers
(tools/rcache_warm.py output). Writes raw JSONL (probe rows with run_id, lookup_ms, embed_ms, redis_ms), per-threshold rows with p50/p95, memory rows,
exact-repeat rows, and a named synthetic 10k-fill probe.
usage: python tools/rcache_live.py --warm warm-answers.jsonl --snapshot <hf snapshot dir> --out OUT.jsonl   (env CTXLAYER_REDIS_URL)"""
import argparse, json, os, sys, time, uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ctxlayer.rcache import cache, evalrun
from ctxlayer.rcache.cli import load_workload
from ctxlayer.rcache.local_embed import LocalEmbedder

ap = argparse.ArgumentParser(); ap.add_argument("--warm", required=True); ap.add_argument("--snapshot", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--progress", default=None)
a = ap.parse_args()
IDENT = os.environ.get("CTXLAYER_REDIS_IDENTITY", "")
if not IDENT:
    print("refusing: CTXLAYER_REDIS_IDENTITY is not set (the repro script sets it; this run flushes Redis and must prove which instance it talks to)", file=sys.stderr); sys.exit(3)
OUTF = open(a.out, "x")  # exclusive create: never append to or overwrite an existing evidence file
THR = (0.80, 0.85, 0.90, 0.95)

def prog(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)
    if a.progress: Path(a.progress).write_text(json.dumps({"ts": time.time(), "msg": msg}))

def pct(xs, p):
    if not xs: return None
    s = sorted(xs); k = (len(s) - 1) * p / 100; f = int(k); c = min(f + 1, len(s) - 1)
    return s[f] + (s[c] - s[f]) * (k - f)

import redis
client = redis.Redis.from_url(os.environ["CTXLAYER_REDIS_URL"], protocol=2)  # redis-py 8 defaults to RESP3; cache.py parses RESP2 replies
from ctxlayer.rcache.identity import verify_identity, IdentityError
try:
    verify_identity(client, IDENT)          # before ANY write, including the FLUSHALL below
except IdentityError as e:
    print(f"refusing: {e}", file=sys.stderr); sys.exit(3)
info = client.info("server")
prog(f"redis {info['redis_version']} ping {client.ping()}")
intents, negatives = load_workload()
warm = {}
for line in open(a.warm):
    r = json.loads(line); warm[r["q"]] = r
for intent, qs in intents.items():
    w = warm[qs[0]]
    assert "error" not in w and (w.get("answer") or "").strip(), f"bad warm row {intent}"
prog(f"warm rows ok: {len(warm)}")
emb = LocalEmbedder(a.snapshot)
for t in ["warmup one", "warmup two", "warmup three"] * 2: emb.embed(t)   # embedder warm-up (CUDA init), not recorded
prog(f"embedder {emb.name} loaded")

class Probe:
    """wraps a cache arm: records the embed time of each lookup so redis_ms = lookup_ms - embed_ms"""
    def __init__(self, c): self.c, self.embed_ms = c, []
    arm = property(lambda s: s.c.arm)
    n = property(lambda s: s.c.n)
    def put(self, *x): return self.c.put(*x)
    def lookup(self, q):
        r = self.c.lookup(q); self.embed_ms.append(emb.last_ms); return r

out = OUTF
def w(o): out.write(json.dumps(o) + "\n"); out.flush()
batch = {"batch_id": f"redis-cache-live-{time.strftime('%Y%m%dT%H%M%S')}", "embedder": emb.name, "redis_version": info["redis_version"], "device": emb.device, "dtype": emb.dtype, "machine": __import__("platform").machine(), "note": "warm answers replayed from recorded LLM-host calls; embedder in-process, query prompt on all texts"}
w({"kind": "batch", **batch})
import numpy as np
for arm in ("ft", "vs"):
    client.flushall()
    c = (cache.FtSearchCache if arm == "ft" else cache.VectorSetCache)(client, emb)
    rid = f"redis-{c.arm}-{time.strftime('%Y%m%dT%H%M%S')}-{uuid.uuid4().hex[:6]}"
    c.create_index()
    mem0 = client.info("memory")["used_memory"]
    pr = Probe(c)
    model = lambda q: {"answer": warm[q]["answer"], "tokens": warm[q]["tokens"], "seconds": warm[q]["seconds"]}
    prog(f"{rid} collect")
    rows, cost = evalrun.collect(pr, intents, negatives, model, time.perf_counter)
    # collect() calls lookup only for probes, in order, so embed_ms aligns with rows
    assert len(pr.embed_ms) == len(rows), (len(pr.embed_ms), len(rows))
    for x, e in zip(rows, pr.embed_ms):
        x["embed_ms"] = e; x["redis_ms"] = x["lookup_ms"] - e
    mem1 = client.info("memory")["used_memory"]
    for x in rows:
        x["negative_kind"] = None
    kinds = {n["q"]: n.get("kind") for n in json.loads((Path(__file__).resolve().parents[1] / "workload" / "paraphrases.json").read_text())["negatives"]}
    for x in rows:
        if x["intent"] is None: x["negative_kind"] = kinds.get(x["q"])
    for x in rows: w({"run_id": rid, "arm": c.arm, "kind": "probe", **x})
    for t in THR:
        s = evalrun.at_threshold(rows, cost, t)
        hits = [r for r in rows if r["sim"] is not None and r["sim"] >= t]; miss = [r for r in rows if not (r["sim"] is not None and r["sim"] >= t)]
        wrong_pos = [r for r in hits if r["intent"] is not None and r["cached_intent"] != r["intent"]]
        neg = [r for r in hits if r["intent"] is None]
        s.update({"hit_ms_p95": pct([r["lookup_ms"] for r in hits], 95), "miss_ms_p95": pct([r["lookup_ms"] for r in miss], 95),
                  "hit_redis_ms_p50": pct([r["redis_ms"] for r in hits], 50), "miss_redis_ms_p50": pct([r["redis_ms"] for r in miss], 50),
                  "hit_redis_ms_p95": pct([r["redis_ms"] for r in hits], 95), "miss_redis_ms_p95": pct([r["redis_ms"] for r in miss], 95),
                  "false_wrong_intent_positives": len(wrong_pos), "false_negative_hits": len(neg),
                  "false_ood": sum(1 for r in neg if r["negative_kind"] == "ood"), "false_near_miss": sum(1 for r in neg if r["negative_kind"] == "near-miss"),
                  "hit_n": len(hits), "miss_n": len(miss)})
        w({"run_id": rid, "arm": c.arm, "kind": "threshold", **s})
    # exact repeat: warm phrasing looked up again
    for intent in list(intents)[:3]:
        r = pr.c.lookup(intents[intent][0]); w({"run_id": rid, "arm": c.arm, "kind": "exact_repeat", "intent": intent, "sim": r["similarity"], "cached_intent": r["intent"]})
    w({"run_id": rid, "arm": c.arm, "kind": "memory", "entries": c.n, "used_memory_empty_index": mem0, "used_memory": mem1,
       "ram_per_10k_gross_extrapolated": mem1 / c.n * 10000, "ram_per_10k_delta_extrapolated": (mem1 - mem0) / c.n * 10000,
       "note": "linear extrapolation from N=60; gross includes the empty-server baseline"})
    prog(f"{rid} main done mem0={mem0} mem60={mem1}")
    # named synthetic 10k-fill probe (random unit vectors, real cache code path, GPU not used)
    client.flushall()
    class RandEmb:
        dim = emb.dim; name = "synthetic-random-unit-vectors"
        def __init__(s): s.rng = np.random.default_rng(7)
        def embed(s, t):
            v = s.rng.standard_normal(s.dim).astype("float32"); v /= np.linalg.norm(v); return v.tolist()
    c2 = (cache.FtSearchCache if arm == "ft" else cache.VectorSetCache)(client, RandEmb())
    c2.create_index(); base = client.info("memory")["used_memory"]
    ans = [warm[q]["answer"] for q in warm]; qs_all = [q for v in intents.values() for q in v]
    t0 = time.perf_counter()
    for i in range(10000):
        c2.put(f"{qs_all[i % len(qs_all)]} [synthetic {i}]", ans[i % len(ans)], f"synthetic-{i % 60}")
    fill_s = time.perf_counter() - t0
    m10k = client.info("memory")["used_memory"]
    # lookup latency at 10k with real embeddings of the first 100 probes
    lat = []
    c2.emb = emb
    for q in [x["q"] for x in rows[:100]]:
        t1 = time.perf_counter(); c2.lookup(q); lat.append((time.perf_counter() - t1) * 1000)
    w({"run_id": rid, "arm": c.arm, "kind": "fill10k_probe", "name": "synthetic 10k fill (random unit vectors, answers cycled from the 60 recorded, TTL as in the arm)",
       "entries": c2.n, "used_memory_empty_index": base, "used_memory_10k": m10k, "ram_per_10k_measured_gross": m10k, "ram_per_10k_measured_delta": m10k - base,
       "fill_seconds": fill_s, "lookup_ms_p50_at_10k": pct(lat, 50), "lookup_ms_p95_at_10k": pct(lat, 95), "lookup_n": len(lat)})
    prog(f"{rid} fill10k done m10k={m10k}")
w({"kind": "end", "ts": time.time()})
prog("ALL DONE")
