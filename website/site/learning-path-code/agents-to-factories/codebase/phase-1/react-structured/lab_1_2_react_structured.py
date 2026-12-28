"""Lab 1.2: ReAct (reason, act, observe) with a structured, validated final answer.

Run:  python phase-1-basic-agents/lab_1_2_react_structured.py --mock
"""
import json
import sys
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import get_model, text  # noqa: E402

PRICES = {"kopi": 1.4, "teh": 1.6, "kaya toast": 2.2}  # a tiny local "database"


def lookup_price(item: str) -> str:
    price = PRICES.get(item.strip().lower())
    return f"{price:.2f}" if price is not None else f"unknown item: {item}"


class FinalAnswer(BaseModel):
    """The shape we force the final answer into, so code can use it safely."""
    answer: str
    total_sgd: float = Field(ge=0)
    items: list[str]


SYSTEM = """You are a ReAct agent. Reply with ONE JSON object per turn, nothing else.
To act:   {"thought": "...", "action": "lookup_price", "action_input": "kopi"}
To finish: {"thought": "...", "final": {"answer": "...", "total_sgd": 3.0, "items": ["kopi", "teh"]}}
Items available: kopi, teh, kaya toast."""

MOCK_SCRIPT = [
    text('{"thought": "I need the kopi price", "action": "lookup_price", "action_input": "kopi"}'),
    text('{"thought": "Now the teh price", "action": "lookup_price", "action_input": "teh"}'),
    # TWEAK & TEST: break this JSON (for example total_sgd: "three") and watch validation fail.
    text('{"thought": "1.40 + 1.60 = 3.00", "final": {"answer": "Kopi and teh cost 3.00 SGD", "total_sgd": 3.0, "items": ["kopi", "teh"]}}'),
]


def run(question: str, max_steps: int = 6) -> FinalAnswer | None:
    model = get_model(MOCK_SCRIPT)
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    for step in range(1, max_steps + 1):
        raw = model.complete(messages, json_mode=True).content or ""
        messages.append({"role": "assistant", "content": raw})
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            messages.append({"role": "user", "content": "Observation: that was not valid JSON. Try again."})
            continue
        print(f"[step {step}] Thought: {data.get('thought')}")
        if "final" in data:
            try:
                return FinalAnswer.model_validate(data["final"])
            except ValidationError as err:
                messages.append({"role": "user", "content": f"Observation: final answer invalid: {err.errors()[0]['msg']}"})
                continue
        print(f"[step {step}] Action: {data.get('action')}({data.get('action_input')})")
        observation = lookup_price(str(data.get("action_input", "")))
        print(f"[step {step}] Observation: {observation}")
        messages.append({"role": "user", "content": f"Observation: {observation}"})
    return None


if __name__ == "__main__":
    result = run("How much are a kopi and a teh together?")
    print("Structured answer:", result.model_dump() if result else "no valid answer")
