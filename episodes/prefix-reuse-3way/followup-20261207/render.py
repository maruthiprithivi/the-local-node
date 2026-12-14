#!/usr/bin/env python3
"""Turn workload.jsonl into concrete model calls: render each call with the model's own chat template, count
tokens, and compute for each call the longest token prefix it shares with any earlier call in the same pass
(the "oracle" reuse an ideal infinite cache could achieve). Also builds the seeded per-pass schedule.
"""
import argparse, hashlib, json, os, random, sys
from fu_common import load_tokenizer


def load_workload(path):
    rows = [json.loads(l) for l in open(path)]
    assert rows[0]["type"] == "meta"
    return rows[0], [r for r in rows[1:] if r["type"] == "unit"]


def _asst_tool(step):
    return {"role": "assistant", "content": step["assistant_text"],
            "tool_calls": [{"type": "function", "function": {"name": step["tool"], "arguments": step["arguments"]}}]}


def calls_for_unit(meta, units_by_session, session, idx):
    """All model calls (in order) issued while the developer works through unit `idx` of `session`."""
    hist = [{"role": "system", "content": meta["system"]}]
    for u in units_by_session[session][:idx]:
        hist.append({"role": "user", "content": u["user"]})
        for st in u["steps"]:
            hist += [_asst_tool(st), {"role": "tool", "content": st["result"]}]
        hist.append({"role": "assistant", "content": u["final"]})
    u = units_by_session[session][idx]
    cur = hist + [{"role": "user", "content": u["user"]}]
    calls = []
    for k in range(len(u["steps"]) + 1):
        calls.append({"session": session, "turn": idx + 1, "step": k,
                      "kind": "tool-step" if k < len(u["steps"]) else "final", "messages": list(cur)})
        if k < len(u["steps"]):
            cur += [_asst_tool(u["steps"][k]), {"role": "tool", "content": u["steps"][k]["result"]}]
    return calls


def schedule(units, seed, passno, idle_after_fraction=0.5):
    """Seeded interleave of (session, unit-index). Per-session order is preserved. One idle event is inserted."""
    by = {}
    for u in units:
        by.setdefault(u["session"], []).append(u)
    bag = [s for s, us in sorted(by.items()) for _ in us]
    random.Random(seed * 10 + passno).shuffle(bag)
    nxt = {s: 0 for s in by}
    order = []
    for s in bag:
        order.append(("unit", s, nxt[s])); nxt[s] += 1
    pos = max(1, int(len(order) * idle_after_fraction))
    order.insert(pos, ("idle", None, None))
    return order


def lcp(a, b):
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


def expand_pass(meta, units, tok, seed, passno):
    by = {}
    for u in units:
        by.setdefault(u["session"], []).append(u)
    reqs, seen_ids, after_idle = [], [], False
    seq = 0
    for kind, s, i in schedule(units, seed, passno, meta["idle_after_fraction"]):
        if kind == "idle":
            reqs.append({"type": "idle", "seconds": meta["idle_seconds"]})
            after_idle = True
            continue
        for c in calls_for_unit(meta, by, s, i):
            text = tok.render(c["messages"], tools=meta["tools"], enable_thinking=meta["enable_thinking"])
            ids = tok.encode(text)
            oracle = max((lcp(ids, p) for p in seen_ids), default=0)
            oracle = min(oracle, len(ids) - 1)  # an engine always recomputes at least the last token
            reqs.append({"type": "req", "id": "p%d-%03d" % (passno, seq), "session": s, "turn": c["turn"], "step": c["step"],
                         "kind": c["kind"], "prompt": text, "n_tokens": len(ids), "oracle_tokens": oracle,
                         "after_idle": after_idle, "first_in_pass": seq == 0,
                         "prompt_sha256": hashlib.sha256(text.encode()).hexdigest()})
            seen_ids.append(ids)
            seq += 1
            after_idle = False
    return reqs


def control_ids(reqs, every, seed, passno):
    """Deterministic sample of request ids that get a salted cold-control replay at the end of the pass."""
    ids = [r["id"] for r in reqs if r["type"] == "req"]
    off = random.Random(seed * 100 + passno).randrange(every)
    return [x for i, x in enumerate(ids) if i % every == off]


def salted(prompt, seed, passno, rid):
    salt = hashlib.sha256(("%d-%d-%s" % (seed, passno, rid)).encode()).hexdigest()[:12]
    return "[salt %s]\n%s" % (salt, prompt)


def render_hash(meta, units, tok, seed, passes):
    h = hashlib.sha256()
    for p in range(1, passes + 1):
        for r in expand_pass(meta, units, tok, seed, p):
            h.update((r.get("prompt_sha256") or ("idle%d" % r["seconds"])).encode())
    return h.hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workload", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "workload.jsonl"))
    ap.add_argument("--tokenizer", default="/models")
    ap.add_argument("--passes", type=int, default=3)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--expect-hash", default=None, help="fail (exit 5) if the rendered-prompt hash differs")
    ap.add_argument("--index-out")
    a = ap.parse_args(argv)
    meta, units = load_workload(a.workload)
    seed = a.seed if a.seed is not None else meta["seed"]
    tok = load_tokenizer(a.tokenizer)
    idx, h = [], hashlib.sha256()
    for p in range(1, a.passes + 1):
        for r in expand_pass(meta, units, tok, seed, p):
            if r["type"] == "req":
                idx.append({k: r[k] for k in ("id", "session", "turn", "step", "kind", "n_tokens", "oracle_tokens", "after_idle", "prompt_sha256")})
                h.update(r["prompt_sha256"].encode())
            else:
                idx.append({"id": "idle", "seconds": r["seconds"]}); h.update(("idle%d" % r["seconds"]).encode())
    digest = h.hexdigest()
    ns = [r["n_tokens"] for r in idx if "n_tokens" in r]
    sysn = len(tok.encode(tok.render([{"role": "system", "content": meta["system"]}, {"role": "user", "content": "x"}],
                                      tools=meta["tools"], enable_thinking=False)))
    print(json.dumps({"tokenizer": tok.name, "seed": seed, "passes": a.passes, "requests_per_pass": len(ns) // a.passes,
                      "n_tokens_min": min(ns), "n_tokens_max": max(ns), "n_tokens_mean": sum(ns) / len(ns),
                      "shared_system_plus_tools_tokens_approx": sysn, "rendered_hash": digest}))
    if a.index_out:
        json.dump({"rendered_hash": digest, "tokenizer": tok.name, "seed": seed, "index": idx}, open(a.index_out, "w"), indent=1)
    if a.expect_hash and a.expect_hash != digest:
        print("RENDER_MISMATCH expected %s got %s" % (a.expect_hash, digest), file=sys.stderr)
        return 5
    return 0


if __name__ == "__main__":
    sys.exit(main())
