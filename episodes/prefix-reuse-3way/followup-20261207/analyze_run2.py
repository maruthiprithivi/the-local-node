#!/usr/bin/env python3
"""Analyze run-2 JSONL per engine. Nothing is dropped: errors and not-run requests are counted next to every result,
and cells with unmeasurable cache accounting say so instead of showing 0."""
import argparse, json, sys, collections
from pathlib import Path
from fu_common import median, nearest_rank

CONTROL_CACHED_TOLERANCE = 16  # tokens: the salt framing can share a few leading tokens with earlier controls


def load(p):
    return [json.loads(s) for s in Path(p).read_text().splitlines() if s.startswith("{")]


def cell(rows):
    ok = [r for r in rows if r["result"].get("ttft_s") is not None]
    t = [r["result"]["ttft_s"] for r in ok]
    meas = [r for r in ok if r["result"].get("cached_tokens") is not None]
    out = {"n": len(rows), "n_with_output": len(ok), "ttft_p50_s": median(t), "ttft_p95_nearest_rank_s": nearest_rank(t, 95),
           "n_cache_measurable": len(meas)}
    if meas and len(meas) == len(ok):
        c = sum(r["result"]["cached_tokens"] for r in meas)
        n = sum(r["n_tokens"] for r in meas)
        o = sum(r["oracle_tokens"] for r in meas)
        out.update({"cached_tokens": c, "prompt_tokens": n, "oracle_tokens": o, "hit_fraction": c / n if n else None,
                    "capture_of_oracle": (c / o) if o else None,
                    "cached_exceeds_oracle_count": sum(1 for r in meas if r["result"]["cached_tokens"] > r["oracle_tokens"])})
    else:
        out.update({"cached_tokens": None, "prompt_tokens": None, "oracle_tokens": None, "hit_fraction": None,
                    "capture_of_oracle": None, "cached_exceeds_oracle_count": None})
    return out


def analyze(engine, rows):
    meta = next((r for r in rows if r["type"] == "meta"), {})
    reqs = [r for r in rows if r["type"] == "req"]
    errs = [r for r in rows if r["type"] == "error"]
    notrun = [r for r in rows if r["type"] == "not_run"]
    ctrls = [r for r in rows if r["type"] == "control"]
    by_id = {(r["pass"], r["id"]): r for r in reqs}
    groups = collections.OrderedDict([
        ("all", reqs),
        ("first_in_pass (cold system prompt)", [r for r in reqs if r["first_in_pass"]]),
        ("after_idle (first request after the idle gap)", [r for r in reqs if r["after_idle"]]),
        ("turn_start (step 0, not first/after idle)", [r for r in reqs if r["step"] == 0 and not r["first_in_pass"] and not r["after_idle"]]),
        ("within_turn (step>0, final or tool step)", [r for r in reqs if r["step"] > 0 and not r["after_idle"]]),
    ])
    buckets = [("<3000", 0, 3000), ("3000-4999", 3000, 5000), ("5000-6999", 5000, 7000), (">=7000", 7000, 10 ** 9)]
    by_bucket = collections.OrderedDict((n, cell([r for r in reqs if lo <= r["n_tokens"] < hi])) for n, lo, hi in buckets)
    per_pass = {p: cell([r for r in reqs if r["pass"] == p]) for p in sorted({r["pass"] for r in reqs})}
    finish = collections.Counter(r["result"].get("finish_reason") for r in reqs)
    mism = []
    for r in reqs:
        pt = (r["result"].get("usage") or {}).get("prompt_tokens")
        c = r["result"].get("cached_tokens")
        if pt is not None and not (pt == r["n_tokens"] or (engine == "ollama" and c is not None and pt + c == r["n_tokens"])):
            mism.append({"id": r["id"], "pass": r["pass"], "server": pt, "expected": r["n_tokens"]})
    controls, saved, ratio, bad_ctrl = [], [], [], []
    for c in ctrls:
        real = by_id.get((c["pass"], c["control_of"]))
        res = c["result"]
        valid = res.get("ttft_s") is not None and (res.get("cached_tokens") is None or res["cached_tokens"] <= CONTROL_CACHED_TOLERANCE) and real is not None and real["result"].get("ttft_s") is not None
        controls.append({"pass": c["pass"], "id": c["control_of"], "n_tokens": c["n_tokens"], "valid": valid,
                         "control_ttft_s": res.get("ttft_s"), "real_ttft_s": real["result"].get("ttft_s") if real else None,
                         "control_cached": res.get("cached_tokens")})
        if valid:
            saved.append(res["ttft_s"] - real["result"]["ttft_s"]); ratio.append(res["ttft_s"] / real["result"]["ttft_s"])
        else:
            bad_ctrl.append(c["control_of"])
    return {"engine": engine, "meta": {k: meta.get(k) for k in ("seed", "passes", "tokenizer", "max_tokens", "idle_seconds", "workload_kind", "version")},
            "counts": {"requests_ok_rows": len(reqs), "error_rows": len(errs), "not_run_requests": sum(len(r["ids"]) for r in notrun),
                       "controls_recorded": len(ctrls), "controls_invalid": len(bad_ctrl)},
            "finish_reasons": dict(finish), "token_count_mismatches": mism,
            "groups": {k: cell(v) for k, v in groups.items()}, "by_prompt_tokens": by_bucket, "per_pass": per_pass,
            "controls": controls,
            "control_summary": {"n_valid": len(saved), "median_ttft_saved_s": median(saved), "median_control_over_real_ttft": median(ratio)},
            "errors": [{k: e.get(k) for k in ("pass", "id", "where", "error")} for e in errs],
            "not_run": [{"pass": r["pass"], "n": len(r["ids"]), "reason": r["reason"]} for r in notrun if r["ids"]]}


def fmt(x, d=3):
    return "n/a" if x is None else "%.*f" % (d, x)


def md(summaries):
    L = ["| engine | group | n | TTFT p50 (s) | TTFT p95 (s, nearest rank) | cached/prompt tokens | capture of oracle | cached > oracle |",
         "|---|---|---:|---:|---:|---:|---:|---:|"]
    for s in summaries:
        for g, c in s["groups"].items():
            L.append("| %s | %s | %d | %s | %s | %s | %s | %s |" % (
                s["engine"], g, c["n"], fmt(c["ttft_p50_s"]), fmt(c["ttft_p95_nearest_rank_s"]), fmt(c["hit_fraction"]),
                fmt(c["capture_of_oracle"]), "n/a" if c["cached_exceeds_oracle_count"] is None else c["cached_exceeds_oracle_count"]))
    L += ["", "| engine | ok rows | error rows | not run | cold controls valid/recorded | median TTFT saved by reuse (s) | median control/real TTFT |", "|---|---:|---:|---:|---|---:|---:|"]
    for s in summaries:
        k, cs = s["counts"], s["control_summary"]
        L.append("| %s | %d | %d | %d | %d/%d | %s | %s |" % (s["engine"], k["requests_ok_rows"], k["error_rows"], k["not_run_requests"],
                 cs["n_valid"], k["controls_recorded"], fmt(cs["median_ttft_saved_s"]), fmt(cs["median_control_over_real_ttft"], 2)))
    for s in summaries:
        if s["errors"] or s["not_run"] or s["token_count_mismatches"]:
            L.append("\nKept visible for %s: errors=%s not_run=%s token_count_mismatches=%d" % (
                s["engine"], json.dumps(s["errors"]), json.dumps(s["not_run"]), len(s["token_count_mismatches"])))
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+", help="engine=path.jsonl")
    ap.add_argument("--json-out"); ap.add_argument("--md-out")
    a = ap.parse_args(argv)
    sums = []
    for spec in a.inputs:
        e, p = spec.split("=", 1)
        sums.append(analyze(e, load(p)))
    text = md(sums)
    print(text)
    if a.json_out:
        Path(a.json_out).write_text(json.dumps(sums, indent=2, sort_keys=True) + "\n")
    if a.md_out:
        Path(a.md_out).write_text(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
