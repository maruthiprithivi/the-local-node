#!/usr/bin/env python3
"""Run 1: stock-settings prefix-reuse probe. Same protocol as BL-0031 (prefix 256/1024/4096 + 7-token suffix,
cache reset before every pair, cold request then repeated-prefix request) with two changes: more repeats
(default 10) and failures are recorded as rows instead of aborting. Output is JSONL evidence."""
import argparse, json, sys
from fu_common import Client, emit, gate, load_tokenizer, Watermark

PREFIXES = (256, 1024, 4096)
SUFFIX_A = "\nQuestion A: Reply OK."
SUFFIX_B = "\nQuestion B: Reply OK."


def cached_from(client, before, after, usage):
    """(cached_tokens, source). None means the stock server exposes no measurable cache accounting."""
    if client.engine == "vllm":
        if before and after and before.get("hits") is not None and after.get("hits") is not None:
            return after["hits"] - before["hits"], "metrics:prefix_cache_hits_total"
        if usage.get("cached_tokens") is not None:
            return usage["cached_tokens"], "usage.prompt_tokens_details"
        return None, "none-exposed"
    if usage.get("cached_tokens") is not None:
        return usage["cached_tokens"], "engine-final-event"
    return None, "none-exposed"


def make_prefix(tok, n, mock):
    if mock:
        words = " ".join(["alpha"] * n)
        return words, n
    ids = tok.encode(" alpha" * (n * 2), add_special_tokens=False)[:n]
    prefix = tok.decode(ids)
    assert len(tok.encode(prefix, add_special_tokens=False)) == n
    return prefix, n


def one(client, tok, prompt, max_tokens, expected_n):
    before = client.vllm_counters()
    res = client.stream(prompt, max_tokens)
    after = client.vllm_counters()
    cached, src = cached_from(client, before, after, res["usage"])
    q = None
    if before and after and before.get("queries") is not None and after.get("queries") is not None:
        q = after["queries"] - before["queries"]
    res.pop("final_event", None)
    res["text"] = res["text"][:200]
    res.update({"cached_tokens": cached, "cached_source": src, "vllm_query_delta": q,
                "expected_prompt_tokens": expected_n, "counters_before": before, "counters_after": after})
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", required=True, choices=["vllm", "sglang", "ollama"])
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--model", default="prefix-local")
    ap.add_argument("--repeats", type=int, default=10)
    ap.add_argument("--tokenizer", default="/models", help="HF dir, or 'mock' for off-box self-tests")
    ap.add_argument("--out", required=True)
    ap.add_argument("--stop-marker", default=None)
    ap.add_argument("--max-tokens", type=int, default=16)
    ap.add_argument("--meminfo", default="/proc/meminfo")
    a = ap.parse_args(argv)
    client = Client(a.engine, a.port, a.model)
    tok = load_tokenizer(a.tokenizer)
    mock = a.tokenizer == "mock"
    consecutive = 0
    with open(a.out, "a") as fh:
        emit(fh, {"type": "meta", "run": "run1-stock-prefix", "engine": a.engine, "repeats": a.repeats,
                  "prefixes": PREFIXES, "tokenizer": tok.name, "max_tokens": a.max_tokens,
                  "version": client.version_info()})
        for n in PREFIXES:
            prefix, _ = make_prefix(tok, n, mock)
            pa, pb = prefix + SUFFIX_A, prefix + SUFFIX_B
            na, nb = len(tok.encode(pa)), len(tok.encode(pb))
            for rep in range(a.repeats):
                try:
                    gate(a.stop_marker, a.meminfo)
                    ev, ok = client.reset()
                    emit(fh, {"type": "reset", "engine": a.engine, "prefix_tokens": n, "rep": rep,
                              "ok_transport": ok, "evidence": ev})
                    if not ok:
                        raise RuntimeError("reset transport/body rejected; no cold/warm comparison for this pair")
                    if a.engine == "ollama":
                        loaded_ctx = client.ollama_loaded_context(ev)
                        primer_ids = tok.encode("ZEBRA " * (n * 2))[:n]
                        primer = "ZEBRA " * n if mock else tok.decode(primer_ids)
                        primer += "\nQuestion P: Reply OK."
                        pr = one(client, tok, primer, a.max_tokens, None)
                        emit(fh, {"type": "primer", "engine": a.engine, "prefix_tokens": n, "rep": rep,
                                  "loaded_context": loaded_ctx, "result": pr})
                    cold = one(client, tok, pa, a.max_tokens, na)
                    warm = one(client, tok, pb, a.max_tokens, nb)
                    emit(fh, {"type": "pair", "engine": a.engine, "prefix_tokens": n, "rep": rep,
                              "query_tokens_expected": [na, nb], "cold": cold, "warm": warm})
                    consecutive = 0
                except Watermark as e:
                    emit(fh, {"type": "watermark", "engine": a.engine, "prefix_tokens": n, "rep": rep, "error": str(e)})
                    return 3
                except Exception as e:
                    emit(fh, {"type": "error", "engine": a.engine, "prefix_tokens": n, "rep": rep, "error": repr(e)})
                    consecutive += 1
                    if consecutive >= 3:
                        emit(fh, {"type": "abort", "engine": a.engine, "reason": "3 consecutive errors"})
                        return 2
        emit(fh, {"type": "end", "engine": a.engine})
    return 0


if __name__ == "__main__":
    sys.exit(main())
