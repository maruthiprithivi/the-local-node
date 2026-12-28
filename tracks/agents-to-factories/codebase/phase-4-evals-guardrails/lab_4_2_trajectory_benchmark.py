"""Lab 4.2: Trajectory checks and a tiny benchmark harness.

Run:  python phase-4-evals-guardrails/lab_4_2_trajectory_benchmark.py --mock
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.llm import MockModel, get_model, mock_enabled, schema, text, tool  # noqa: E402

BENCH = Path(__file__).resolve().parent / ".bench"

# Each task: a buggy file, the fixed content a good agent writes, and a test.
TASKS = [
    {"name": "add", "buggy": "def add(a, b):\n    return a - b\n", "fixed": "def add(a, b):\n    return a + b\n",
     "test": "from solution import add\nassert add(2, 3) == 5\n"},
    {"name": "greet", "buggy": "def greet(n):\n    return 'hi'\n", "fixed": "def greet(n):\n    return 'hi ' + n\n",
     "test": "from solution import greet\nassert greet('Sam') == 'hi Sam'\n"},
    {"name": "double", "buggy": "def double(x):\n    return x\n", "fixed": "def double(x):\n    return x\n",
     "test": "from solution import double\nassert double(4) == 8\n"},   # this agent "forgets" to fix it
]


def run_agent(task: dict, folder: Path) -> list[str]:
    """A tiny coding agent. Returns its trajectory: the list of tools it used, in order."""
    skip_tests = task["name"] == "double"
    script = [tool("read_file", {"name": "solution.py"})]
    if not skip_tests:
        script.append(tool("run_tests", {}))
    script += [tool("write_file", {"name": "solution.py", "content": task["fixed"]}),
               tool("run_tests", {}), text("Fixed.")]
    model = MockModel(script) if mock_enabled() else get_model([])
    schemas = [schema("read_file", "Read a file.", {"name": {"type": "string"}}, ["name"]),
               schema("write_file", "Write a file.", {"name": {"type": "string"}, "content": {"type": "string"}}, ["name", "content"]),
               schema("run_tests", "Run the task tests.")]
    messages = [{"role": "user", "content": "Fix solution.py so the tests pass."}]
    trajectory = []
    for _ in range(8):
        reply = model.complete(messages, schemas)
        messages.append(reply.as_message())
        if not reply.tool_calls:
            break
        for call in reply.tool_calls:
            trajectory.append(call.name)
            if call.name == "write_file":
                (folder / call.arguments["name"]).write_text(call.arguments["content"])
                result = "written"
            elif call.name == "read_file":
                result = (folder / call.arguments["name"]).read_text()
            else:
                result = "PASS" if run_tests(folder) else "FAIL"
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    return trajectory


def run_tests(folder: Path) -> bool:
    import subprocess
    # -B: never reuse a cached .pyc, so a fix written in the same second is always picked up
    p = subprocess.run([sys.executable, "-B", "test_solution.py"], cwd=folder, capture_output=True, text=True)
    return p.returncode == 0


def grade_trajectory(traj: list[str]) -> bool:
    """Process check: the agent must run the tests before its first edit."""
    return "run_tests" in traj and "write_file" in traj and traj.index("run_tests") < traj.index("write_file")


if __name__ == "__main__":
    solved = good_paths = 0
    for task in TASKS:
        folder = BENCH / task["name"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "solution.py").write_text(task["buggy"])
        (folder / "test_solution.py").write_text(task["test"])
        traj = run_agent(task, folder)
        ok, path_ok = run_tests(folder), grade_trajectory(traj)
        solved, good_paths = solved + ok, good_paths + path_ok
        # TWEAK & TEST: make grade_trajectory also require a final run_tests after the edit.
        print(f"[{'PASS' if ok else 'FAIL'}] {task['name']:7} tests | path {'ok ' if path_ok else 'bad'} | {' > '.join(traj)}")
    print(f"Benchmark: {solved}/{len(TASKS)} solved, {good_paths}/{len(TASKS)} with a sound trajectory")
