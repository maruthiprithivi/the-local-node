#!/usr/bin/env python3
"""Verify the gold of questions_src.py against a checkout of the pinned corpus and write questions.jsonl.
usage: build_questions.py CHECKOUT_DIR OUT.jsonl [pull_run_questions.json]"""
import ast
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from questions_src import QUESTIONS  # noqa: E402

STOP = set("a an and any are as at be been by can do does for from given has have how if in into is it its of on one or so than that the their there this to turn turns we what when where which while with without your".split())


def words(s):
    return {w for w in re.findall(r"[a-z0-9]+", s.lower().replace("_", " ")) if w not in STOP and len(w) > 1}


def defs(path):
    t = ast.parse(Path(path).read_text())
    return [n for n in ast.walk(t) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


def repo_defs(checkout):
    """{function name: count of definitions in the whole checkout} (any depth, sync and async)."""
    from collections import Counter
    c = Counter()
    for p in Path(checkout).rglob("*.py"):
        try:
            c.update(n.name for n in ast.walk(ast.parse(p.read_text())) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
        except (SyntaxError, UnicodeDecodeError):
            pass
    return c


def fold_in(checkout, extra_json, have):
    """Questions from the parallel pull run (code_questions.json), kept only when the gold is a function defined exactly once in the
    WHOLE checkout and not already in `have`; everything else goes to the dropped list with its reason."""
    d = json.load(open(extra_json))
    names = repo_defs(checkout)
    keep, dropped = [], []
    for q in d["questions"]:
        m = re.match(r"def (\w+)$", q["anchor"])
        if not m or len(q["gold"]) != 1:
            dropped.append({"id": q["id"], "reason": "gold is not a single function"}); continue
        sym, path = m.group(1), q["gold"][0]
        if names[sym] != 1:
            dropped.append({"id": q["id"], "reason": f"{sym} is defined {names[sym]} times in the checkout"}); continue
        if (path, sym) in have:
            dropped.append({"id": q["id"], "reason": "same gold as a question already in set A"}); continue
        keep.append((path, sym, q["question"], q["id"]))
    return keep, dropped


def main(checkout, out, extra_json=None):
    rows = []
    names = repo_defs(checkout)
    for i, (path, sym, q) in enumerate(QUESTIONS, 1):
        hit = [n for n in defs(Path(checkout) / path) if n.name == sym]
        if len(hit) != 1 or names[sym] != 1:
            raise SystemExit(f"gold for Q{i} {path}:{sym} matches {len(hit)} definitions in the file, {names[sym]} in the checkout")
        n = hit[0]
        ident = words(sym) | words(Path(path).stem)
        overlap = sorted(words(q) & ident)
        tier = "named" if len(overlap) >= 2 else ("partial" if overlap else "paraphrase")
        rows.append({"id": f"W{i:02d}", "set": "A", "question": q, "gold_path": path, "gold_symbol": sym,
                     "gold_start": n.lineno, "gold_end": n.end_lineno, "tier": tier, "overlap_words": overlap})
    dropped = []
    if extra_json:
        keep, dropped = fold_in(checkout, extra_json, {(r["gold_path"], r["gold_symbol"]) for r in rows})
        for j, (path, sym, q, qid) in enumerate(keep, 31):
            n = [x for x in defs(Path(checkout) / path) if x.name == sym][0]
            ident = words(sym) | words(Path(path).stem)
            overlap = sorted(words(q) & ident)
            rows.append({"id": f"W{j:02d}", "set": "B", "from_pull_run": qid, "question": q, "gold_path": path, "gold_symbol": sym,
                         "gold_start": n.lineno, "gold_end": n.end_lineno,
                         "tier": "named" if len(overlap) >= 2 else ("partial" if overlap else "paraphrase"), "overlap_words": overlap})
        json.dump(dropped, open(Path(out).with_name("questions_dropped.json"), "w"), indent=1)
    with open(out, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    from collections import Counter
    print(len(rows), "questions;", dict(Counter(r["set"] for r in rows)), dict(Counter(r["tier"] for r in rows)), "tiers;",
          len(dropped), "dropped; every gold is a function defined exactly once in the whole checkout")


if __name__ == "__main__":
    main(*sys.argv[1:4])
