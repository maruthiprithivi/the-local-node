"""Lab 2.2: Sandboxed tool execution and permissions.

Run:  python phase-2-agent-harness/lab_2_2_sandbox_permissions.py --mock
"""
import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.llm import get_model, schema, text, tools as parallel  # noqa: E402

WORKSPACE = Path(__file__).resolve().parent / "workspace"
WORKSPACE.mkdir(exist_ok=True)
(WORKSPACE / "hello.txt").write_text("hello from the sandbox\n")

ALLOWED_COMMANDS = {"ls", "cat", "wc"}        # whitelist
NEEDS_APPROVAL = {"write_file"}               # writes ask a human first
AUTO_APPROVE = "--mock" in sys.argv           # in mock mode, approve writes automatically
# TWEAK & TEST: set AUTO_APPROVE = False and run with --mock to see a write get denied.


def safe_path(name: str) -> Path | None:
    """Resolve a path and refuse anything that escapes the workspace."""
    p = (WORKSPACE / name).resolve()
    return p if p == WORKSPACE or WORKSPACE in p.parents else None


def run_command(command: str) -> str:
    parts = shlex.split(command)
    if not parts or parts[0] not in ALLOWED_COMMANDS:
        return f"DENIED: '{parts[0] if parts else command}' is not in the whitelist {sorted(ALLOWED_COMMANDS)}"
    for arg in parts[1:]:
        if not arg.startswith("-") and safe_path(arg) is None:
            return f"DENIED: path '{arg}' is outside the workspace"
    out = subprocess.run(parts, cwd=WORKSPACE, capture_output=True, text=True, timeout=5)
    return (out.stdout + out.stderr).strip() or "(no output)"


def write_file(name: str, content: str) -> str:
    if safe_path(name) is None:
        return f"DENIED: path '{name}' is outside the workspace"
    if name in () or "write_file" in NEEDS_APPROVAL:
        ok = AUTO_APPROVE or input(f"Allow write to {name}? [y/N] ").strip().lower() == "y"
        if not ok:
            return "DENIED: the human did not approve this write"
    safe_path(name).write_text(content)
    return f"wrote {len(content)} chars to {name}"


TOOLS = {"run_command": run_command, "write_file": write_file}
TOOL_SCHEMAS = [
    schema("run_command", "Run a whitelisted shell command in the workspace.", {"command": {"type": "string"}}, ["command"]),
    schema("write_file", "Write a file in the workspace (needs approval).",
           {"name": {"type": "string"}, "content": {"type": "string"}}, ["name", "content"]),
]

MOCK_SCRIPT = [
    parallel(("run_command", {"command": "ls"}),
             ("run_command", {"command": "rm -rf /"}),
             ("run_command", {"command": "cat ../../etc/passwd"}),
             ("write_file", {"name": "notes.txt", "content": "sandbox works"})),
    text("Listed the workspace and wrote notes.txt. The rm command and the path escape were denied."),
]


def run(task: str, max_steps: int = 5) -> str:
    model = get_model(MOCK_SCRIPT)
    messages = [{"role": "system", "content": "You work inside a sandboxed workspace."},
                {"role": "user", "content": task}]
    for step in range(1, max_steps + 1):
        reply = model.complete(messages, TOOL_SCHEMAS)
        messages.append(reply.as_message())
        if not reply.tool_calls:
            return reply.content or ""
        for call in reply.tool_calls:
            result = TOOLS.get(call.name, lambda **_: "unknown tool")(**call.arguments)
            print(f"[step {step}] {call.name}({call.arguments}) -> {result}")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    return "Stopped: max_steps."


if __name__ == "__main__":
    print("Answer:", run("List the workspace, then write notes.txt."))
