"""Lab 5.1: A deep agent with a todo plan, a filesystem and a subagent.

Run:  python phase-5-factories/lab_5_1_deep_agent.py --mock
Files land in phase-5-factories/.deep_workspace/
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.llm import MockModel, get_model, mock_enabled, schema, text, tool  # noqa: E402

WS = Path(__file__).resolve().parent / ".deep_workspace"
TODOS: list[dict] = []


def write_todos(items: list[str]) -> str:
    TODOS[:] = [{"task": t, "done": False} for t in items]
    return "plan saved: " + "; ".join(items)


def complete_todo(index: int) -> str:
    TODOS[index]["done"] = True
    return f"done: {TODOS[index]['task']}"


def write_file(name: str, content: str) -> str:
    WS.mkdir(exist_ok=True)
    (WS / Path(name).name).write_text(content)       # Path(...).name blocks folder escapes
    return f"wrote {name}"


def research(question: str) -> str:
    """Subagent: its own loop, returns only a short finding to keep the parent's context small."""
    sub = MockModel([text(f"Finding for '{question}': small loops plus files beat one giant prompt.")]) \
        if mock_enabled() else get_model([])
    return sub.complete([{"role": "user", "content": question}]).content


TOOLS = {"write_todos": write_todos, "complete_todo": complete_todo, "write_file": write_file, "research": research}
SCHEMAS = [
    schema("write_todos", "Save the plan.", {"items": {"type": "array", "items": {"type": "string"}}}, ["items"]),
    schema("complete_todo", "Mark a todo done.", {"index": {"type": "integer"}}, ["index"]),
    schema("write_file", "Write a note to the workspace.", {"name": {"type": "string"}, "content": {"type": "string"}}, ["name", "content"]),
    schema("research", "Delegate a question to a research subagent.", {"question": {"type": "string"}}, ["question"]),
]

MOCK_SCRIPT = [
    tool("write_todos", {"items": ["research deep agents", "write notes", "write summary"]}),
    tool("research", {"question": "why do deep agents use files?"}),
    tool("write_file", {"name": "notes.md", "content": "Deep agents keep notes in files, not in the prompt."}),
    tool("complete_todo", {"index": 0}),
    tool("complete_todo", {"index": 1}),
    tool("write_file", {"name": "summary.md", "content": "Plan, research, notes, summary: done."}),
    tool("complete_todo", {"index": 2}),
    text("Finished all three todos. See notes.md and summary.md."),
]


def show_todos() -> None:
    print("   todos: " + " | ".join(("[x] " if t["done"] else "[ ] ") + t["task"] for t in TODOS))


def run(goal: str) -> str:
    model = get_model(MOCK_SCRIPT)
    messages = [{"role": "system", "content": "You are a deep agent. Plan with todos, keep notes in files, delegate research."},
                {"role": "user", "content": goal}]
    for step in range(1, 12):
        reply = model.complete(messages, SCHEMAS)
        messages.append(reply.as_message())
        if not reply.tool_calls:
            return reply.content or ""
        for call in reply.tool_calls:
            result = TOOLS[call.name](**call.arguments)
            print(f"[step {step}] {call.name} -> {result}")
            if TODOS:
                show_todos()
            # TWEAK & TEST: remove write_todos from TOOLS and see the agent lose its plan.
            messages.append({"role": "tool", "tool_call_id": call.id, "content": str(result)})
    return "Stopped."


if __name__ == "__main__":
    print("Answer:", run("Write a short brief on why deep agents use a filesystem."))
    print("Workspace files:", sorted(p.name for p in WS.glob("*")))
