"""Lab 3.3: Shared state (a blackboard) and a coordinator.

Run:  python phase-3-multi-agent/lab_3_3_shared_state_coordinator.py --mock
"""
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import MockModel, get_model, mock_enabled, text  # noqa: E402


class Blackboard:
    """Shared state. The lock makes each read-modify-write atomic."""
    def __init__(self):
        self.data, self.lock = {}, threading.Lock()

    def write(self, key: str, value) -> None:
        with self.lock:
            self.data[key] = value

    def read(self, key: str, default=None):
        with self.lock:
            return self.data.get(key, default)


FINDINGS = {"tools": "Tools are plain functions.", "memory": "Memory is the message list plus files.",
            "evals": "Evals grade answers and paths."}


def research_worker(topic: str, board: Blackboard) -> None:
    model = MockModel([text(FINDINGS[topic])]) if mock_enabled() else get_model([])
    finding = model.complete([{"role": "user", "content": f"Research {topic}"}]).content
    board.write(f"finding:{topic}", finding)       # per-worker keys: no overwriting each other
    print(f"   [worker:{topic}] wrote finding:{topic}")
    # TWEAK & TEST: change the key to "finding" for every worker and see the last one win.


def coordinator(goal: str, board: Blackboard, max_rounds: int = 3) -> str:
    plan = ["tools", "memory", "evals"]
    board.write("plan", plan)
    print(f"[coordinator] plan: {plan}")
    for round_no in range(1, max_rounds + 1):
        todo = [t for t in board.read("plan") if board.read(f"finding:{t}") is None]
        if not todo:
            break
        print(f"[coordinator] round {round_no}: assigning {todo}")
        threads = [threading.Thread(target=research_worker, args=(t, board)) for t in todo]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
    findings = [board.read(f"finding:{t}") for t in plan]
    writer = MockModel([text("Agents need tools, memory and evals: " + " ".join(findings))]) \
        if mock_enabled() else get_model([])
    return writer.complete([{"role": "user", "content": f"Write a brief for: {goal}. Findings: {findings}"}]).content


if __name__ == "__main__":
    board = Blackboard()
    print("Brief:", coordinator("how agents work", board))
    print("Blackboard keys:", sorted(board.data))
