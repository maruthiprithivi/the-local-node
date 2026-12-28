"""Run every lab in --mock mode and check its output.

    python tests/test_all_labs.py          (or: python -m pytest tests -q)
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# lab file, extra args, expected exit code, strings that must appear in stdout
CASES = [
    ("phase-1-basic-agents/lab_1_1_hello_agent.py", [], 0, ["add(", "= 42", "now_in_singapore", "Answer:"]),
    ("phase-1-basic-agents/lab_1_2_react_structured.py", [], 0, ["Action: lookup_price(kopi)", "Observation: 1.60", "'total_sgd': 3.0"]),
    ("phase-1-basic-agents/lab_1_3_state_memory.py", [], 0, ["Agent:", "Long-term memory on disk:"]),
    ("phase-2-agent-harness/lab_2_1_context_compaction.py", [], 0, ["compacted", "Answer: Summary"]),
    ("phase-2-agent-harness/lab_2_2_sandbox_permissions.py", [], 0, ["DENIED: 'rm'", "outside the workspace", "wrote 13 chars"]),
    ("phase-2-agent-harness/lab_2_3_checkpoint_retry_trace.py", [], 0, ["transient error, retry 1", "Answer: The two phrases"]),
    ("phase-2-agent-harness/lab_2_4_agent_skills.py", [], 0, ["[skills] discovered 2 skills", "matt-pocock-tdd", "pstack-adversarial-review"]),
    ("phase-3-multi-agent/lab_3_1_subagents_handoffs.py", [], 0, ["[subagent:researcher]", "[agent:writer] took over", "Final:"]),
    ("phase-3-multi-agent/lab_3_2_parallel_queue.py", [], 0, ["requeue 1/2", "FAILED after 2 retries", "4 results"]),
    ("phase-3-multi-agent/lab_3_3_shared_state_coordinator.py", [], 0, ["[coordinator] plan", "finding:evals", "Brief:"]),
    ("phase-4-evals-guardrails/lab_4_1_evals.py", [], 0, ["Exact checks: 3/3 passed", "Average judge score"]),
    ("phase-4-evals-guardrails/lab_4_2_trajectory_benchmark.py", [], 0, ["Benchmark: 2/3 solved", "path bad"]),
    ("phase-4-evals-guardrails/lab_4_3_guardrails.py", [], 0, ["BLOCKED: path outside", "BLOCKED: arguments look like", "truncated"]),
    ("phase-5-factories/lab_5_1_deep_agent.py", [], 0, ["plan saved", "[x] write summary", "'summary.md'"]),
    ("phase-5-factories/lab_5_2_durable_agent.py", ["--fresh"], 0, ["[step 4/4]", "Job complete"]),
    ("phase-5-factories/lab_5_3_software_factory.py", [], 0, ["[build 1] tests FAIL", "[build 2] tests PASS", "Shipped"]),
    ("phase-5-factories/lab_5_4_knowledge_factory.py", [], 0, ["[round 1] checker found 1", "[round 2] checker found 0", "[evals.md]"]),
]

STATE_DIRS = ["phase-1-basic-agents/.state", "phase-2-agent-harness/.runs", "phase-4-evals-guardrails/.bench",
              "phase-5-factories/.deep_workspace", "phase-5-factories/.durable", "phase-5-factories/.factory",
              "phase-5-factories/.knowledge"]


def run_lab(lab: str, extra: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, lab, "--mock", *extra], cwd=ROOT, capture_output=True, text=True, timeout=60)


def check(lab: str, extra: list[str], code: int, expected: list[str]) -> None:
    p = run_lab(lab, extra)
    assert p.returncode == code, f"{lab} exited {p.returncode}\n{p.stdout}\n{p.stderr}"
    for s in expected:
        assert s in p.stdout, f"{lab}: expected {s!r} in output\n{p.stdout}"


def test_resume_after_crash_2_3():
    lab = "phase-2-agent-harness/lab_2_3_checkpoint_retry_trace.py"
    assert run_lab(lab, []).returncode == 0
    assert run_lab(lab, ["--crash-at", "2"]).returncode == 3
    p = run_lab(lab, ["--resume"])
    assert p.returncode == 0 and "resumed from checkpoint at step 1" in p.stdout
    assert "[step 2] word_count -> 6" in p.stdout, p.stdout


def test_resume_after_crash_5_2():
    lab = "phase-5-factories/lab_5_2_durable_agent.py"
    assert run_lab(lab, ["--fresh"]).returncode == 0
    shutil.rmtree(ROOT / "phase-5-factories/.durable", ignore_errors=True)
    assert run_lab(lab, ["--crash-after", "2"]).returncode == 3
    p = run_lab(lab, [])
    assert p.returncode == 0 and "resuming: 2/4" in p.stdout and "[step 3/4]" in p.stdout, p.stdout


def main() -> int:
    for d in STATE_DIRS:
        shutil.rmtree(ROOT / d, ignore_errors=True)
    passed = 0
    for lab, extra, code, expected in CASES:
        try:
            check(lab, extra, code, expected)
            print(f"PASS  {lab}")
            passed += 1
        except AssertionError as err:
            print(f"FAIL  {lab}\n{err}")
    for name, fn in [("resume after crash: lab 2.3", test_resume_after_crash_2_3),
                     ("resume after crash: lab 5.2", test_resume_after_crash_5_2)]:
        try:
            fn()
            print(f"PASS  {name}")
            passed += 1
        except AssertionError as err:
            print(f"FAIL  {name}\n{err}")
    total = len(CASES) + 2
    print(f"\n{passed}/{total} checks passed")
    return 0 if passed == total else 1


# pytest entry points
import pytest  # noqa: E402


@pytest.mark.parametrize("lab,extra,code,expected", CASES, ids=[c[0].split("/")[-1] for c in CASES])
def test_lab_mock_run(lab, extra, code, expected):
    check(lab, extra, code, expected)


if __name__ == "__main__":
    sys.exit(main())
