"""Lab 5.4: Knowledge factory. Plan, research in parallel, write, check citations.

Run:  python phase-5-factories/lab_5_4_knowledge_factory.py --mock
"""
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import MockModel, get_model, mock_enabled, text  # noqa: E402

HERE = Path(__file__).resolve().parent
SOURCES = HERE / "sources"
OUT = HERE / ".knowledge"
MAX_ROUNDS = 2   # TWEAK & TEST: set to 1 and see the uncited sentence survive.


def ask(role: str, prompt: str, mock_reply: str) -> str:
    model = MockModel([text(mock_reply)]) if mock_enabled() else get_model([])
    return model.complete([{"role": "system", "content": f"You are the {role}."},
                           {"role": "user", "content": prompt}]).content or ""


def plan(question: str) -> list[str]:
    raw = ask("planner", question, "what is a harness\nwhy evals matter")
    return [line.strip() for line in raw.splitlines() if line.strip()]


def research(sub_question: str) -> str:
    """Worker: reads local sources and writes a note file with the source name."""
    hits = []
    for src in sorted(SOURCES.glob("*.md")):
        for line in src.read_text().splitlines():
            if any(w in line.lower() for w in sub_question.lower().split() if len(w) > 4):
                hits.append(f"{line.strip()} [{src.name}]")
    note = "\n".join(hits[:2]) or f"no source found for {sub_question}"
    OUT.mkdir(exist_ok=True)
    (OUT / f"note-{sub_question.replace(' ', '-')}.md").write_text(note)
    print(f"   [worker] {sub_question}: {len(hits)} matching lines")
    return note


def write(question: str, notes: list[str], round_no: int) -> str:
    drafts = {
        1: "A harness is the code around a model [harness.md]. Evals catch regressions. Agents use tools [tools.md].",
        2: "A harness is the code around a model [harness.md]. Evals catch regressions [evals.md]. Agents use tools [tools.md].",
    }
    return ask("writer", f"Question: {question}\nNotes:\n" + "\n".join(notes), drafts[round_no])


def check_citations(draft: str) -> list[str]:
    """Every sentence must cite an existing source file."""
    problems = []
    for sentence in [s.strip() for s in re.split(r"(?<=[.!?])\s+", draft) if s.strip()]:
        cites = re.findall(r"\[([^\]]+\.md)\]", sentence)
        if not cites:
            problems.append(f"no citation: {sentence}")
        elif any(not (SOURCES / c).exists() for c in cites):
            problems.append(f"unknown source: {sentence}")
    return problems


def factory(question: str) -> str:
    subs = plan(question)
    print("[planner]", subs)
    with ThreadPoolExecutor(len(subs)) as pool:
        notes = list(pool.map(research, subs))
    draft = ""
    for round_no in range(1, MAX_ROUNDS + 1):
        draft = write(question, notes, round_no)
        problems = check_citations(draft)
        print(f"[round {round_no}] checker found {len(problems)} problem(s)")
        for p in problems:
            print("   ", p)
        if not problems:
            break
        notes.append("CHECKER: fix these: " + "; ".join(problems))
    OUT.mkdir(exist_ok=True)
    (OUT / "brief.md").write_text(draft)
    return draft


if __name__ == "__main__":
    print("Brief:", factory("How do harnesses and evals help agents?"))
