"""Lab 5.3: Software factory. Spec in, then plan, build, test, fix, review.

Run:  python phase-5-factories/lab_5_3_software_factory.py --mock
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import MockModel, get_model, mock_enabled, text  # noqa: E402

FACTORY = Path(__file__).resolve().parent / ".factory"
MAX_ATTEMPTS = 3   # TWEAK & TEST: set to 1 and watch the factory stop before the fix lands.

SPEC = "Write slugify(text): lowercase, spaces become hyphens, drop characters that are not letters, digits or hyphens."
TESTS = """from solution import slugify
assert slugify("Hello World") == "hello-world"
assert slugify("Agents & Harnesses!") == "agents-harnesses"
print("tests pass")
"""
ATTEMPTS = [
    "def slugify(text):\n    return text.lower().replace(' ', '-')\n",                       # fails test 2
    "def slugify(text):\n    import re\n    s = re.sub(r'[^a-z0-9]+', '-', text.lower())\n    return s.strip('-')\n",
]


def ask(role: str, prompt: str, mock_reply: str) -> str:
    model = MockModel([text(mock_reply)]) if mock_enabled() else get_model([])
    return model.complete([{"role": "system", "content": f"You are the {role}."},
                           {"role": "user", "content": prompt}]).content or ""


def run_tests() -> tuple[bool, str]:
    p = subprocess.run([sys.executable, "-B", "test_solution.py"], cwd=FACTORY, capture_output=True, text=True)
    return p.returncode == 0, (p.stdout + p.stderr).strip()


def factory(spec: str) -> bool:
    FACTORY.mkdir(exist_ok=True)
    (FACTORY / "test_solution.py").write_text(TESTS)
    plan = ask("planner", spec, "1. lowercase 2. replace runs of other characters with '-' 3. strip '-'")
    print("[planner]", plan)
    feedback = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        code = ask("implementer", f"Spec: {spec}\nPlan: {plan}\n{feedback}", ATTEMPTS[min(attempt, 2) - 1])
        (FACTORY / "solution.py").write_text(code)
        ok, output = run_tests()
        print(f"[build {attempt}] tests {'PASS' if ok else 'FAIL'}")
        if not ok:
            feedback = f"Previous attempt failed:\n{output[-300:]}"
            print("   [fix] sending the failure back to the implementer")
            continue
        review = ask("reviewer", code, "APPROVE: matches the spec and passes the tests.")
        print("[reviewer]", review)
        return review.startswith("APPROVE")
    return False


if __name__ == "__main__":
    print("Shipped" if factory(SPEC) else "Not shipped", "->", (FACTORY / "solution.py").relative_to(Path(__file__).resolve().parent))
