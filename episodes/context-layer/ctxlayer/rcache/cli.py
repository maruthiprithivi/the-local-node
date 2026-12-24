"""python -m ctxlayer.rcache.cli run --arm ft|vs --out runs/redis-cache-<id>.jsonl   (live: needs Redis 8.4 on CTXLAYER_REDIS_URL, an embedder, an LLM)
python -m ctxlayer.rcache.cli selftest   (offline: fake redis + hash embedder; proves the pipeline wiring, produces NO publishable numbers)

Live env (never printed): CTXLAYER_REDIS_URL, CTXLAYER_EMBED_URL, CTXLAYER_EMBED_MODEL, CTXLAYER_EMBED_DIM, CTXLAYER_LLM_URL, CTXLAYER_LLM_MODEL."""
import argparse
import json
import os
import sys
import time
import urllib.request
import uuid
from pathlib import Path

from . import cache, embed, evalrun

WL = Path(__file__).resolve().parents[2] / "workload" / "paraphrases.json"


def load_workload():
    """Load the frozen paraphrase set. Negatives live in paraphrases.json (ood + near-miss); any hit on a negative is a false hit."""
    d = json.loads(WL.read_text())
    if d.get("status") != "frozen":
        raise SystemExit(f"paraphrases.json status is {d.get('status')!r}, not frozen")
    intents = {i["intent"]: i["questions"] for i in d["intents"]}
    negatives = []
    for n in d["negatives"]:
        q = n["q"] if isinstance(n, dict) else n
        negatives.append((q, None))
    return intents, negatives


def llm_answer(q):
    url, model = os.environ["CTXLAYER_LLM_URL"], os.environ["CTXLAYER_LLM_MODEL"]
    body = {"model": model, "messages": [{"role": "user", "content": q}], "temperature": 0.0, "seed": 7, "max_tokens": 200}
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    t0 = time.perf_counter()
    r = json.load(urllib.request.urlopen(req, timeout=600))
    return {"answer": r["choices"][0]["message"]["content"], "tokens": r["usage"]["completion_tokens"], "seconds": time.perf_counter() - t0}


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("--arm", choices=["ft", "vs"], required=True); r.add_argument("--out", required=True)
    sub.add_parser("selftest")
    a = ap.parse_args(argv)
    if a.cmd == "selftest":
        from tests.test_rcache import FakeRedis
        client, emb, model = FakeRedis(), embed.HashEmbedder(64), (lambda q: {"answer": "stub", "tokens": 10, "seconds": 1.0})
        c = cache.FtSearchCache(client, emb)
    else:
        import redis
        client = redis.Redis.from_url(os.environ["CTXLAYER_REDIS_URL"], protocol=2)  # redis-py 8 defaults to RESP3; cache.py parses RESP2 replies
        emb = embed.HttpEmbedder(os.environ["CTXLAYER_EMBED_URL"], os.environ["CTXLAYER_EMBED_MODEL"], int(os.environ["CTXLAYER_EMBED_DIM"]))
        model = llm_answer
        c = (cache.FtSearchCache if a.arm == "ft" else cache.VectorSetCache)(client, emb)
    rid = f"redis-{c.arm}-{time.strftime('%Y%m%dT%H%M%S')}-{uuid.uuid4().hex[:6]}"
    c.create_index()
    intents, negatives = load_workload()
    rows, cost = evalrun.collect(c, intents, negatives, model, time.perf_counter)
    sweep = evalrun.sweep(rows, cost)
    if a.cmd == "run":
        info = client.info("memory")
        with open(a.out, "a") as f:
            for x in rows:
                f.write(json.dumps({"run_id": rid, "arm": c.arm, "kind": "probe", **x}) + "\n")
            for s in sweep:
                f.write(json.dumps({"run_id": rid, "arm": c.arm, "kind": "threshold", **s}) + "\n")
            f.write(json.dumps({"run_id": rid, "arm": c.arm, "kind": "memory", "used_memory": info.get("used_memory"), "entries": c.n, "embedder": emb.name}) + "\n")
    print(rid, [(s["threshold"], s["hit_rate"], s["false_hit_rate"]) for s in sweep] if a.cmd == "selftest" else "written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
