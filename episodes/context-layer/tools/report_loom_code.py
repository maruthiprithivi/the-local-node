"""Render Loom evidence as Markdown. Missing outcomes are never imputed."""
import json
import statistics as st
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction
from math import comb, sqrt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ctxlayer.loom_code import pct  # noqa: E402

KINDS = ("rename", "signature", "delete", "body", "noop", "bystander")
HEADLINE = "loom_hybrid_rerank_none"
CODE_GREP = "ripgrep_code_files_only"
FLAGS = {"changed", "moved", "unresolved", "missing"}


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.is_file() else []


def table(out, columns, records):
    out.extend(("| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"))
    out.extend("| " + " | ".join(map(str, record)) + " |" for record in records)
    out.append("")


def down(x):
    """Display to at most one decimal place, never rounding up."""
    whole, tenth = divmod(int(x * 10), 10)
    return f"{whole}.{tenth}" if tenth else str(whole)


def ci(k, n):
    if not n:
        return "n/a"
    z = 1.96
    p = k / n
    divisor = 1 + z * z / n
    center = (p + z * z / (2 * n)) / divisor
    spread = z * sqrt((p * (1 - p) + z * z / (4 * n)) / n) / divisor
    low = 0 if k == 0 else (center - spread) * 100
    high = 100 if k == n else (center + spread) * 100
    return f"{k}/{n} [{down(low)}%, {down(high)}%]"


def latency(values, *, milliseconds=False):
    if not values:
        return "n/a"
    vals = [Decimal(str(x)) * (1000 if milliseconds else 1) for x in values]
    return f"{down(st.median(vals))} / {down(pct(vals, 95))}"


def errors(out, records, *keys):
    for r in records:
        if "error" in r:
            out.append(f"- Error ({', '.join(r[k] for k in keys)}): {r['error']}")
    out.append("")


def retrieval(d, out):
    raw = d / "code/retrieval.jsonl"
    R = rows(raw)
    if not R:
        return
    out.append(f"Retrieval source: `{raw}`. Set A is the headline; Set B is supplementary.\n")
    arms = sorted({r["arm"] for r in R}, key=lambda a: (a != HEADLINE, a))
    for subset in ("A", "B", "A+B"):
        out.append(f"### Retrieval {subset}\n")
        selected = [r for r in R if subset == "A+B" or r["set"] == subset]
        records = []
        for arm in arms:
            rs = [r for r in selected if r["arm"] == arm and "error" not in r]
            us = [r["unit5"] for r in rs if r["unit5"] is not None]
            toks = [r["prompt_tokens"] for r in rs]
            capped = [r["prompt_tokens_capped_10k_chars"] for r in rs if "prompt_tokens_capped_10k_chars" in r]
            records.append((arm, ci(sum(r["file5"] for r in rs), len(rs)), ci(sum(us), len(us)),
                            down(st.median(toks)) if toks else "n/a", pct(toks, 95) if toks else "n/a",
                            down(st.median(capped)) if capped else "n/a", latency([r["latency_s"] for r in rs], milliseconds=True)))
        table(out, ("arm", "file@5", "unit@5", "median prompt tokens", "p95 prompt tokens", "median grep tokens at char cap", "p50 / p95 ms"), records)

    out.append("### Paired file hits\n")
    paired = []
    for subset in ("A", "B", "A+B"):
        byq = defaultdict(dict)
        for r in R:
            if "error" not in r and (subset == "A+B" or r["set"] == subset):
                byq[r["id"]][r["arm"]] = r["file5"]
        counts = Counter((v[HEADLINE], v[CODE_GREP]) for v in byq.values() if HEADLINE in v and CODE_GREP in v)
        b, c = counts[True, False], counts[False, True]
        n = b + c
        p = min(1, Fraction(2 * sum(comb(n, i) for i in range(min(b, c) + 1)), 2 ** n))
        paired.append((subset, sum(counts.values()), b, c, counts[True, True], counts[False, False], p if counts else "n/a"))
    table(out, ("set", "pairs", "Loom only", "code grep only", "both", "neither", "exact sign p"), paired)

    out.append("### Retrieval tiers (A+B)\n")
    tiers = ("named", "partial", "paraphrase")
    records = []
    for arm in arms:
        cells = []
        for tier in tiers:
            rs = [r for r in R if r["arm"] == arm and r["tier"] == tier and "error" not in r]
            us = [r["unit5"] for r in rs if r["unit5"] is not None]
            cells.append(f"{sum(r['file5'] for r in rs)}/{len(rs)}" + (f" / {sum(us)}/{len(us)}" if us else "") if rs else "n/a")
        records.append((arm, *cells))
    table(out, ("arm (file@5 / unit@5 where applicable)", *tiers), records)
    out.append("### Retrieval diagnostics\n")
    miss = [r["id"] for r in R if r["arm"] == HEADLINE and r["set"] == "A" and "error" not in r and not r["file5"]]
    ram = [r["ram"]["total_mib"] for r in R if r.get("ram")]
    table(out, ("logged rows", "errors", "Set A headline misses", "peak sampled stack RSS MiB"),
          [(len(R), sum("error" in r for r in R), ", ".join(sorted(miss)) or "none", max(ram) if ram else "n/a")])
    errors(out, R, "id", "arm")


def ask(d, out):
    raw = d / "code/ask.jsonl"
    A = rows(raw)
    if not A:
        return
    out.append(f"### code.ask (citations)\n\nSource: `{raw}`. Only citations are graded, not answer text.\n")
    ok = [r for r in A if "error" not in r]
    table(out, ("attempted", "errors", "file@5", "unit@5", "no citations", "abstained", "p50 / p95 s"),
          [(len(A), len(A) - len(ok), ci(sum(r["file5"] for r in ok), len(ok)), ci(sum(r["unit5"] for r in ok), len(ok)),
            sum(not r["n_citations"] for r in ok) if ok else "n/a", sum(bool(r["abstain"]) for r in ok) if ok else "n/a",
            latency([r["latency_s"] for r in ok]))])
    errors(out, A, "id")


def stale(d, out):
    raw = d / "code/stale.jsonl"
    S = rows(raw)
    if not S:
        return
    plan_path = d / "code/stale_plan.json"
    plan = json.loads(plan_path.read_text())
    out.append(f"### Stale by kind\n\nSources: `{raw}`, `{plan_path}`. Confirmed flag yield keeps unlinked outcomes in the denominator; errors have no outcome and are not scored. "
               "`moved` is a followed rename, not a strict stale flag. Latency uses linked rows with a recorded flag time.\n")
    records = []
    for kind in KINDS:
        rs = [r for r in S if r["kind"] == kind]
        ok = [r for r in rs if "error" not in r]
        linked = [r for r in ok if r["linked_fresh_before"]]
        states = dict(sorted(Counter(r["state_after"] if r["linked_fresh_before"] else "not linked" for r in ok).items()))
        records.append((kind, sum(p["kind"] == kind for p in plan["plan"]), sum(r["linked_fresh_before"] for r in rs),
                        len(rs) - len(ok), len(ok), states, ci(sum(r["state_after"] in FLAGS for r in linked), len(ok)),
                        sum(r["in_default_search_after"] is False for r in linked), latency([r["flag_s"] for r in linked if r["flag_s"] is not None])))
    table(out, ("change", "planned", "fresh before", "errors", "outcomes", "final states", "confirmed flag yield", "linked outcomes absent from default search", "flag p50 / p95 s"), records)

    out.append("### Stale headline metrics\n")
    records = []
    for label, kinds, states in (
        ("strict stale flag", {"delete", "signature"}, FLAGS - {"moved"}),
        ("rename followed", {"rename"}, {"moved"}),
        ("body flag", {"body"}, FLAGS),
        ("control false flag", {"noop", "bystander"}, FLAGS),
    ):
        ok = [r for r in S if r["kind"] in kinds and "error" not in r]
        records.append((label, ci(sum(r["linked_fresh_before"] and r["state_after"] in states for r in ok), len(ok))))
    table(out, ("metric", "confirmed outcome yield"), records)
    errors(out, S, "kind", "name")
    out.append("Link states only; agent action was not measured.\n")


def jml(dirs, out):
    out.append("## Workloads\n")
    records = []
    daily = False
    for d in dirs:
        manifest = d / "SHA256SUMS"
        if manifest.is_file():
            missing = []
            for line in manifest.read_text().splitlines():
                relative = line.split(maxsplit=1)[1].removeprefix("*").removeprefix("./")
                if relative.startswith("runs/") and relative.endswith(".jsonl") and not (d / relative).is_file():
                    missing.append(relative)
            for relative in sorted(missing):
                out.append(f"- Raw workload rows missing: `{d / relative}` (listed in `{manifest}`; not scored here).")
        for p in sorted((d / "runs").glob("*.jsonl")):
            rs = rows(p)
            daily |= "-daily-" in p.stem
            rb = [r for r in rs if r["action"] == "read_back" and "error" not in r]
            traps = [r for r in rs if r["action"] == "trap" and r.get("scored") and "error" not in r]
            axes = []
            for axis in ("freshness", "identity_permission", "entity", "meaning_flip"):
                probes = [r for r in traps if r["axis"] == axis]
                axes.append(ci(sum(r["pass"] for r in probes), len(probes)) if axis != "identity_permission" else "not enforceable")
            done = bool(rs and rs[-1]["action"] == "teardown" and "error" not in rs[-1])
            asks = [r for r in rs if "ask_s" in r and "error" not in r]
            records.append((p.as_posix(), "complete" if done else "INCOMPLETE", sum("error" in r for r in rs),
                            ci(sum(r["pass"] for r in rb), len(rb)), *axes,
                            sum(bool(r["leaked"]) for r in traps if r["axis"] != "identity_permission"),
                            latency([r["ask_s"] for r in asks], milliseconds=True),
                            sum(bool((r.get("ask_detail") or {}).get("abstain")) for r in asks) if asks else "n/a"))
            for r in rs:
                if "error" in r:
                    out.append(f"- Error (`{p}`, step {r['step']}): {r['error']}")
    out.append("")
    if records:
        table(out, ("run", "status", "errors", "read-back", "freshness", "identity_permission", "entity", "meaning_flip", "non-identity leaked probes", "query p50 / p95 ms", "abstentions"), records)
    else:
        out.append("No raw workload rows available. The retained JML summary, if present, is not a substitute for raw rows.\n")
    if not daily:
        out.append("Daily-use arm: **PENDING**. No daily-use rows available.\n")


def wire(dirs, out):
    out.append("## Wire\n")
    fields = ("model", "temperature", "seed", "max_tokens", "max_completion_tokens", "top_p", "stream", "finish_reason", "status")
    records = []
    for d in dirs:
        p = d / "llm_wire.jsonl"
        W = rows(p)
        if not W:
            out.append(f"- No wire rows: `{p}`")
            continue
        top = max((w for w in W if w.get("completion_tokens") is not None), key=lambda w: w["completion_tokens"], default=None)
        records.append((p.as_posix(), len(W), *(dict(Counter(w.get(k, "<missing>") for w in W)) for k in fields),
                        sum(w.get("finish_reason") == "length" or
                            (w.get("max_tokens") is not None and w.get("completion_tokens") is not None
                             and w["completion_tokens"] >= w["max_tokens"]) for w in W),
                        f"{top['completion_tokens']} / {top.get('max_tokens')}" if top else "n/a"))
    out.append("")
    table(out, ("source", "calls", *fields, "capped calls", "largest completion / its cap"), records)


def main(dirs):
    dirs = [Path(d) for d in dirs]
    out = ["# Loom code-index and stale-memory results\n",
           "Intervals are nominal 95% Wilson bounds on observed yields. Displayed decimal metrics are truncated, not rounded up; p95 uses nearest rank.\n"]
    for d in dirs:
        out.append(f"## Run: {d}\n")
        for filename, title in (("g5_probe.json", "G5 token-cap probe"), ("g17_isolation.json", "G17 isolation smoke")):
            p = d / "code" / filename
            if p.is_file():
                data = json.loads(p.read_text())
                out.append(f"{title} (`{p}`): `{json.dumps(data.get('summary', data), sort_keys=True)}`\n")
        retrieval(d, out)
        ask(d, out)
        stale(d, out)
    jml(dirs, out)
    wire(dirs, out)
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1:])
