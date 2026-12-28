"""Lab 4.1: Deterministic checks plus an LLM-as-judge.

Run:  python phase-4-evals-guardrails/lab_4_1_evals.py --mock
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import MockModel, get_model, mock_enabled, text  # noqa: E402

CASES = [
    {"q": "What is 19 + 23?", "must_contain": "42"},
    {"q": "What is the capital of France?", "must_contain": "Paris"},
    {"q": "Name one benefit of evals.", "must_contain": "regressions"},
]
ANSWERS = {"What is 19 + 23?": "19 + 23 = 42.",
           "What is the capital of France?": "Paris.",
           "Name one benefit of evals.": "They catch regressions when you change a prompt."}


def agent_under_test(question: str) -> str:
    model = MockModel([text(ANSWERS[question])]) if mock_enabled() else get_model([])
    return model.complete([{"role": "user", "content": question}]).content or ""


def deterministic_check(answer: str, must_contain: str) -> bool:
    return must_contain.lower() in answer.lower()


JUDGE_PROMPT = """Grade the answer from 1 to 5 for correctness and clarity.
Reply as JSON: {"score": <int>, "reason": "<short>"}"""


def llm_judge(question: str, answer: str, case_index: int) -> dict:
    judge = MockModel([text(['{"score": 5, "reason": "correct and short"}',
                             '{"score": 5, "reason": "correct"}',
                             '{"score": 4, "reason": "correct, a little terse"}'][case_index])]) \
        if mock_enabled() else get_model([])
    raw = judge.complete([{"role": "system", "content": JUDGE_PROMPT},
                          {"role": "user", "content": f"Question: {question}\nAnswer: {answer}"}], json_mode=True).content
    # TWEAK & TEST: change the rubric to punish answers longer than 20 words and compare scores.
    return json.loads(raw)


def run_evals() -> list[dict]:
    rows = []
    for i, case in enumerate(CASES):
        answer = agent_under_test(case["q"])
        exact = deterministic_check(answer, case["must_contain"])
        judged = llm_judge(case["q"], answer, i)
        rows.append({"q": case["q"], "answer": answer, "exact": exact, "judge": judged["score"]})
        print(f"[{'PASS' if exact else 'FAIL'}] {case['q']:32} judge={judged['score']}/5  answer={answer}")
    passed = sum(r["exact"] for r in rows)
    avg = sum(r["judge"] for r in rows) / len(rows)
    print(f"Exact checks: {passed}/{len(rows)} passed. Average judge score: {avg:.1f}/5")
    return rows


if __name__ == "__main__":
    run_evals()
