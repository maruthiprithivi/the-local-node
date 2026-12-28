"""Lab 4.3: Cost, latency and safety guardrails.

Run:  python phase-4-evals-guardrails/lab_4_3_guardrails.py --mock
"""
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.llm import get_model, schema, text, tools as parallel  # noqa: E402

PRICE_PER_1K = {"input": 0.0004, "output": 0.0016}   # illustration, USD per 1K tokens
TOKEN_BUDGET = 400        # TWEAK & TEST: lower to 100 and watch the budget guardrail stop the run.
MAX_OUTPUT_CHARS = 200
SECRET = re.compile(r"(sk-[A-Za-z0-9]{8,}|password\s*=)", re.I)


def estimate(s: str) -> int:
    return max(1, len(s) // 4)


def read_file(path: str) -> str:
    if path.startswith("/") or ".." in path:
        return "BLOCKED"
    return "log line " * 80   # a long file, to exercise the output cap


TOOLS = {"read_file": read_file}
SCHEMAS = [schema("read_file", "Read a file.", {"path": {"type": "string"}}, ["path"])]

MOCK_SCRIPT = [
    parallel(("read_file", {"path": "app.log"}),
             ("read_file", {"path": "../../.env"}),
             ("read_file", {"path": "config?password=hunter2"})),
    text("Read app.log. Two requests were blocked by guardrails."),
]


def guard_input(args: dict) -> str | None:
    joined = " ".join(str(v) for v in args.values())
    if SECRET.search(joined):
        return "BLOCKED: arguments look like they contain a secret"
    if any(str(v).startswith("/") or ".." in str(v) for v in args.values()):
        return "BLOCKED: path outside the workspace"
    return None


def guard_output(result: str) -> str:
    return result if len(result) <= MAX_OUTPUT_CHARS else result[:MAX_OUTPUT_CHARS] + " ...[truncated]"


def run(task: str) -> str:
    model = get_model(MOCK_SCRIPT)
    messages = [{"role": "system", "content": "You inspect logs."}, {"role": "user", "content": task}]
    used, cost = 0, 0.0
    for step in range(1, 6):
        t0 = time.time()
        reply = model.complete(messages, SCHEMAS)
        latency = time.time() - t0
        in_tok = sum(estimate(str(m.get("content") or "")) for m in messages)
        out_tok = estimate(reply.content or str([c.arguments for c in reply.tool_calls]))
        used += in_tok + out_tok
        cost += in_tok / 1000 * PRICE_PER_1K["input"] + out_tok / 1000 * PRICE_PER_1K["output"]
        print(f"[step {step}] in~{in_tok} out~{out_tok} tokens, {latency * 1000:.0f} ms, total {used} tokens, ~USD {cost:.5f}")
        if used > TOKEN_BUDGET:
            return f"Stopped by budget guardrail at {used} tokens."
        messages.append(reply.as_message())
        if not reply.tool_calls:
            return reply.content or ""
        for call in reply.tool_calls:
            blocked = guard_input(call.arguments)
            result = blocked or guard_output(TOOLS[call.name](**call.arguments))
            shown = result[:40] + (" ..." + result[-15:] if len(result) > 55 else "")
            print(f"   {call.name}({call.arguments}) -> {shown}")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    return "Stopped: max steps."


if __name__ == "__main__":
    print("Answer:", run("Check app.log for errors."))
