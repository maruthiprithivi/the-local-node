"""Independently audit the published Markdown against the Loom handoff artifacts."""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from decimal import Decimal as D, ROUND_DOWN
from fractions import Fraction
from math import comb
from pathlib import Path

ARMS = ("loom_hybrid_rerank_none", "loom_deployment_default", "loom_lexical_only", "loom_vector_only",
        "ripgrep_all_text_files", "ripgrep_code_files_only")
KINDS = ("rename", "signature", "delete", "body", "noop", "bystander")
TIERS = ("named", "partial", "paraphrase")
GOLD = Path(__file__).resolve().parents[1] / "backends/loom/code_eval/questions.jsonl"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def display(x):
    return format(D(str(x)).quantize(D("0.1"), rounding=ROUND_DOWN).normalize(), "f")


def interval(hits, total):
    if not total:
        return "n/a"
    z = D("1.96")
    c = 2 * hits + z ** 2
    width = z * (z ** 2 + D(4 * hits * (total - hits)) / total).sqrt()
    scale = 50 / (total + z ** 2)
    lower = display((c - width) * scale) if hits else "0"
    upper = display((c + width) * scale) if hits != total else "100"
    return f"{hits}/{total} [{lower}%, {upper}%]"


def median(sorted_values):
    n = len(sorted_values)
    return (sorted_values[(n - 1) // 2] + sorted_values[n // 2]) / 2


def p95(sorted_values):
    return sorted_values[(95 * len(sorted_values) + 99) // 100 - 1]


def latency(values, scale=1):
    data = sorted(D(str(x)) * scale for x in values)
    return f"{display(median(data))} / {display(p95(data))}" if data else "n/a"


def markdown_tables(text):
    tables = {}
    parent = heading = None
    for line in text.splitlines():
        if line.startswith("## "):
            parent, heading = line[3:], None
        elif line.startswith("### "):
            heading = line[4:]
        elif line.startswith("| "):
            key = parent, heading
            cells = tuple(x.strip() for x in line.strip("|").split("|"))
            tables.setdefault(key, []).append(cells)
    return tables


def check_table(tables, parent, heading, expected):
    key = parent, heading
    block = tables.pop(key, [])
    want = [tuple(map(str, r)) for r in expected]
    require(len(block) >= 2 and block[1] == ("---",) * len(block[0]), f"{key}: missing or malformed table")
    require(len(block[2:]) == len(want), f"{key}: wrong number of rows")
    for number, (got, row) in enumerate(zip(block[2:], want), 1):
        require(len(block[0]) == len(got) and got == row, f"{key}: row {number}: expected {row!r}, got {got!r}")


def hits(row, gold, field):
    """Score directly from paths and inclusive spans, not the driver's hit booleans."""
    if field == "paths":
        return gold["gold_path"] in row[field][:5], None
    top = row[field][:5]
    spans = [(start, end) for path, start, end in top if path == gold["gold_path"]]
    return bool(spans), any(start is not None and end is not None and
                            max(start, gold["gold_start"]) <= min(end, gold["gold_end"]) for start, end in spans)


def retrieval(check, path, gold):
    raw = read_rows(path)
    scores = {}
    for r in raw:
        q = gold[r["id"]]
        key = r["arm"], r["id"]
        require(key not in scores and r["set"] == q["set"] and r["tier"] == q["tier"]
                and r["gold_path"] == q["gold_path"], f"{path}: duplicate or mismatched question {key}")
        scores[key] = hits(r, q, "paths" if r["arm"].startswith("ripgrep_") else "units") if "error" not in r else None
        if scores[key] is not None:
            require(scores[key] == (r["file5"], r["unit5"]), f"{path}: bad hit labels for {key}")
    require(set(scores) == {(arm, q) for arm in ARMS for q in gold}, f"{path}: incomplete or unexpected arm/question matrix")
    valid = [r for r in raw if "error" not in r]

    def hit_totals(group):
        scored = [scores[r['arm'], r['id']] for r in group]
        unit = [u for _, u in scored if u is not None]
        return sum(f for f, _ in scored), len(scored), sum(unit), len(unit)

    paired = []
    for subset in ("A", "B", "A+B"):
        records = []
        subset_rows = [r for r in valid if r["set"] in subset]
        for arm in ARMS:
            group = [r for r in subset_rows if r["arm"] == arm]
            f, n, u, m = hit_totals(group)
            tok = sorted(r["prompt_tokens"] for r in group)
            capped = sorted(r["prompt_tokens_capped_10k_chars"] for r in group if arm.startswith("ripgrep_"))
            records.append((arm, interval(f, n), interval(u, m), display(median(tok)) if tok else "n/a",
                            p95(tok) if tok else "n/a", display(median(capped)) if capped else "n/a",
                            latency((r["latency_s"] for r in group), 1000)))
        check(f"Retrieval {subset}", records)
        pairs = [(scores[ARMS[0], q][0], scores[ARMS[-1], q][0]) for q in gold
                 if gold[q]["set"] in subset and scores[ARMS[0], q] is not None and scores[ARMS[-1], q] is not None]
        both = sum(a and b for a, b in pairs)
        n10, n01 = sum(a for a, _ in pairs) - both, sum(b for _, b in pairs) - both
        discordant = n10 + n01
        central = range(min(n10, n01) + 1, max(n10, n01))
        p = 1 - Fraction(sum(comb(discordant, i) for i in central), 2 ** discordant)
        paired.append((subset, len(pairs), n10, n01, both, len(pairs) - both - discordant, p if pairs else "n/a"))
    check("Paired file hits", paired)
    records = []
    for arm in ARMS:
        cells = []
        for tier in TIERS:
            f, n, u, m = hit_totals(r for r in valid if r["arm"] == arm and r["tier"] == tier)
            cells.append(f"{f}/{n}" + (f" / {u}/{m}" if m else "") if n else "n/a")
        records.append((arm, *cells))
    check("Retrieval tiers (A+B)", records)
    misses = sorted(q for q in gold if gold[q]["set"] == "A" and scores[ARMS[0], q] is not None and not scores[ARMS[0], q][0])
    rss = max((r["ram"]["total_mib"] for r in raw if r.get("ram")), default="n/a")
    check("Retrieval diagnostics", [(len(raw), len(raw) - len(valid), ", ".join(misses) or "none", rss)])


def ask(check, path, gold):
    raw = read_rows(path)
    require(Counter(r["id"] for r in raw) == Counter(q for q in gold if gold[q]["set"] == "A"), f"{path}: incomplete ask set")
    ok = [r for r in raw if "error" not in r]
    labels = [hits(r, gold[r["id"]], "citations") for r in ok]
    for r, (file_hit, unit_hit) in zip(ok, labels):
        require((file_hit, unit_hit, len(r["citations"])) == (r["file5"], r["unit5"], r["n_citations"]), f"{path}: bad citation metrics for {r['id']}")
    check("code.ask (citations)", [(len(raw), len(raw) - len(ok), interval(sum(f for f, _ in labels), len(ok)),
          interval(sum(u for _, u in labels), len(ok)), sum(not r["citations"] for r in ok) if ok else "n/a",
          sum(bool(r["abstain"]) for r in ok) if ok else "n/a", latency(r["latency_s"] for r in ok))])


def stale(check, path):
    raw = read_rows(path)
    plan = json.loads(path.with_name("stale_plan.json").read_text())["plan"]
    identity = lambda r: (r["kind"], r["path"], r["name"])
    require(Counter(map(identity, raw)) == Counter(map(identity, plan)), f"{path}: plan/row mismatch")
    groups = {k: Counter() for k in KINDS}
    records = []
    for kind in KINDS:
        subset = [r for r in raw if r["kind"] == kind]
        observed = [r for r in subset if "error" not in r]
        states = groups[kind]
        hidden, delays = 0, []
        for r in observed:
            if not r["linked_fresh_before"]:
                states["not linked"] += 1
                continue
            states[r["state_after"]] += 1
            hidden += r["in_default_search_after"] is False
            if r["flag_s"] is not None:
                delays.append(r["flag_s"])
        flags = len(observed) - states["fresh"] - states["not linked"]
        require(set(states) <= {"fresh", "not linked", "changed", "moved", "missing", "unresolved"}, f"{path}: unexpected link state")
        records.append((kind, len(subset), len([r for r in subset if r["linked_fresh_before"]]), len(subset) - len(observed),
                        len(observed), dict(sorted(states.items())), interval(flags, len(observed)), hidden, latency(delays)))
    check("Stale by kind", records)
    strict = groups["signature"] + groups["delete"]
    ctrl = groups["noop"] + groups["bystander"]
    rename, body = groups["rename"], groups["body"]
    check("Stale headline metrics", [
        ("strict stale flag", interval(strict.total() - strict["moved"] - strict["fresh"] - strict["not linked"], strict.total())),
        ("rename followed", interval(rename["moved"], rename.total())),
        ("body flag", interval(body.total() - body["fresh"] - body["not linked"], body.total())),
        ("control false flag", interval(ctrl.total() - ctrl["fresh"] - ctrl["not linked"], ctrl.total()))])


def workloads(paths):
    for p in paths:
        rows = read_rows(p)
        ok = [r for r in rows if "error" not in r]
        rb = [r for r in ok if r["action"] == "read_back"]
        traps = [r for r in ok if r["action"] == "trap" and r.get("scored") and r["axis"] != "identity_permission"]
        for r in rb + traps:
            require(r["pass"] == (not r["missing"] and not r["leaked"]), f"{p}: wrong score for step {r['step']}")
        totals = Counter(r["axis"] for r in traps)
        passed = Counter(r["axis"] for r in traps if r["pass"])
        asks = [r for r in ok if "ask_s" in r]
        done = bool(rows and rows[-1] in ok and rows[-1]["action"] == "teardown")
        yield (p.as_posix(), "complete" if done else "INCOMPLETE", len(rows) - len(ok), interval(sum(r["pass"] for r in rb), len(rb)),
               interval(passed["freshness"], totals["freshness"]), "not enforceable", interval(passed["entity"], totals["entity"]),
               interval(passed["meaning_flip"], totals["meaning_flip"]), sum(bool(r["leaked"]) for r in traps),
               latency((r["ask_s"] for r in asks), 1000),
               sum(1 for r in asks if (r.get("ask_detail") or {}).get("abstain")) if asks else "n/a")


def capped(row):
    count, bound = row.get("completion_tokens"), row.get("max_tokens")
    return row.get("finish_reason") == "length" or (count is not None and bound is not None and count >= bound)


def wire(path, rows):
    fields = "model temperature seed max_tokens max_completion_tokens top_p stream finish_reason status".split()
    histograms = []
    for field in fields:
        samples = [r[field] if field in r else "<missing>" for r in rows]
        histograms.append({value: samples.count(value) for value in dict.fromkeys(samples)})
    largest = sorted((r for r in rows if r.get("completion_tokens") is not None), key=lambda r: -r["completion_tokens"])
    peak = f"{largest[0]['completion_tokens']} / {largest[0].get('max_tokens')}" if largest else "n/a"
    return path.as_posix(), len(rows), *histograms, len([r for r in rows if capped(r)]), peak


def gates(d, wire_rows, text):
    for name, title in (("g5_probe.json", "G5 token-cap probe"), ("g17_isolation.json", "G17 isolation smoke")):
        path = d / "code" / name
        if not path.is_file():
            continue
        data = json.loads(path.read_text())
        match = re.search(rf"^{title} \(`{re.escape(path.as_posix())}`\): `([^`]+)`$", text, re.M)
        require(match, f"{path}: missing gate in report")
        if name.startswith("g17"):
            expected = data.copy()
            expected["pass"] = all(set(data[field]) == {own} for field, own in (("a_sees", "alpha"), ("b_sees", "beta"))) \
                and all(set(data[field]) <= {own} for field, own in (("a_asks_b", "alpha"), ("b_asks_a", "beta")))
        else:
            items = data["rows"]
            calls = [call for item in items for call in item["llm_calls"]]
            require(len(items) == 12 and bool(calls), f"{path}: incomplete probe")
            fields = tuple(calls[0])
            sampled = [{k: r.get(k) for k in fields} for r in wire_rows]
            require(any(sampled[i:i + len(calls)] == calls for i in range(len(sampled) - len(calls) + 1)), f"{path}: probe calls not found in wire log")
            lat = sorted(item["latency_s"] for item in items if item["latency_s"] is not None)
            errors = len([item for item in items if item["error"] is not None])
            caps = sum(capped(call) for call in calls)
            expected = dict(items=len(items), item_types=sorted({item["item"] for item in items}), errors=errors,
                            llm_calls=len(calls), capped_calls=caps, max_tokens_seen=sorted({c["max_tokens"] for c in calls}),
                            completion_tokens_max=max(c["completion_tokens"] for c in calls), latency_p95_s=p95(lat),
                            rule=data["summary"]["rule"], go=not caps and not errors and p95(lat) <= 120)
            data = data["summary"]
        require(json.loads(match[1]) == data == expected, f"{path}: gate mismatch")


def verify(dirs, report):
    text = report.read_text()
    tables = markdown_tables(text)
    gold = {r["id"]: r for r in read_rows(GOLD)}
    missing = []
    run_paths = []
    wire_records = []
    required = {"retrieval.jsonl": False, "ask.jsonl": False, "stale.jsonl": False}
    for d in dirs:
        def check(heading, expected):
            check_table(tables, f"Run: {d}", heading, expected)

        for name, compare in (("retrieval.jsonl", retrieval), ("ask.jsonl", ask), ("stale.jsonl", stale)):
            p = d / "code" / name
            if p.is_file():
                required[name] = True
                compare(check, p, *(() if name == "stale.jsonl" else (gold,)))
        wire_path = d / "llm_wire.jsonl"
        wr = read_rows(wire_path)
        require(wr, f"{wire_path}: no wire observations")
        wire_records.append(wire(wire_path, wr))
        gates(d, wr, text)
        run_paths.extend(sorted((d / "runs").glob("*.jsonl")))
        for line in (d / "SHA256SUMS").read_text().splitlines():
            digest, rel = line.split(maxsplit=1)
            p = d / rel.lstrip("*")
            if p.suffix != ".jsonl" and p.name not in {"stale_plan.json", "g5_probe.json", "g17_isolation.json"}:
                continue
            if p.parent == d / "runs" and not p.is_file():
                require(f"Raw workload rows missing: `{p}`" in text, f"{p}: missing data not disclosed")
                missing.append(p)
                continue
            require(hashlib.sha256(p.read_bytes()).hexdigest() == digest, f"{p}: raw evidence digest mismatch")
    require(all(required.values()), f"missing required raw arms: {[name for name, seen in required.items() if not seen]}")
    if run_paths:
        check_table(tables, "Workloads", None, workloads(run_paths))
    if not any("-daily-" in p.stem for p in run_paths):
        require("Daily-use arm: **PENDING**" in text, "report does not disclose pending daily-use arm")
    check_table(tables, "Wire", None, wire_records)
    require(not tables, f"unexpected/unverified report tables: {list(tables)}")
    return missing


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("evidence", nargs="+", type=Path)
    ap.add_argument("--report", type=Path, help="defaults to results.md under the first evidence directory")
    ap.add_argument("--allow-missing-jml", action="store_true", help="verify present tables only; disclose all missing workload rows")
    args = ap.parse_args()
    try:
        missing = verify(args.evidence, args.report or args.evidence[0] / "results.md")
    except (OSError, ValueError, KeyError) as error:
        print(f"MISMATCH: {error}", file=sys.stderr)
        return 1
    for p in missing:
        print(f"MISSING: {p}", file=sys.stderr)
    if missing and not args.allow_missing_jml:
        print("INCOMPLETE: present tables match; raw JML verification blocked.", file=sys.stderr)
        return 1
    print("Present tables and recorded gates match raw evidence." if missing else "All report tables and recorded gates match raw evidence.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
