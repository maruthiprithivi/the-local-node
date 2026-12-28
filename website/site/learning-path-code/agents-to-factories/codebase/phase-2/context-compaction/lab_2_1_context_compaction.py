"""Lab 2.1: Context window and compaction.

Run:  python phase-2-agent-harness/lab_2_1_context_compaction.py --mock
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import get_model, schema, text, tool  # noqa: E402

BUDGET_TOKENS = 120  # TWEAK & TEST: raise to 400 and watch compaction stop happening.

NOTES = {f"note{i}": f"Note {i}: " + ("agent harness details " * 12) for i in range(1, 5)}


def read_note(name: str) -> str:
    return NOTES.get(name, f"no note called {name}")


TOOLS = {"read_note": read_note}
TOOL_SCHEMAS = [schema("read_note", "Read a note by name.", {"name": {"type": "string"}}, ["name"])]

MOCK_SCRIPT = [
    tool("read_note", {"name": "note1"}),
    tool("read_note", {"name": "note2"}),
    tool("read_note", {"name": "note3"}),
    tool("read_note", {"name": "note4"}),
    text("Summary: all four notes describe agent harness details."),
]
MOCK_SUMMARY = [text("The user asked for a summary. Notes 1 to 3 were read and all discuss agent harness details.")]


def estimate_tokens(messages: list) -> int:
    """Rough estimate: about 4 characters per token."""
    return sum(len(str(m.get("content") or "")) for m in messages) // 4


def compact(model, messages: list, keep_recent: int = 2) -> list:
    """Replace older turns with one summary, keeping the system prompt, the task and recent turns."""
    head, task, middle, recent = messages[:1], messages[1:2], messages[2:-keep_recent], messages[-keep_recent:]
    # Never split an assistant tool call from its tool results: move the cut back if needed.
    while recent and recent[0]["role"] == "tool" and middle:
        recent.insert(0, middle.pop())
    if not middle:
        return messages
    summary = model.complete([
        {"role": "system", "content": "Summarize this agent history in two sentences. Keep facts and the goal."},
        {"role": "user", "content": str(middle)},
    ]).content
    print(f"   compacted {len(middle)} older messages into 1 summary")
    return head + task + [{"role": "system", "content": f"Summary of earlier work: {summary}"}] + recent


def run(task: str, max_steps: int = 8) -> str:
    model = get_model(MOCK_SCRIPT)
    summarizer = get_model(MOCK_SUMMARY * 4)
    messages = [{"role": "system", "content": "You summarize notes. Read them one by one."},
                {"role": "user", "content": task}]
    for step in range(1, max_steps + 1):
        size = estimate_tokens(messages)
        print(f"[step {step}] context ~{size} tokens, {len(messages)} messages")
        if size > BUDGET_TOKENS:
            messages = compact(summarizer, messages)
            print(f"   after compaction ~{estimate_tokens(messages)} tokens, {len(messages)} messages")
        reply = model.complete(messages, TOOL_SCHEMAS)
        messages.append(reply.as_message())
        if not reply.tool_calls:
            return reply.content or ""
        for call in reply.tool_calls:
            result = TOOLS[call.name](**call.arguments)
            print(f"   read {call.arguments.get('name')} ({len(result)} chars)")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    return "Stopped: max_steps."


if __name__ == "__main__":
    print("Answer:", run("Read all notes and summarize them."))
