"""Semantic cache. Two arms with the same interface: FtSearchCache (Hash + HNSW index via FT.SEARCH, TTL) and VectorSetCache (VADD/VSIM, beta).

Cosine similarity = 1 - COSINE distance. A lookup is a hit when the best neighbour's similarity >= threshold. `client` is a redis-py client
(or a fake with the same methods in unit tests). Keys: `{prefix}:{id}` hashes with fields q (text), a (answer), vec (FLOAT32 blob), intent."""
import struct
import time


def to_blob(vec):
    return struct.pack(f"{len(vec)}f", *vec)


class FtSearchCache:
    arm = "ft.search-hnsw"

    def __init__(self, client, embedder, prefix="sc", index="sc_idx", ttl=3600, m=16, ef_construction=200, ef_runtime=10):
        self.r, self.emb, self.prefix, self.index, self.ttl = client, embedder, prefix, index, ttl
        self.m, self.efc, self.efr = m, ef_construction, ef_runtime
        self.n = 0

    def create_index(self):
        self.r.execute_command("FT.CREATE", self.index, "ON", "HASH", "PREFIX", "1", f"{self.prefix}:", "SCHEMA",
                               "q", "TEXT", "intent", "TAG",
                               "vec", "VECTOR", "HNSW", "12", "TYPE", "FLOAT32", "DIM", str(self.emb.dim), "DISTANCE_METRIC", "COSINE",
                               "M", str(self.m), "EF_CONSTRUCTION", str(self.efc), "EF_RUNTIME", str(self.efr))

    def drop_index(self):
        self.r.execute_command("FT.DROPINDEX", self.index, "DD")

    def put(self, question, answer, intent=""):
        key = f"{self.prefix}:{self.n}"
        self.n += 1
        self.r.hset(key, mapping={"q": question, "a": answer, "intent": intent, "vec": to_blob(self.emb.embed(question))})
        if self.ttl:
            self.r.expire(key, self.ttl)
        return key

    def lookup(self, question):
        """Returns (answer, similarity, intent, key) of the nearest entry, or None when the cache is empty. Threshold is applied by the caller."""
        blob = to_blob(self.emb.embed(question))
        res = self.r.execute_command("FT.SEARCH", self.index, "*=>[KNN 1 @vec $B AS dist]", "PARAMS", "2", "B", blob,
                                     "SORTBY", "dist", "RETURN", "4", "a", "dist", "intent", "q", "DIALECT", "2")
        if not res or res[0] == 0:
            return None
        key, fields = res[1], res[2]
        f = {(fields[i].decode() if isinstance(fields[i], bytes) else fields[i]): fields[i + 1] for i in range(0, len(fields), 2)}
        dec = lambda x: x.decode() if isinstance(x, bytes) else x
        return {"answer": dec(f["a"]), "similarity": 1.0 - float(dec(f["dist"])), "intent": dec(f["intent"]), "key": dec(key), "matched_q": dec(f["q"])}


class VectorSetCache:
    """BETA arm: Redis vector sets. Labelled beta everywhere it is reported (Redis docs: may change or break)."""
    arm = "vector-set-beta"

    def __init__(self, client, embedder, setkey="sc_vs", ttl=None):
        self.r, self.emb, self.setkey, self.n = client, embedder, setkey, 0

    def create_index(self):
        pass

    def drop_index(self):
        self.r.delete(self.setkey)

    def put(self, question, answer, intent=""):
        el = f"e{self.n}"
        self.n += 1
        self.r.execute_command("VADD", self.setkey, "FP32", to_blob(self.emb.embed(question)), el)
        self.r.execute_command("VSETATTR", self.setkey, el, f'{{"a": {_js(answer)}, "intent": {_js(intent)}, "q": {_js(question)}}}')
        return el

    def lookup(self, question):
        res = self.r.execute_command("VSIM", self.setkey, "FP32", to_blob(self.emb.embed(question)), "WITHSCORES", "WITHATTRIBS", "COUNT", "1")
        if not res:
            return None
        import json
        dec = lambda x: x.decode() if isinstance(x, bytes) else x
        el, score, attr = dec(res[0]), float(dec(res[1])), json.loads(dec(res[2]))
        return {"answer": attr["a"], "similarity": score, "intent": attr["intent"], "key": el, "matched_q": attr["q"]}


def _js(s):
    import json
    return json.dumps(s)


def timed(fn, *a, clock=time.perf_counter):
    t0 = clock()
    out = fn(*a)
    return out, (clock() - t0) * 1000
