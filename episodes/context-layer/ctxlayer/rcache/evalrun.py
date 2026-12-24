"""Cache evaluation core. Protocol (spec.md is the frozen protocol; this is the mechanism):

1. Warm: for each intent, the first phrasing is answered by the model (a miss) and stored.
2. Probe: every other phrasing of every intent, plus `negatives` (questions whose intent is NOT in the cache), is looked up once.
   With the nearest neighbour's similarity s and threshold t: hit iff s >= t. A hit is CORRECT iff the cached intent == the probe's intent,
   FALSE iff not (for a negative probe every hit is false). Similarity is computed once per probe; thresholds are applied afterwards, so every
   threshold sees the same neighbours.
3. Saved work: tokens and GPU-seconds are the recorded model cost of the warm calls that a hit avoids (model_cost[intent]).
"""
import statistics


def collect(cache, intents, negatives, model_answer, clock):
    """intents: {intent: [phrasings]}; negatives: [(text, label)]. model_answer(q) -> dict(answer, tokens, seconds)."""
    cost, probes = {}, []
    for intent, qs in intents.items():
        t0 = clock(); m = model_answer(qs[0]); dt = clock() - t0
        cost[intent] = {"tokens": m.get("tokens", 0), "seconds": m.get("seconds", dt)}
        cache.put(qs[0], m["answer"], intent)
    for intent, qs in intents.items():
        for q in qs[1:]:
            probes.append((q, intent))
    probes += [(q, None) for q, _ in negatives]
    rows = []
    for q, intent in probes:
        t0 = clock(); res = cache.lookup(q); ms = (clock() - t0) * 1000
        rows.append({"q": q, "intent": intent, "sim": None if res is None else res["similarity"],
                     "cached_intent": None if res is None else res["intent"], "lookup_ms": ms})
    return rows, cost


def at_threshold(rows, cost, t):
    hits = [r for r in rows if r["sim"] is not None and r["sim"] >= t]
    correct = [r for r in hits if r["intent"] is not None and r["cached_intent"] == r["intent"]]
    false = [r for r in hits if r not in correct]
    saved = [cost[r["cached_intent"]] for r in correct]
    pos = [r for r in rows if r["intent"] is not None]
    return {"threshold": t, "probes": len(rows), "positives": len(pos), "hits": len(hits), "correct_hits": len(correct), "false_hits": len(false),
            "hit_rate": len(correct) / len(pos) if pos else None,                       # of paraphrases that should hit, how many did
            "false_hit_rate": len(false) / len(rows) if rows else None,               # of all probes, how many got a wrong cached answer
            "false_share_of_hits": len(false) / len(hits) if hits else 0.0,
            "tokens_saved": sum(c["tokens"] for c in saved), "gpu_seconds_saved": sum(c["seconds"] for c in saved),
            "hit_ms_p50": _med([r["lookup_ms"] for r in hits]), "miss_ms_p50": _med([r["lookup_ms"] for r in rows if r not in hits])}


def _med(xs):
    return statistics.median(xs) if xs else None


def sweep(rows, cost, thresholds=(0.80, 0.85, 0.90, 0.95)):
    return [at_threshold(rows, cost, t) for t in thresholds]
