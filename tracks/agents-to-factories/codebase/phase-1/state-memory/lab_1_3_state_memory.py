"""Lab 1.3: State and memory. Session history on disk plus long-term facts.

Run twice:  python phase-1-basic-agents/lab_1_3_state_memory.py --mock
State lives in phase-1-basic-agents/.state/ (delete that folder to start fresh).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import get_model, schema, text, tool  # noqa: E402

STATE = Path(__file__).resolve().parent / ".state"
SESSION = STATE / "session.json"   # short-term: this conversation
MEMORY = STATE / "memory.json"     # long-term: facts that outlive the conversation


def load(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def save(path: Path, data) -> None:
    STATE.mkdir(exist_ok=True)
    path.write_text(json.dumps(data, indent=2))


def remember(key: str, value: str) -> str:
    mem = load(MEMORY, {})
    mem[key] = value
    save(MEMORY, mem)
    return f"remembered {key} = {value}"


def recall(key: str) -> str:
    return str(load(MEMORY, {}).get(key, f"nothing stored for {key}"))


TOOLS = {"remember": remember, "recall": recall}
TOOL_SCHEMAS = [
    schema("remember", "Store a long-term fact.", {"key": {"type": "string"}, "value": {"type": "string"}}, ["key", "value"]),
    schema("recall", "Look up a long-term fact.", {"key": {"type": "string"}}, ["key"]),
]


def mock_script(turn: int):
    if turn == 1:
        return [tool("remember", {"key": "name", "value": "Maruthi"}), text("Nice to meet you, Maruthi. I saved your name.")]
    # Later turns: the model checks long-term memory before answering.
    return [tool("recall", {"key": "name"}), lambda m: text(f"Welcome back, {m[-1]['content']}.")]


def chat(user_text: str) -> str:
    history = load(SESSION, [])                      # reload short-term state from disk
    turn = 1 + sum(1 for m in history if m["role"] == "user")
    model = get_model(mock_script(turn))
    history.append({"role": "user", "content": user_text})
    for _ in range(5):
        reply = model.complete(history, TOOL_SCHEMAS)
        history.append(reply.as_message())
        if not reply.tool_calls:
            save(SESSION, history)
            return reply.content or ""
        for call in reply.tool_calls:
            result = TOOLS[call.name](**call.arguments)
            print(f"[turn {turn}] {call.name}({call.arguments}) -> {result}")
            history.append({"role": "tool", "tool_call_id": call.id, "content": result})
    save(SESSION, history)
    return "Stopped."


if __name__ == "__main__":
    first_run = not SESSION.exists()
    # TWEAK & TEST: delete .state/session.json only, rerun, and see long-term memory survive.
    print("Agent:", chat("Hi, my name is Maruthi." if first_run else "Do you remember me?"))
    print("Session messages on disk:", len(load(SESSION, [])))
    print("Long-term memory on disk:", load(MEMORY, {}))
