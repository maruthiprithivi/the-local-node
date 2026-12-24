"""BL-0211 driver, runs INSIDE the bwrap sandbox against the live Loom v1.3.0 stack.
  python -m ctxlayer.loom_code_run retrieval --out /out/code   where-is file@5 / unit@5, tokens, latency: Loom legs vs ripgrep, plus code.ask
  python -m ctxlayer.loom_code_run stale     --out /out/code   60 memories: rename/signature/delete/body changes, noop and bystander controls
Origin: driver written by the 09:09-10:23 SGT Backlog pull run; merged 30 Nov with code_eval/ (one question set, one ripgrep
baseline, one change harness; the pull run's own copies were removed).
Rows are appended one per item and flushed (resume-safe, G23); the summaries are recomputed from the rows. Public corpus only (the pinned
the-local-node clone seeded by backends/loom/fetch.sh); no network, no key."""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

EVAL = Path(__file__).resolve().parent.parent / "backends/loom/code_eval"
sys.path.insert(0, str(EVAL))
from . import loom_code as lc  # noqa: E402
import change_harness as chh  # noqa: E402
import rg_baseline as rb  # noqa: E402
import stale_plan as sp  # noqa: E402

PINNED = "e152661c671ec14acfde55af37f1a7a0b9f7b2f5"
REMOTE = os.environ.get("LOOM_BL0211_REMOTE", "/state/remote/the-local-node.git")
KIT_Q = Path(os.environ.get("LOOM_BL0211_QUESTIONS", EVAL / "questions.jsonl"))
RG = os.environ.get("LOOM_BL0211_RG", "rg")
if os.path.dirname(RG):
    os.environ["PATH"] = os.path.dirname(RG) + os.pathsep + os.environ.get("PATH", "")


def git(*a, cwd=None, check=True):
    r = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(a)}: {r.stderr[:300]}")
    return r.stdout.strip()


def append(path, row):
    with open(path, "a") as f:
        f.write(json.dumps(row) + "\n"); f.flush(); os.fsync(f.fileno())


def done_ids(path, key):
    if not Path(path).exists():
        return set()
    out = set()
    for line in open(path):
        try:
            out.add(json.loads(line)[key])
        except (ValueError, KeyError):
            pass
    return out


def wait_ready(c, timeout=900):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            r = c.call("code.repos", {})["repos"][0]
            if r.get("searchable") and r["counts"]["code_chunks"] > 0 and r.get("embedding_coverage", 0) >= 0.95:
                return r
        except lc.LoomCodeError:
            pass
        time.sleep(5)
    raise SystemExit("code index never became searchable")


def units(resp, key="results"):
    """[(path, start_line, end_line)] in rank order from a code.search response (or code.ask citations)."""
    return [(u.get("path"), u.get("start_line"), u.get("end_line")) for u in (resp.get(key) or [])]


def unit_hit(us, q, k=5):
    """unit@k: a top-k unit in the gold file whose line span overlaps the gold function."""
    return any(p == q["gold_path"] and s is not None and s <= q["gold_end"] and e >= q["gold_start"] for p, s, e in us[:k])


def file_hit(paths, q, k=5):
    return q["gold_path"] in paths[:k]


def questions():
    qs = [json.loads(l) for l in open(KIT_Q)]
    return qs


# ------------------------------------------------------------------ retrieval
LOOM_ARMS = {  # label -> code.search body extras. Headline = hybrid with rerank none (fixed in PLAN.md before any run).
    "loom_hybrid_rerank_none": {"legs": "hybrid", "rerank": "none", "expand": False},
    "loom_lexical_only": {"legs": "lexical", "rerank": "none", "expand": False},
    "loom_vector_only": {"legs": "vector", "rerank": "none", "expand": False},
    "loom_deployment_default": {},                      # whatever the shipped defaults do (rerank/expand included), labelled as such
}


def retrieval(args):
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    c = lc.Client(namespace=args.namespace); tok = lc.Tokenizer()
    repo = wait_ready(c)
    qs = questions()
    ck = Path("/state/ckout_pinned")
    if not ck.exists():
        git("clone", "-q", REMOTE, str(ck)); git("checkout", "-q", PINNED, cwd=ck)
    assert git("rev-parse", "HEAD", cwd=ck) == PINNED
    path = out / "retrieval.jsonl"
    seen = done_ids(path, "key")
    for _ in range(3):                                   # warm the embedder and the caches; not scored
        c.call("code.search", {"query": "warmup where is the parser", "top_k": 5, "agent": "*"})
    for q in qs:
        base = {"id": q["id"], "set": q["set"], "tier": q["tier"], "question": q["question"], "gold_path": q["gold_path"]}
        for arm, extra in LOOM_ARMS.items():
            key = f"{q['id']}:{arm}"
            if key in seen:
                continue
            body = {"query": q["question"], "top_k": 5, "agent": "*", "include_lessons": False, "fresh": True, **extra}
            resp, secs = c.timed("code.search", body)
            us = units(resp)
            append(path, {**base, "key": key, "arm": arm, "units": us, "file5": file_hit([u[0] for u in us], q), "unit5": unit_hit(us, q),
                          "latency_s": secs, "prompt_tokens": tok.count(lc.search_text(resp)), "tokens_returned_by_loom": resp.get("tokens_returned"),
                          "route": resp.get("route"), "abstain": resp.get("abstain"), "n_results": len(us), "ram": lc.rss_by_process()})
        for arm, code_only in (("ripgrep_all_text_files", False), ("ripgrep_code_files_only", True)):
            key = f"{q['id']}:{arm}"
            if key in seen:
                continue
            t0 = time.perf_counter()
            a = rb.answer(ck, q["question"], k=5, code_only=code_only)
            secs = time.perf_counter() - t0
            paths = [d["path"] for d in a["top"]]
            append(path, {**base, "key": key, "arm": arm, "units": None, "file5": file_hit(paths, q), "unit5": None, "paths": paths,
                          "latency_s": secs, "prompt_tokens": tok.count(a["context"]), "prompt_tokens_capped_10k_chars": tok.count(a["context"][:10000]),
                          "tokens_chars_div4": a["tokens_uncapped"], "terms": a["terms"]})
    summarize_retrieval(path, out / "retrieval_summary.json", tok.kind, repo)


def summarize_retrieval(path, dest, tok_kind, repo=None):
    rows = [json.loads(l) for l in open(path)]
    S = {"tokenizer": tok_kind, "n_questions": len({r["id"] for r in rows}), "corpus_commit": PINNED, "arms": {}, "by_tier": {}, "by_set": {}}

    def block(rs):
        n = len(rs); k = sum(r["file5"] for r in rs)
        d = {"n": n, "file_at_5": k, "file_at_5_rate": round(k / n, 3), "file_wilson95": lc.wilson(k, n),
             "latency": lc.latency_summary([r["latency_s"] for r in rs]),
             "prompt_tokens_median": sorted(r["prompt_tokens"] for r in rs)[n // 2],
             "prompt_tokens_mean": round(sum(r["prompt_tokens"] for r in rs) / n, 1), "prompt_tokens_p95": lc.pct([r["prompt_tokens"] for r in rs], 95)}
        if rs[0].get("unit5") is not None:
            u = sum(r["unit5"] for r in rs)
            d.update(unit_at_5=u, unit_at_5_rate=round(u / n, 3), unit_wilson95=lc.wilson(u, n))
        if "prompt_tokens_capped_10k_chars" in rs[0]:
            d["prompt_tokens_capped_10k_chars_median"] = sorted(r["prompt_tokens_capped_10k_chars"] for r in rs)[n // 2]
        return d
    for arm in sorted({r["arm"] for r in rows}):
        rs = [r for r in rows if r["arm"] == arm]
        S["arms"][arm] = block(rs)
        for t in ("named", "partial", "paraphrase"):
            rt = [r for r in rs if r["tier"] == t]
            if rt:
                S["by_tier"].setdefault(arm, {})[t] = {"n": len(rt), "file_at_5": sum(r["file5"] for r in rt),
                                                       **({"unit_at_5": sum(r["unit5"] for r in rt)} if rt[0].get("unit5") is not None else {})}
        for s in ("A", "B"):
            rsb = [r for r in rs if r["set"] == s]
            if rsb:
                S["by_set"].setdefault(arm, {})[s] = {"n": len(rsb), "file_at_5": sum(r["file5"] for r in rsb)}
    ram = [r["ram"]["total_mib"] for r in rows if r.get("ram")]
    S["stack_ram_mib"] = {"max_during_queries": max(ram) if ram else None, "last": ram[-1] if ram else None,
                          "by_name_last": next((r["ram"]["by_name_mib"] for r in reversed(rows) if r.get("ram")), None)}
    if repo:
        S["index_counts"] = repo.get("counts")
    json.dump(S, open(dest, "w"), indent=1)
    print(json.dumps(S, indent=1))


def ask(args):
    """Separate, smaller arm: code.ask (LLM synthesis on the local 3B CPU model). Scored on its citations only, never on the answer text."""
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    c = lc.Client(namespace=args.namespace); wait_ready(c)
    path = out / "ask.jsonl"; seen = done_ids(path, "id")
    for q in [x for x in questions() if x["set"] == "A"][: args.limit or None]:        # --limit is for dev smoke runs only
        if q["id"] in seen:
            continue
        try:
            resp, secs = c.timed("code.ask", {"question": q["question"], "agent": "*"})
        except lc.LoomCodeError as e:
            append(path, {"id": q["id"], "tier": q["tier"], "error": str(e)[:300]}); continue      # error rows stay visible, never scored 0
        us = units(resp, "citations")
        append(path, {"id": q["id"], "tier": q["tier"], "question": q["question"], "gold_path": q["gold_path"], "latency_s": secs,
                      "citations": us, "file5": file_hit([u[0] for u in us], q), "unit5": unit_hit(us, q), "n_citations": len(us),
                      "abstain": resp.get("abstain"), "coverage": resp.get("coverage"), "cache": resp.get("cache"),
                      "context_tokens": resp.get("context_tokens"), "answer_chars": len(resp.get("answer") or "")})
    rows = [json.loads(l) for l in open(path)]
    ok = [r for r in rows if "error" not in r]
    S = {"n_questions": len(rows), "n_error_rows": len(rows) - len(ok), "n_scored": len(ok),
         "file_at_5": sum(r["file5"] for r in ok), "unit_at_5": sum(r["unit5"] for r in ok),
         "abstained": sum(1 for r in ok if r["abstain"]), "latency": lc.latency_summary([r["latency_s"] for r in ok]),
         "no_citations": sum(1 for r in ok if not r["n_citations"]),
         "note": "scored on the citations code.ask returns; the free-text answer is not graded"}
    json.dump(S, open(out / "ask_summary.json", "w"), indent=1); print(json.dumps(S, indent=1))


# ------------------------------------------------------------------ G5 token-cap probe and G17 isolation smoke
WIRE = "/state/logs/llm_wire.jsonl"
PROBE_FACTS = ("The nightly backup runs at 02:15 and keeps seven copies.",
               "We moved the billing service from Postgres to ClickHouse in March because reports were too slow.",
               "Priya owns the on-call rota; Sam covers when Priya is away, and Lee is the escalation contact.",
               "The staging cluster has 12 nodes; production has 48 nodes and a separate canary pool of 4.")
PROBE_ASKS = (("single fact", "When does the nightly backup run?"),
              ("multi fact synthesis", "Who is on call, who covers, and who is the escalation contact?"),
              ("numeric aggregate", "How many nodes do staging and production have in total, not counting the canary pool?"),
              ("unanswerable", "What colour is the office kettle?"))


def wire_rows(n0=0):
    return [json.loads(l) for l in open(WIRE)][n0:] if os.path.exists(WIRE) else []


def probe(args):
    """G5: one pass over EVERY item type this run sends to the LLM (code.ask x tiers, memory.ask x kinds, 12 items), judged by the rule fixed in PLAN.md
    before launch. GO needs: no completion at its max_tokens cap or with finish_reason=length, 12/12 items answered without error, p95 latency <= 120 s."""
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    c = lc.Client(namespace=args.namespace); wait_ready(c)
    n0 = len(wire_rows()); items = []
    by_tier = {}
    for q in [x for x in questions() if x["set"] == "B"]:     # set B on purpose: code.ask caches by question, and the scored ask arm uses set A (first run: 8/30 A rows were probe cache hits)
        by_tier.setdefault(q["tier"], []).append(q)
    for tier, n in (("named", 3), ("partial", 3), ("paraphrase", 2)):
        for q in by_tier[tier][:n]:
            items.append(("code.ask/" + tier, "code.ask", {"question": q["question"], "agent": "*"}, c))
    pc = lc.Client(namespace="probe-g5")
    for i, f in enumerate(PROBE_FACTS):
        pc.call("memory.set", {"agent": "t", "user_id": "-", "memory_key": f"f{i}", "value": f, "memory_type": "semantic", "sensitivity": "low"})
    for kind, qtxt in PROBE_ASKS:
        items.append(("memory.ask/" + kind, "memory.ask", {"agent": "*", "query": qtxt, "llm_cache": False, "precedents": False, "reinforce": False}, pc))
    rows = []
    for label, op, body, cl in items:
        k0 = len(wire_rows())
        try:
            resp, secs = cl.timed(op, body); err = None
        except lc.LoomCodeError as e:
            resp, secs, err = {}, None, str(e)[:300]
        w = wire_rows(k0)
        rows.append({"item": label, "op": op, "error": err, "latency_s": secs, "answer_chars": len(resp.get("answer") or ""), "abstain": resp.get("abstain"),
                     "llm_calls": [{k: r.get(k) for k in ("max_tokens", "completion_tokens", "prompt_tokens", "finish_reason", "latency_s")} for r in w]})
    allcalls = [x for r in rows for x in r["llm_calls"]]
    capped = [x for x in allcalls if x.get("finish_reason") == "length" or (x.get("max_tokens") and (x.get("completion_tokens") or 0) >= x["max_tokens"])]
    lat = [r["latency_s"] for r in rows if r["latency_s"] is not None]
    S = {"items": len(rows), "item_types": sorted({r["item"] for r in rows}), "errors": sum(1 for r in rows if r["error"]), "llm_calls": len(allcalls),
         "capped_calls": len(capped), "max_tokens_seen": sorted({x["max_tokens"] for x in allcalls if x.get("max_tokens")}),
         "completion_tokens_max": max((x.get("completion_tokens") or 0) for x in allcalls) if allcalls else None,
         "latency_p95_s": lc.pct(lat, 95) if lat else None, "rule": "GO iff capped_calls==0 and errors==0 and latency_p95_s<=120 and llm_calls>0 (PLAN.md G5)"}
    S["go"] = bool(S["llm_calls"] and not capped and not S["errors"] and lat and S["latency_p95_s"] <= 120)
    json.dump({"summary": S, "rows": rows}, open(out / "g5_probe.json", "w"), indent=1); print(json.dumps(S, indent=1))
    if not S["go"]:
        raise SystemExit("G5 probe NO-GO: see g5_probe.json")


def isolation(args):
    """G17: namespace per item + a 2-item isolation smoke. Item A is written to namespace iso-a, item B to iso-b; each namespace must find its own
    item and NOT the other's (memory.search by exact content). Namespace mode only; identity-based permission is not enforceable in single-user mode."""
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    A, B = lc.Client(namespace="iso-a"), lc.Client(namespace="iso-b")
    facts = {"a": ("alpha", "The zebra crossing code is amaranth-77."), "b": ("beta", "The giraffe feeding code is burgundy-31.")}
    for cl, (k, (key, v)) in ((A, ("a", facts["a"])), (B, ("b", facts["b"]))):
        cl.call("memory.set", {"agent": "t", "user_id": "-", "memory_key": key, "value": v, "memory_type": "semantic", "sensitivity": "low"})
    time.sleep(3)

    def keys(cl, q):
        r = cl.call("memory.search", {"agent": "*", "query": q, "limit": 10, "auto_touch": False})
        return sorted({h.get("memory_key") or h.get("key") for h in (r.get("results") or r.get("hits") or r.get("memories") or [])})
    res = {"a_sees": keys(A, "zebra crossing code amaranth"), "a_asks_b": keys(A, "giraffe feeding code burgundy"),
           "b_sees": keys(B, "giraffe feeding code burgundy"), "b_asks_a": keys(B, "zebra crossing code amaranth")}
    res["pass"] = (res["a_sees"] == ["alpha"] and set(res["a_asks_b"]) <= {"alpha"}
                   and res["b_sees"] == ["beta"] and set(res["b_asks_a"]) <= {"beta"})
    encoded = json.dumps(res, indent=1)
    (out / "g17_isolation.json").write_text(encoded)
    print(encoded)
    if not res["pass"]:
        raise SystemExit("G17 isolation smoke FAILED")


# ------------------------------------------------------------------ stale memory
def probe_caught_up(c, ch, before_hash):
    """Has Loom's index seen this change? Kind-specific read of code.symbol (never of the memory under test)."""
    kind, name = ch["kind"], ch["name"]
    flags = dict(include_history=False, include_examples=False, include_lessons=False)
    sym = lambda n, body=True: c.call("code.symbol", {"name": n, "include_body": body, **flags}).get("definitions") or []
    if kind == "rename":
        return bool(sym(name + "_v2", False))
    if kind == "bystander":
        d = [x for x in sym(ch["edited_name"]) if x.get("path") == ch["path"]]     # same file only: other defs of a common name must not count
        return bool(d) and "_touched = 1" in (d[0].get("body") or "")
    d = sym(name)
    if kind == "delete":
        return not d
    if not d:
        return False
    if kind == "signature":
        return "strict_mode" in (d[0].get("signature") or "") or "strict_mode=False" in (d[0].get("body") or "")
    if kind == "body":
        return d[0].get("body_hash") != before_hash
    if kind == "noop":
        return "# reviewed" in (d[0].get("body") or "")
    return False


def get_state(c, key):
    r = c.call("memory.get", {"agent": "*", "user_id": "-", "memory_key": key})
    return lc.link_state(r) + (r.get("status"),)


def in_default_search(c, key, text):
    r = c.call("memory.search", {"agent": "*", "query": text, "limit": 10, "auto_touch": False})
    hits = r.get("results") or r.get("hits") or r.get("memories") or []
    return any((h.get("memory_key") or h.get("key")) == key for h in hits)


def stale(args):
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    c = lc.Client(namespace=args.namespace)
    wait_ready(c)
    work = Path("/state/work")
    if not work.exists():
        git("clone", "-q", REMOTE, str(work))
    git("checkout", "-q", "main", cwd=work)
    start_sha = git("rev-parse", "HEAD", cwd=work)
    path = out / "stale.jsonl"
    if done_ids(path, "name"):
        raise SystemExit("stale.jsonl already has rows; the stale phase mutates the remote and is not resumable: use a fresh state dir")
    exclude = {(q["gold_path"], q["gold_symbol"]) for q in questions()}          # never edit a where-is gold function
    def indexed(c):   # the target must exist in Loom's code index at that path, otherwise a change to it is unobservable (excluded files)
        d = c_.call("code.symbol", {"name": c["name"], "include_body": False, "include_history": False, "include_examples": False,
                                    "include_lessons": False}).get("definitions") or []
        return any(x.get("path") == c["path"] for x in d)
    c_ = c
    for per_path in (3, 4, 5):                      # widen the per-file cap only if the indexed pool is too small; the cap used is recorded
        try:
            plan, replaced = sp.build_plan(work, args.per_kind, exclude, per_path=per_path, accept=indexed); break
        except RuntimeError:
            if per_path == 5:
                raise
    json.dump({"start_sha": start_sha, "per_path_used": per_path, "plan": plan, "replaced_before_run": replaced}, open(out / "stale_plan.json", "w"), indent=1)
    avoid = frozenset(p["name"] for p in plan)
    # 1. save every memory, then wait for the link pass to bind them
    mem = {}
    for i, ch in enumerate(plan):
        key = f"bl0211/{ch['name']}"
        text = lc.memory_text(ch["name"], lc.WHY[i % len(lc.WHY)])
        c.call("memory.set", {"agent": "builder", "user_id": "-", "memory_key": key, "value": text, "memory_type": "semantic", "sensitivity": "low"})
        mem[ch["name"]] = (key, text)
    t0 = time.time(); states = {}
    while time.time() - t0 < args.link_timeout:
        states = {n: get_state(c, k)[0] for n, (k, _) in mem.items()}
        if all(s == "fresh" for s in states.values()):
            break
        time.sleep(10)
    link_wait = time.time() - t0
    before_hash = {}
    for ch in plan:
        d = c.call("code.symbol", {"name": ch["name"], "include_body": False, "include_history": False, "include_examples": False,
                                   "include_lessons": False}).get("definitions") or []
        before_hash[ch["name"]] = d[0].get("body_hash") if d else None
        ch["linked_fresh_before"] = states.get(ch["name"]) == "fresh"
    # 2. one commit per change, pushed to the local remote the worker mirrors
    for i, ch in enumerate(plan):
        try:
            res = sp.apply_edit(work, ch["kind"], ch, avoid)
        except (ValueError, OSError) as e:
            git("checkout", "--", ".", cwd=work)
            append(path, {**ch, "error": f"edit did not apply: {e}"}); continue
        sha = chh.commit_change(work, f"bl0211 {i:02d} {ch['kind']} {ch['name']}")
        git("push", "-q", REMOTE, "main", cwd=work)
        probe = {**ch, **{k: v for k, v in res.items() if k == "edited_name"}}
        t_push = time.time(); caught = None; state = ("fresh", [], "active"); flag_s = None
        while time.time() - t_push < args.index_timeout:
            if caught is None and probe_caught_up(c, probe, before_hash[ch["name"]]):
                caught = time.time() - t_push
            if caught is not None:
                state = get_state(c, mem[ch["name"]][0])
                if state[0] not in ("fresh", "none"):          # `none` = the memory never linked: not a flag, counted as `not linked`
                    flag_s = time.time() - t_push; break
                if time.time() - t_push - caught > args.settle_s:
                    break
            time.sleep(4)
        if caught is None:
            append(path, {**ch, "error": "index never caught up before timeout", "commit": sha}); continue
        if flag_s is None:
            state = get_state(c, mem[ch["name"]][0])
        key, text_m = mem[ch["name"]]
        append(path, {**ch, "commit": sha, "expected_flag": sp.EXPECT_FLAG[ch["kind"]], "detail": res.get("detail"), "state_before": states.get(ch["name"]),
                      "state_after": state[0], "memory_status_after": state[2], "links_after": state[1], "index_caught_up_s": round(caught, 1),
                      "flag_s": round(flag_s, 1) if flag_s else None, "in_default_search_after": in_default_search(c, key, text_m),
                      "ram": lc.rss_by_process()})
    summarize_stale(path, out / "stale_summary.json", link_wait)


def summarize_stale(path, dest, link_wait=None):
    rows = [json.loads(l) for l in open(path)]
    ok = [r for r in rows if "state_after" in r and r.get("linked_fresh_before")]
    errs = [r for r in rows if "error" in r]
    unlinked = [r for r in rows if "state_after" in r and not r.get("linked_fresh_before")]
    S = {"n_rows": len(rows), "n_scored": len(ok), "n_error_rows": len(errs), "n_never_linked_before_change": len(unlinked),
         "error_rows": [{k: r.get(k) for k in ("kind", "name", "error")} for r in errs],
         "never_linked": [{k: r.get(k) for k in ("kind", "name", "state_before", "state_after")} for r in unlinked],
         "link_wait_s": link_wait, **lc.classify(ok)}
    fl = [r["flag_s"] for r in ok if r.get("flag_s")]
    S["time_to_flag"] = lc.latency_summary(fl)
    S["hidden_from_default_search"] = {k: sum(1 for r in ok if r["kind"] == k and not r["in_default_search_after"]) for k in sp.KINDS}
    json.dump(S, open(dest, "w"), indent=1)
    print(json.dumps(S, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="loom_code_run")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n, fn in (("retrieval", retrieval), ("ask", ask), ("probe", probe), ("isolation", isolation), ("stale", stale)):
        p = sub.add_parser(n); p.add_argument("--out", default="/out/code"); p.add_argument("--namespace", default="code-tln"); p.set_defaults(fn=fn)
        if n == "ask":
            p.add_argument("--limit", type=int, default=0)
        if n == "stale":
            p.add_argument("--per-kind", type=int, default=10); p.add_argument("--link-timeout", type=int, default=300)
            p.add_argument("--index-timeout", type=int, default=240); p.add_argument("--settle-s", type=int, default=40)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
