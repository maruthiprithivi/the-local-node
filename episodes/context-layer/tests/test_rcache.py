"""Offline checks for BL-0214 (Redis semantic cache). A tiny fake Redis implements just the commands the cache issues, with exact cosine."""
import struct
import unittest

from ctxlayer.rcache import cache, embed, evalrun


class FakeRedis:
    def __init__(self):
        self.h, self.ttl, self.cmds, self.vs = {}, {}, [], {}

    def hset(self, key, mapping): self.h[key] = dict(mapping)
    def expire(self, key, s): self.ttl[key] = s
    def delete(self, k): self.vs.pop(k, None)

    def execute_command(self, *a):
        self.cmds.append(a)
        if a[0] == "FT.SEARCH":
            blob = a[a.index("B") + 1]; q = struct.unpack(f"{len(blob)//4}f", blob)
            best = None
            for k, f in self.h.items():
                v = struct.unpack(f"{len(f['vec'])//4}f", f["vec"])
                d = 1.0 - sum(x * y for x, y in zip(q, v))
                if best is None or d < best[0]: best = (d, k, f)
            if not best: return [0]
            d, k, f = best
            return [1, k.encode(), [b"a", f["a"].encode(), b"dist", str(d).encode(), b"intent", f["intent"].encode(), b"q", f["q"].encode()]]
        if a[0] == "VADD":
            self.vs.setdefault(a[1], {})[a[-1]] = {"vec": struct.unpack(f"{len(a[3])//4}f", a[3])}; return 1
        if a[0] == "VSETATTR":
            self.vs[a[1]][a[2]]["attr"] = a[3]; return 1
        if a[0] == "VSIM":
            q = struct.unpack(f"{len(a[3])//4}f", a[3]); best = None
            for el, e in self.vs.get(a[1], {}).items():
                s = (1 + sum(x * y for x, y in zip(q, e["vec"]))) / 2   # Redis vector-set scores are in 0..1
                if best is None or s > best[0]: best = (s, el, e)
            if not best: return []
            return [best[1].encode(), str(best[0]).encode(), best[2]["attr"].encode()]
        return "OK"


class Cache(unittest.TestCase):
    def setUp(self):
        self.r = FakeRedis(); self.e = embed.HashEmbedder(64)

    def test_index_command_is_hnsw_cosine_with_dim(self):
        c = cache.FtSearchCache(self.r, self.e); c.create_index()
        cmd = self.r.cmds[0]
        self.assertEqual(cmd[:2], ("FT.CREATE", "sc_idx"))
        for tok in ("HNSW", "COSINE", "FLOAT32", "64", "PREFIX"):
            self.assertIn(tok, cmd)

    def test_put_sets_ttl_and_exact_repeat_has_similarity_one(self):
        c = cache.FtSearchCache(self.r, self.e, ttl=120); c.create_index()
        k = c.put("Who can read the ledger?", "finance", "ledger")
        self.assertEqual(self.r.ttl[k], 120)
        hit = c.lookup("Who can read the ledger?")
        self.assertAlmostEqual(hit["similarity"], 1.0, places=5)
        self.assertEqual((hit["answer"], hit["intent"]), ("finance", "ledger"))

    def test_empty_cache_lookup_is_none(self):
        c = cache.FtSearchCache(self.r, self.e); self.assertIsNone(c.lookup("x"))

    def test_vector_set_arm_round_trip_and_labelled_beta(self):
        c = cache.VectorSetCache(self.r, self.e); c.put("what is a trap probe?", "a test", "probe")
        hit = c.lookup("what is a trap probe?")
        self.assertEqual(hit["intent"], "probe"); self.assertIn("beta", c.arm)

    def test_http_embedder_checks_dim_and_normalizes(self):
        import io, json
        mk = lambda v: (lambda req: io.BytesIO(json.dumps({"data": [{"embedding": v}]}).encode()))
        self.assertAlmostEqual(sum(x * x for x in embed.HttpEmbedder("http://x/v1/embeddings", "m", 2, opener=mk([3.0, 4.0])).embed("a")), 1.0)
        with self.assertRaises(ValueError):
            embed.HttpEmbedder("http://x/v1/embeddings", "m", 3, opener=mk([1.0, 2.0])).embed("a")


class Eval(unittest.TestCase):
    def test_hit_false_hit_and_savings_accounting(self):
        rows = [{"q": "a2", "intent": "A", "sim": 0.95, "cached_intent": "A", "lookup_ms": 1.0},
                {"q": "a3", "intent": "A", "sim": 0.82, "cached_intent": "A", "lookup_ms": 2.0},
                {"q": "b2", "intent": "B", "sim": 0.91, "cached_intent": "A", "lookup_ms": 1.0},   # wrong intent
                {"q": "n1", "intent": None, "sim": 0.88, "cached_intent": "B", "lookup_ms": 1.0},  # negative that hit
                {"q": "n2", "intent": None, "sim": None, "cached_intent": None, "lookup_ms": 1.0}]
        cost = {"A": {"tokens": 100, "seconds": 10.0}, "B": {"tokens": 50, "seconds": 5.0}}
        r = evalrun.at_threshold(rows, cost, 0.90)
        self.assertEqual((r["hits"], r["correct_hits"], r["false_hits"]), (2, 1, 1))
        self.assertEqual((r["tokens_saved"], r["gpu_seconds_saved"]), (100, 10.0))
        self.assertAlmostEqual(r["hit_rate"], 1 / 3)
        r2 = evalrun.at_threshold(rows, cost, 0.80)
        self.assertEqual((r2["hits"], r2["correct_hits"], r2["false_hits"]), (4, 2, 2))
        self.assertEqual(len(evalrun.sweep(rows, cost)), 4)

    def test_collect_warms_first_phrasing_and_probes_rest(self):
        r = FakeRedis(); c = cache.FtSearchCache(r, embed.HashEmbedder(64)); c.create_index()
        intents = {"A": ["how long is revoke", "how long is revoke"], "B": ["what is a probe", "what is a probe"]}
        calls = []
        rows, cost = evalrun.collect(c, intents, [("unrelated zebra", "n")], lambda q: calls.append(q) or {"answer": "x", "tokens": 7, "seconds": 1.0}, lambda: 0.0)
        self.assertEqual(len(calls), 2); self.assertEqual(len(rows), 3)
        self.assertEqual([x["intent"] for x in rows][:2], ["A", "B"])
        self.assertAlmostEqual(rows[0]["sim"], 1.0, places=5)


class Workload(unittest.TestCase):
    def test_paraphrase_set_shape_and_uniqueness(self):
        import json
        from pathlib import Path
        d = json.loads((Path(__file__).resolve().parent.parent / "workload" / "paraphrases.json").read_text())
        self.assertEqual(len(d["intents"]), 60)
        self.assertTrue(all(len(i["questions"]) == 5 and all(q.endswith("?") for q in i["questions"]) for i in d["intents"]))
        allq = [q.lower() for i in d["intents"] for q in i["questions"]]
        self.assertEqual(len(allq), 300); self.assertEqual(len(set(allq)), 300)
        self.assertEqual(len({i["intent"] for i in d["intents"]}), 60)
        self.assertEqual(d["status"], "frozen")
        negs = [n["q"] for n in d["negatives"]]
        self.assertEqual(len(negs), 20); self.assertEqual(len(set(negs)), 20)
        self.assertTrue(all(q.endswith("?") for q in negs))
        self.assertFalse(set(negs) & set(allq))
        self.assertEqual(sum(1 for n in d["negatives"] if n["kind"] == "ood"), 10)
        self.assertEqual(sum(1 for n in d["negatives"] if n["kind"] == "near-miss"), 10)


try:
    import redis  # noqa
    HAVE = True
except Exception:
    HAVE = False


@unittest.skipUnless(HAVE, "G19: needs the pinned redis-py (run on the granted host)")
class RealLibraryConstruction(unittest.TestCase):
    def test_redis_client_constructs_lazily(self):
        import redis
        c = redis.Redis(host="127.0.0.1", port=1)
        self.assertTrue(hasattr(c, "execute_command"))


if __name__ == "__main__":
    unittest.main()
