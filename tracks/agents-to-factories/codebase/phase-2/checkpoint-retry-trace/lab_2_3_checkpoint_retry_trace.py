"""Lab 2.3: Checkpointing, retries and tracing.

Run:  python phase-2-agent-harness/lab_2_3_checkpoint_retry_trace.py --mock
Then: python phase-2-agent-harness/lab_2_3_checkpoint_retry_trace.py --mock --crash-at 2
Then: python phase-2-agent-harness/lab_2_3_checkpoint_retry_trace.py --mock --resume
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import get_model, mock_enabled, schema, text, tool  # noqa: E402

RUN_DIR = Path(__file__).resolve().parent / ".runs"
CHECKPOINT, TRACE = RUN_DIR / "checkpoint.json", RUN_DIR / "trace.jsonl"


def trace(event: str, **data) -> None:
    RUN_DIR.mkdir(exist_ok=True)
    with TRACE.open("a") as f:
        f.write(json.dumps({"t": round(time.time(), 3), "event": event, **data}) + "\n")


def word_count(text: str) -> str:
    return str(len(text.split()))


TOOLS = {"word_count": word_count}
TOOL_SCHEMAS = [schema("word_count", "Count words.", {"text": {"type": "string"}}, ["text"])]
MOCK_SCRIPT = [tool("word_count", {"text": "agents are loops"}),
               tool("word_count", {"text": "harnesses wrap the loop with care"}),
               text("The two phrases have 3 and 6 words.")]


class FlakyModel:
    """Wraps a model and fails the first call, so we can watch the retry."""
    def __init__(self, inner):
        self.inner, self.failed = inner, False

    def complete(self, messages, tools=None, json_mode=False):
        if not self.failed:
            self.failed = True
            raise ConnectionError("simulated transient API error")
        return self.inner.complete(messages, tools, json_mode)


def call_with_retry(model, messages, tries: int = 3):
    for attempt in range(1, tries + 1):
        try:
            return model.complete(messages, TOOL_SCHEMAS)
        except ConnectionError as err:
            wait = 0.1 * 2 ** (attempt - 1)          # exponential backoff
            trace("retry", attempt=attempt, error=str(err))
            print(f"   transient error, retry {attempt} after {wait:.1f}s")
            time.sleep(wait)
    raise RuntimeError("gave up after retries")


def run(crash_at: int | None, resume: bool) -> str:
    model = FlakyModel(get_model(MOCK_SCRIPT))
    if resume and CHECKPOINT.exists():
        state = json.loads(CHECKPOINT.read_text())
        messages, start = state["messages"], state["step"]
        print(f"resumed from checkpoint at step {start}")
        trace("resume", step=start)
        if mock_enabled():                           # replay only the mock replies not yet used
            model.inner.script = model.inner.script[start:]
    else:
        messages, start = [{"role": "user", "content": "Count words in two phrases."}], 0
        TRACE.unlink(missing_ok=True)
    for step in range(start + 1, 7):
        if crash_at == step:
            print(f"   simulated crash at step {step}")
            trace("crash", step=step)
            sys.exit(3)
        t0 = time.time()
        reply = call_with_retry(model, messages)
        messages.append(reply.as_message())
        trace("model", step=step, seconds=round(time.time() - t0, 3), tool_calls=[c.name for c in reply.tool_calls])
        for call in reply.tool_calls:
            result = TOOLS[call.name](**call.arguments)
            print(f"[step {step}] {call.name} -> {result}")
            trace("tool", step=step, name=call.name, result=result)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
        CHECKPOINT.write_text(json.dumps({"step": step, "messages": messages}))  # checkpoint every step
        if not reply.tool_calls:
            return reply.content or ""
    return "Stopped."


if __name__ == "__main__":
    argv = sys.argv
    crash = int(argv[argv.index("--crash-at") + 1]) if "--crash-at" in argv else None
    # TWEAK & TEST: crash at step 2, then resume, and check .runs/trace.jsonl for the resume event.
    print("Answer:", run(crash, "--resume" in argv))
    print("Trace events:", [json.loads(l)["event"] for l in TRACE.read_text().splitlines()])
