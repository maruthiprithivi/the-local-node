#!/usr/bin/env python3
"""Analyze run-1 JSONL. Never raises on bad data: every pair is kept, flagged valid/invalid with reasons.
Headline statistics use valid pairs; the invalid and missing counts print next to them."""
import argparse, json, sys
from pathlib import Path
from fu_common import median, nearest_rank

PREFIXES = (256, 1024, 4096)


def load(path):
    return [json.loads(s) for s in Path(path).read_text().splitlines() if s.startswith("{")]


def pair_check(engine, p, reset_ok):
    reasons = []
    cold, warm = p["cold"], p["warm"]
    if not reset_ok:
        reasons.append("reset_not_ok")
    for name, r, n in (("cold", cold, p["query_tokens_expected"][0]), ("warm", warm, p["query_tokens_expected"][1])):
        if r.get("ttft_s") is None:
            reasons.append(name + "_no_output")
        if not r.get("finish_reason"):
            reasons.append(name + "_no_finish_reason")
        pt = (r.get("usage") or {}).get("prompt_tokens")
        c = r.get("cached_tokens")
        if pt is not None:
            if engine == "ollama":  # same accounting rule as BL-0031
                if not (pt == n or (c is not None and pt + c == n)):
                    reasons.append(name + "_token_count_mismatch(server %s vs expected %s)" % (pt, n))
            elif pt != n:
                reasons.append(name + "_token_count_mismatch(server %s vs expected %s)" % (pt, n))
        if c is not None and not (0 <= c <= n):
            reasons.append(name + "_cached_out_of_range")
    if cold.get("cached_tokens") not in (None, 0):
        reasons.append("cold_not_a_miss(cached=%s)" % cold["cached_tokens"])
    return reasons


def analyze(engine, rows):
    resets = {(r["prefix_tokens"], r["rep"]): r for r in rows if r["type"] == "reset"}
    primers = {(r["prefix_tokens"], r["rep"]): r for r in rows if r["type"] == "primer"}
    meta = next((r for r in rows if r["type"] == "meta"), {})
    repeats = meta.get("repeats")
    errors = [r for r in rows if r["type"] in ("error", "abort", "watermark")]
    out = []
    for n in PREFIXES:
        pairs = [r for r in rows if r["type"] == "pair" and r["prefix_tokens"] == n]
        detail, cold, warm, warm_all, cold_all = [], [], [], [], []
        hits = queries = 0
        unmeasured = 0
        reuse_pairs = 0
        for p in pairs:
            key = (n, p["rep"])
            ok = resets.get(key, {}).get("ok_transport", False)
            reasons = pair_check(engine, p, ok)
            if engine == "ollama" and key not in primers:
                reasons.append("no_primer_recorded")
            valid = not reasons
            wc, wq = p["warm"].get("cached_tokens"), p["query_tokens_expected"][1]
            if p["cold"].get("ttft_s") is not None:
                cold_all.append(p["cold"]["ttft_s"])
            if p["warm"].get("ttft_s") is not None:
                warm_all.append(p["warm"]["ttft_s"])
            if valid:
                cold.append(p["cold"]["ttft_s"]); warm.append(p["warm"]["ttft_s"])
                if wc is None:
                    unmeasured += 1
                else:
                    hits += wc; queries += wq; reuse_pairs += 1 if wc > 0 else 0
            detail.append({"rep": p["rep"], "valid": valid, "invalid_reasons": reasons,
                           "cold_cached": p["cold"].get("cached_tokens"), "repeated_cached": wc,
                           "query_tokens": wq, "cold_ttft_s": p["cold"].get("ttft_s"),
                           "repeated_ttft_s": p["warm"].get("ttft_s"),
                           "cold_finish": p["cold"].get("finish_reason"), "warm_finish": p["warm"].get("finish_reason")})
        measurable = len(cold) > 0 and unmeasured == 0
        row = {
            "engine": engine, "prefix_tokens": n, "repeats_planned": repeats, "pairs_recorded": len(pairs),
            "pairs_valid": len(cold), "pairs_invalid": len(pairs) - len(cold),
            "pairs_not_run": (repeats - len(pairs)) if repeats is not None else None,
            "cache_accounting_measurable": measurable,
            "repeated_token_hit_fraction": (hits / queries) if measurable and queries else None,
            "pairs_with_reuse": reuse_pairs if measurable else None,
            "positive_reuse_demonstrated": (reuse_pairs > 0) if measurable else None,
            "cold_ttft_p50_s": median(cold), "repeated_ttft_p50_s": median(warm),
            "cold_ttft_p95_nearest_rank_s": nearest_rank(cold, 95),
            "repeated_ttft_p95_nearest_rank_s": nearest_rank(warm, 95),
            "ratio_of_median_cold_to_repeated": (median(cold) / median(warm)) if cold and warm else None,
            "all_recorded_cold_ttft_p50_s": median(cold_all), "all_recorded_repeated_ttft_p50_s": median(warm_all),
            "details": detail,
        }
        out.append(row)
    return {"engine": engine, "meta": {k: meta.get(k) for k in ("repeats", "tokenizer", "version")},
            "cells": out,
            "errors": [{k: e.get(k) for k in ("type", "prefix_tokens", "rep", "error", "reason")} for e in errors]}


def table(summary):
    f = lambda x, d=4: "n/a" if x is None else ("%.*f" % (d, x))
    lines = ["| engine | prefix | valid/recorded/planned pairs | cold TTFT p50 (s) | repeated TTFT p50 (s) | repeated hit fraction | cold/repeated | reuse shown |",
             "|---|---:|---|---:|---:|---:|---:|---|"]
    for s in summary:
        for c in s["cells"]:
            ratio = "n/a" if c["ratio_of_median_cold_to_repeated"] is None else "%.2fx" % c["ratio_of_median_cold_to_repeated"]
            reuse = {None: "not measurable", True: "yes", False: "no"}[c["positive_reuse_demonstrated"]]
            lines.append("| %s | %d | %d/%d/%s | %s | %s | %s | %s | %s |" % (
                c["engine"], c["prefix_tokens"], c["pairs_valid"], c["pairs_recorded"], c["repeats_planned"],
                f(c["cold_ttft_p50_s"]), f(c["repeated_ttft_p50_s"]), f(c["repeated_token_hit_fraction"]), ratio, reuse))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+", help="engine=path.jsonl (e.g. vllm=raw/run1-vllm.jsonl)")
    ap.add_argument("--json-out")
    ap.add_argument("--md-out")
    a = ap.parse_args(argv)
    summaries = []
    for spec in a.inputs:
        e, p = spec.split("=", 1)
        summaries.append(analyze(e, load(p)))
    md = table(summaries)
    errs = [(s["engine"], e) for s in summaries for e in s["errors"]]
    if errs:
        md += "\n\nRecorded errors (kept, not dropped):\n" + "\n".join("- %s: %s" % (en, json.dumps(e)) for en, e in errs)
    print(md)
    if a.json_out:
        Path(a.json_out).write_text(json.dumps(summaries, indent=2, sort_keys=True) + "\n")
    if a.md_out:
        Path(a.md_out).write_text(md + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
