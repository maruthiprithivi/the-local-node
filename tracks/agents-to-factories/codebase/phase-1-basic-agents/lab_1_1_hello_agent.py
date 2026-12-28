"""Lab 1.1: Hello World agent. A raw tool-calling loop in plain Python.

Run:  python phase-1-basic-agents/lab_1_1_hello_agent.py --mock
Live: python phase-1-basic-agents/lab_1_1_hello_agent.py "What is 19 + 23?"
"""
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.llm import get_model, schema, text, tool  # noqa: E402


# --- Two tiny local tools: ordinary Python functions -------------------------
def add(a: float, b: float) -> str:
    return str(a + b)


def now_in_singapore() -> str:
    return datetime.now(ZoneInfo("Asia/Singapore")).strftime("%Y-%m-%d %H:%M:%S SGT")


TOOLS = {"add": add, "now_in_singapore": now_in_singapore}

# What we tell the model about the tools. The model never runs them itself;
# it only asks us to, by name and with arguments.
TOOL_SCHEMAS = [
    schema("add", "Add two numbers.", {"a": {"type": "number"}, "b": {"type": "number"}}, ["a", "b"]),
    schema("now_in_singapore", "Return the current date and time in Singapore."),
]

# TWEAK & TEST: change this script to make the mock model call tools in a different order.
MOCK_SCRIPT = [
    tool("add", {"a": 19, "b": 23}),
    tool("now_in_singapore"),
    text("19 + 23 = 42, and I checked the time in Singapore for you."),
]


# --- The agent loop: the whole "harness" ------------------------------------
def run(question: str, max_steps: int = 6) -> str:
    model = get_model(MOCK_SCRIPT)
    messages = [
        {"role": "system", "content": "You are a small agent. Use tools when they help. Answer briefly."},
        {"role": "user", "content": question},
    ]
    for step in range(1, max_steps + 1):
        reply = model.complete(messages, TOOL_SCHEMAS)
        messages.append(reply.as_message())          # keep history so the model "remembers"
        if not reply.tool_calls:                     # no tool request means final answer
            return reply.content or ""
        for call in reply.tool_calls:
            print(f"[step {step}] model asks: {call.name}({call.arguments})")
            try:
                result = TOOLS[call.name](**call.arguments)
            except Exception as err:                 # send errors back so the model can recover
                result = f"Error: {err}"
            print(f"[step {step}] tool returns: {result}")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": str(result)})
        # TWEAK & TEST: set max_steps=1 in __main__ and watch the loop stop early.
    return "Stopped: reached max_steps without a final answer."


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--mock"]
    q = " ".join(args) or "What is 19 + 23, and what time is it in Singapore?"
    print("Answer:", run(q))
