# Build Lab follow-along codebase: Agents to Software and Knowledge Factories

Sixteen small Python labs, one per lesson. Every lab runs offline with `--mock` (a scripted stand-in model, no API key, no network) and runs live against any OpenAI-compatible API when you leave `--mock` off.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python tests/test_all_labs.py        # runs all 16 labs in --mock mode
```

For live runs:

```bash
export OPENAI_API_KEY=...            # or a key for your compatible server
export OPENAI_BASE_URL=...           # optional, for a compatible server
export MODEL=gpt-4.1-mini            # optional
python phase-1-basic-agents/lab_1_1_hello_agent.py "What is 19 + 23?"
```

Safe experimentation: run public code in a virtualenv or container, keep real keys out of shared folders, and give agents only a scoped, low-limit key.

## How the labs are built

- `common/llm.py` is the only shared piece. It gives every lab one `complete(messages, tools)` call that returns either text or tool calls, from the mock script or the live API.
- Each lab keeps its own agent loop in plain Python, so you can read exactly what happens.
- Lines marked `# TWEAK & TEST:` are small changes to try, then rerun and compare.

## Labs

| Lab | File | What you build |
|---|---|---|
| 1.1 | `phase-1-basic-agents/lab_1_1_hello_agent.py` | Raw tool-calling loop with two local tools |
| 1.2 | `phase-1-basic-agents/lab_1_2_react_structured.py` | ReAct loop with a Pydantic-validated final answer |
| 1.3 | `phase-1-basic-agents/lab_1_3_state_memory.py` | Session state on disk plus long-term memory tools |
| 2.1 | `phase-2-agent-harness/lab_2_1_context_compaction.py` | Token estimate and compaction of older turns |
| 2.2 | `phase-2-agent-harness/lab_2_2_sandbox_permissions.py` | Whitelisted commands, workspace paths, write approval |
| 2.3 | `phase-2-agent-harness/lab_2_3_checkpoint_retry_trace.py` | Checkpoints, resume after a crash, retries, JSONL trace |
| 3.1 | `phase-3-multi-agent/lab_3_1_subagents_handoffs.py` | Subagent as a tool, then a handoff to a writer |
| 3.2 | `phase-3-multi-agent/lab_3_2_parallel_queue.py` | Parallel workers, a task queue, retries |
| 3.3 | `phase-3-multi-agent/lab_3_3_shared_state_coordinator.py` | Locked blackboard and a coordinator loop |
| 4.1 | `phase-4-evals-guardrails/lab_4_1_evals.py` | Exact checks plus an LLM judge with a rubric |
| 4.2 | `phase-4-evals-guardrails/lab_4_2_trajectory_benchmark.py` | Trajectory grading on a tiny fix-the-bug benchmark |
| 4.3 | `phase-4-evals-guardrails/lab_4_3_guardrails.py` | Token, cost and latency logging, budget and safety guards |
| 5.1 | `phase-5-factories/lab_5_1_deep_agent.py` | Todos, workspace files and a research subagent |
| 5.2 | `phase-5-factories/lab_5_2_durable_agent.py` | Durable job state, crash, resume without repeating steps |
| 5.3 | `phase-5-factories/lab_5_3_software_factory.py` | Planner, implementer, tests, fix loop, reviewer |
| 5.4 | `phase-5-factories/lab_5_4_knowledge_factory.py` | Planner, parallel researchers, writer, citation checker |

## Extra runs

```bash
python phase-2-agent-harness/lab_2_3_checkpoint_retry_trace.py --mock --crash-at 2
python phase-2-agent-harness/lab_2_3_checkpoint_retry_trace.py --mock --resume
python phase-5-factories/lab_5_2_durable_agent.py --mock --fresh
python phase-5-factories/lab_5_2_durable_agent.py --mock --crash-after 2
python phase-5-factories/lab_5_2_durable_agent.py --mock
```

Labs write their working files into hidden folders next to the script (`.state`, `.runs`, `.bench`, `.deep_workspace`, `.durable`, `.factory`, `.knowledge`). Delete a folder to start that lab fresh.
