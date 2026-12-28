"""Lab 5.2: A durable long-running agent that survives crashes and resumes.

Run:  python phase-5-factories/lab_5_2_durable_agent.py --mock --fresh
      python phase-5-factories/lab_5_2_durable_agent.py --mock --crash-after 2
      python phase-5-factories/lab_5_2_durable_agent.py --mock          (resumes)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import MockModel, get_model, mock_enabled, schema, text, tool  # noqa: E402

STATE = Path(__file__).resolve().parent / ".durable" / "job.json"
JOB = ["fetch sources", "extract notes", "draft brief", "review brief"]   # steps of a long job


def do_work(step_name: str) -> str:
    return f"finished '{step_name}'"


def load() -> dict:
    return json.loads(STATE.read_text()) if STATE.exists() else {"done": {}, "log": []}


def save(state: dict) -> None:
    STATE.parent.mkdir(exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2))
    tmp.replace(STATE)            # atomic write: a crash never leaves a half-written file


def next_step_from_model(state: dict) -> str | None:
    """The model decides the next step, but only sees the durable progress log."""
    remaining = [s for s in JOB if s not in state["done"]]
    if mock_enabled():
        model = MockModel([tool("do_step", {"step": remaining[0]})] if remaining else [text("Job complete.")])
    else:
        model = get_model([])
    reply = model.complete([{"role": "system", "content": "Pick the next unfinished step. Steps: " + ", ".join(JOB)},
                            {"role": "user", "content": "Finished so far: " + ", ".join(state["done"])}],
                           [schema("do_step", "Do one step.", {"step": {"type": "string"}}, ["step"])])
    return reply.tool_calls[0].arguments["step"] if reply.tool_calls else None


def run(crash_after: int | None) -> None:
    state = load()
    if state["done"]:
        print(f"resuming: {len(state['done'])}/{len(JOB)} steps already done")
    ran_now = 0
    while (step := next_step_from_model(state)) is not None:
        if step in state["done"]:
            print(f"   skip '{step}': already recorded (idempotent)")
            continue
        result = do_work(step)
        state["done"][step] = result            # record the step id so it is never repeated
        state["log"].append(result)
        save(state)                             # durable checkpoint after every step
        ran_now += 1
        print(f"[step {len(state['done'])}/{len(JOB)}] {result}")
        if crash_after is not None and ran_now >= crash_after:
            print("   simulated crash. Run again without --crash-after to resume.")
            sys.exit(3)
    # TWEAK & TEST: delete the "done" check above and watch a resumed job redo steps.
    print("Job complete. Log:", state["log"])


if __name__ == "__main__":
    if "--fresh" in sys.argv:
        STATE.unlink(missing_ok=True)
    crash = int(sys.argv[sys.argv.index("--crash-after") + 1]) if "--crash-after" in sys.argv else None
    run(crash)
