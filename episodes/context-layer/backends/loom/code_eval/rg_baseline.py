"""ripgrep baseline for "where is X" questions (BL-0211). Drafted by the local Qwen3.8 model, reviewed and fixed by hand
(rg prints ./ paths; ignore files must not hide tracked files). Rules are fixed before any run: terms = question words minus function
words; each tracked text file ranks by (distinct terms matched, total hits, path); top 5 files; context = matching lines +-2."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

STOP: frozenset[str] = frozenset({
    "a", "an", "and", "any", "are", "as", "at", "be", "been", "by", "can",
    "do", "does", "for", "from", "given", "has", "have", "how", "if", "in",
    "into", "is", "it", "its", "of", "on", "one", "or", "so", "than", "that",
    "the", "their", "there", "this", "to", "turn", "turns", "we", "what",
    "when", "where", "which", "while", "with", "without", "your",
})

_TEXT_SUFFIXES: frozenset[str] = frozenset({
    ".py", ".sh", ".md", ".txt", ".json", ".yaml", ".yml", ".toml",
    ".js", ".ts", ".mjs", ".cfg", ".ini",
})


def _rg_bin() -> str:
    """Return path to the rg binary or raise RuntimeError."""
    path = shutil.which("rg")
    if path is None:
        raise RuntimeError("rg not found")
    return path


def terms(question: str) -> list[str]:
    """Extract ranked search terms from a question string."""
    seen: set[str] = set()
    out: list[str] = []
    for tok in re.split(r"[^0-9a-zA-Z]+", question.lower()):
        if not tok or tok in STOP or len(tok) < 3:
            continue
        if tok in seen:
            continue
        seen.add(tok)
        out.append(tok)
    return out


CODE_SUFFIXES: frozenset[str] = frozenset({".py", ".sh", ".js", ".ts", ".mjs"})


def text_files(repo: Path, code_only: bool = False) -> list[str]:
    """Relative paths of tracked text files; code_only keeps only source files (the fairer grep a developer would run)."""
    proc = subprocess.run(
        ["git", "-C", str(repo), "ls-files"],
        capture_output=True,
        text=True,
        check=True,
    )
    files: list[str] = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        p = Path(line)
        if p.suffix.lower() in (CODE_SUFFIXES if code_only else _TEXT_SUFFIXES):
            files.append(line)
    return files


def rank_files(repo: Path, question: str, k: int = 5, code_only: bool = False) -> list[dict]:
    """Rank text files by term matches for the question."""
    ts = terms(question)
    if not ts:
        return []
    allowed = set(text_files(repo, code_only))
    rg = _rg_bin()
    per_term: dict[str, dict[str, int]] = {}
    for t in ts:
        proc = subprocess.run(
            [rg, "-i", "-F", "-c", "--no-messages", "--no-ignore", "-e", t, "."],
            cwd=str(repo),
            capture_output=True,
            text=True,
        )
        counts: dict[str, int] = {}
        for line in proc.stdout.splitlines():
            if ":" not in line:
                continue
            path, _, count = line.rpartition(":")
            path = path.strip()
            if path.startswith("./"):
                path = path[2:]
            if path not in allowed:
                continue
            try:
                counts[path] = counts.get(path, 0) + int(count)
            except ValueError:
                continue
        per_term[t] = counts

    stats: dict[str, dict] = {}
    for path in allowed:
        n_terms = 0
        n_hits = 0
        for t in ts:
            c = per_term[t].get(path, 0)
            if c > 0:
                n_terms += 1
                n_hits += c
        if n_terms == 0:
            continue
        stats[path] = {"path": path, "n_terms": n_terms, "n_hits": n_hits}

    ranked = sorted(
        stats.values(),
        key=lambda d: (-d["n_terms"], -d["n_hits"], d["path"]),
    )
    return ranked[:k]


def context_text(
    repo: Path,
    question: str,
    paths: list[str],
    before: int = 2,
    after: int = 2,
) -> str:
    """Build context text with matching lines for the given paths."""
    ts = terms(question)
    if not ts or not paths:
        return ""
    rg = _rg_bin()
    parts: list[str] = []
    for p in paths:
        args = [rg, "-i", "-F", "-n", f"-B{before}", f"-A{after}",
                "--no-messages", "--no-heading", "--no-ignore"]
        for t in ts:
            args += ["-e", t]
        args.append(p)
        proc = subprocess.run(args, cwd=str(repo), capture_output=True, text=True)
        body = proc.stdout.rstrip("\n")
        parts.append(f"### {p}\n{body}")
    return "\n".join(parts)


def tokens(text: str) -> int:
    """Estimate token count as characters divided by four."""
    return len(text) // 4


def answer(repo: Path, question: str, k: int = 5, code_only: bool = False) -> dict:
    """Produce the full baseline answer for a question."""
    ts = terms(question)
    top = rank_files(repo, question, k=k, code_only=code_only)
    ctx = context_text(repo, question, [d["path"] for d in top])
    return {
        "terms": ts,
        "top": top,
        "context": ctx,
        "tokens_uncapped": tokens(ctx),
        "tokens_capped": tokens(ctx[:10000]),
    }
