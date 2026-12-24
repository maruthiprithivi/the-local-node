"""BL-0211 stale-memory plan: one memory per target function, six kinds of change, built and dry-run on a scratch copy BEFORE the live run touches
Loom's remote, so a target whose edit cannot apply is replaced up front (never forced, never dropped silently afterwards).
Kinds (rules fixed in PLAN.md): rename, signature, delete = Loom should flag; body = positive control (a real edit of the target); noop
(comment/blank-line only) and bystander (a different function in the same file changes) = Loom should leave the memory `fresh`."""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

import change_harness as ch

KINDS = ("rename", "signature", "delete", "body", "noop", "bystander")
EXPECT_FLAG = {"rename": True, "signature": True, "delete": True, "body": True, "noop": False, "bystander": False}


def apply_edit(repo: Path, kind: str, target: dict, avoid: frozenset = frozenset()) -> dict:
    if kind == "bystander":
        return ch.bystander(repo, target, avoid)
    return getattr(ch, kind)(repo, target)


def build_plan(repo: Path, per_kind: int, exclude: set, seed: str = "bl0211", per_path: int = 3, min_len: int = 6, accept=None) -> tuple[list[dict], list[dict]]:
    """Returns (plan, replaced): plan = [{kind, name, path}] in application order; replaced = candidates skipped with the reason."""
    cands = ch.candidates(repo, exclude=exclude, min_len=min_len)
    if accept is not None:  # e.g. only functions Loom has actually indexed (75 files are excluded from the index by its default rules)
        cands = [c for c in cands if accept(c)]
    order = ch.pick(cands, len(cands), seed, per_path=per_path)
    need = {k: per_kind for k in KINDS}
    plan, replaced = [], []
    kinds = list(KINDS)
    i = 0
    for c in order:
        if not any(need.values()):
            break
        while need[kinds[i % len(kinds)]] == 0:
            i += 1
        kind = kinds[i % len(kinds)]
        avoid = frozenset(p["name"] for p in plan) | {c["name"]}
        with tempfile.TemporaryDirectory() as d:
            scratch = Path(d) / "r"
            shutil.copytree(repo, scratch, ignore=shutil.ignore_patterns(".git"))
            try:  # earlier planned edits first, so the dry run sees the same text the live run will
                for p in plan:
                    apply_edit(scratch, p["kind"], p, avoid)
                apply_edit(scratch, kind, c, avoid)
            except (ValueError, OSError) as e:
                replaced.append({"name": c["name"], "path": c["path"], "kind": kind, "reason": str(e)[:200]})
                continue
        plan.append({"kind": kind, "name": c["name"], "path": c["path"]})
        need[kind] -= 1
        i += 1
    short = {k: v for k, v in need.items() if v}
    if short:
        raise RuntimeError(f"not enough applicable targets for kinds {short}")
    return plan, replaced
