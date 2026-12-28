# Build Lab: Agents to Software & Knowledge Factories

A hands-on, lightly abstracted track for Maruthi Prithivirajan. It starts from a minimal Hello World agent written as raw LLM API calls inside a plain Python loop, then builds up through agent harnesses, multi-agent orchestration, harness management and evals, and finally deep agents, long-running agents, software factories and knowledge factories.

Eventual destination: once the track is complete, adapt it into a section on thelocalnode.dev.

## How every lab works

Each lab follows the same four steps:

1. **Hello World**: the smallest version that runs end to end.
2. **Tweak & Test**: change one thing, predict the result, run it, and compare.
3. **Deeper Build**: add the real mechanism the lab is about.
4. **Real-World Pattern**: see how a production library or team does the same thing, and name what the library abstracts away.

Teaching rules for the track:

- Low abstraction first. Phases 1 and 2 use raw API calls and plain Python so every message, tool call and loop iteration is visible. Libraries come in later, one at a time, each with a note on what it hides.
- Code first, then watch. Every lab has a runnable piece of code plus a short video or official tutorial with a "focus on" note.
- Plain English. Abstract ideas get an everyday comparison before any code.

> **Safe experimentation.** Run code from public repositories in an isolated sandbox or container (for example a Docker container or a fresh virtualenv in a throwaway folder), with no live credentials mounted and without touching host config files. Give agents only dummy keys or a scoped, low-limit key, and keep file tools inside one workspace folder.

## The five phases at a glance

| Phase | Topic | Labs |
|---|---|---|
| 1 | Basic Agents from Scratch | 1.1 Hello World raw tool loop · 1.2 ReAct + structured outputs · 1.3 State & memory |
| 2 | Building an Agent Harness | 2.1 Context window & compaction · 2.2 Sandboxed tools & permissions (MCP) · 2.3 Checkpointing, retries & tracing |
| 3 | Managing & Orchestrating Multiple Agents | 3.1 Subagents & handoffs · 3.2 Parallel workers & task queues · 3.3 Shared state & coordinator |
| 4 | Harness Management & Evals | 4.1 Deterministic + LLM-as-judge evals · 4.2 Trajectory & benchmark harnesses · 4.3 Cost, latency & safety guardrails |
| 5 | Deep Agents, Long-Running Agents, Software & Knowledge Factories | 5.1 Planning + filesystem deep agents · 5.2 Durable long-running agents · 5.3 Software factory · 5.4 Knowledge factory |

16 labs in total.

## Progress tracker

- [ ] Lab 1.1 Hello World: the raw tool loop
- [ ] Lab 1.2 ReAct and structured outputs
- [ ] Lab 1.3 State and memory
- [ ] Lab 2.1 Context window and compaction
- [ ] Lab 2.2 Sandboxed tool execution and permissions
- [ ] Lab 2.3 Checkpointing, retries and tracing
- [ ] Lab 3.1 Subagents and handoffs
- [ ] Lab 3.2 Parallel workers and task queues
- [ ] Lab 3.3 Shared state and the coordinator pattern
- [ ] Lab 4.1 Deterministic and LLM-as-judge evals
- [ ] Lab 4.2 Trajectory and benchmark harnesses
- [ ] Lab 4.3 Cost, latency and safety guardrails
- [ ] Lab 5.1 Planning and filesystem deep agents
- [ ] Lab 5.2 Durable long-running background agents
- [ ] Lab 5.3 Software factory: build, test, fix
- [ ] Lab 5.4 Knowledge factory: research pipelines

---

## Start Today: Lab 1.1 Hello World

**Goal.** See that an agent is just an LLM wrapped in a loop: the model asks for a tool, your Python runs it, the result goes back into the message list, and the loop repeats until the model answers in plain text.

**Setup**

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install openai
export OPENAI_API_KEY=...        # or set OPENAI_BASE_URL to any OpenAI-compatible server
python lab-1-1-hello-agent.py "What is 19 + 23, and what time is it in Singapore?"
```

**The script** (`lab-1-1-hello-agent.py`)

```python
SCRIPT
```

**What to notice when it runs**

- The model never runs `add` itself. It returns a request with a tool name and JSON arguments; your loop looks the name up in `TOOLS` and calls the function.
- `messages` is the agent's only memory. Every assistant reply and every tool result is appended, and the whole list is sent again on the next step.
- The loop ends when the model replies without `tool_calls`. `max_steps` is the safety brake.

**Three quick Tweak & Test exercises**

1. **Add a third tool.** Write `multiply(a, b)`, register it in `TOOLS` and `TOOL_SCHEMAS`, then ask "What is (19 + 23) × 4?". Predict how many steps the loop takes before you run it.
2. **Look inside the memory.** Before `return`, print `json.dumps(messages, indent=2, default=str)`. Find the assistant message that requested a tool and the `tool` message that answered it, and match them by `tool_call_id`.
3. **Break the brake and the tools.** Set `max_steps=1` on a question that needs two tools and watch the stop message. Then ask it to add "x" and 1, and see the error string go back to the model instead of crashing the program.

---

## Phase 1: Basic Agents from Scratch

### Lab 1.1 Hello World: the raw tool loop

**Goal.** Build the smallest agent: one model call, two local tools, and a `while`-style loop in plain Python.

- **Hello World:** run the starter script above and read the printed tool calls.
- **Tweak & Test:** do the three exercises above (third tool, print the message list, break `max_steps`).
- **Deeper Build:** add a `read_note(name)` tool that reads files only from a `notes/` folder, and reject any path that escapes it.
- **Real-World Pattern:** read the Claude "Build a tool-using agent" tutorial and spot the same four moves: define tools, receive a tool request, run it, send the result back.

**Libraries:** `openai` SDK only. It just sends HTTP requests and parses JSON; the loop is yours.

**Resources**

- Video: [How AI Agents Really Work: Build One in Plain Python (Real Python)](https://www.youtube.com/watch?v=oBbwZjcunDE). Focus on 02:40 to 15:49: the while loop, why the whole history is resent, and the change from `if` to `while` that lets the model chain tools.
- Video: [Lets Build An Agent from Scratch (Kam Lasater, AI Engineer)](https://www.youtube.com/watch?v=xzXdLRUyjUg). Focus on how the speaker describes the agent as a loop around tool calls.
- Tutorial: [Claude docs: Build a tool-using agent](https://platform.claude.com/docs/en/agents-and-tools/tool-use/build-a-tool-using-agent). Focus on the tool-result message format.
- Docs: [OpenAI function calling](https://developers.openai.com/api/docs/guides/function-calling). Focus on the tool schema and `tool_calls`.
- Reading: [Anthropic: Building effective agents](https://www.anthropic.com/research/building-effective-agents). Focus on the difference between a workflow and an agent.

### Lab 1.2 ReAct and structured outputs

**Goal.** Make the agent's reasoning visible (ReAct: reason, act, observe, repeat) and make its final answer machine-readable.

- **Hello World:** prompt the model to reply as text lines `Thought:`, `Action:`, `Action Input:`, run the tool yourself, and append `Observation:`.
- **Tweak & Test:** give it a question that needs two lookups, and watch the thought, action and observation cycle repeat. Then remove the format instructions and see parsing break.
- **Deeper Build:** define a Pydantic model for the final answer (for example `answer`, `sources`, `confidence`) and validate the model's JSON against it; on a validation error, send the error back and ask again.
- **Real-World Pattern:** compare text-parsed ReAct with native tool calling from Lab 1.1, and with the provider's structured outputs feature.

**Libraries:** `pydantic`. It abstracts away hand-written JSON checks: you declare the shape once and it validates and reports errors.

**Resources**

- Video: [Build a ReAct AI Agent from Scratch in Python (Siddhardhan)](https://www.youtube.com/watch?v=5hnt-bWeeOM). Focus on how the text output is parsed into an action.
- Video: [How AI Agents Work: The ReAct Framework Explained (Be A Better Dev)](https://www.youtube.com/watch?v=IiTjVXu8fj4). Focus on the thought, action, observation loop.
- Course: [Hugging Face Agents Course, Unit 1](https://huggingface.co/learn/agents-course/unit1/introduction). Focus on the dummy agent exercise that builds ReAct by hand.
- Docs: [OpenAI structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs). Focus on JSON Schema responses.
- Docs: [Pydantic models](https://pydantic.dev/docs/validation/latest/concepts/models/). Focus on validation errors.

### Lab 1.3 State and memory

**Goal.** Separate short-term state (this conversation) from long-term memory (facts kept across restarts).

- **Hello World:** save `messages` to `session.json` at the end of each turn and reload it on start.
- **Tweak & Test:** tell the agent your name, quit, restart, and check it remembers. Then delete the file and check it forgets.
- **Deeper Build:** add `remember(key, value)` and `recall(key)` tools backed by a separate `memory.json`, so long-term facts survive even when the conversation is cleared.
- **Real-World Pattern:** map your two files to LangGraph's checkpointer (thread state) and store (long-term memory).

**Libraries:** standard-library `json` first; LangGraph memory docs for the pattern.

**Resources**

- Video: [AI agent memory explained: Short-term vs. long-term state (Google Cloud Tech)](https://www.youtube.com/watch?v=bY27JLlV3Ps). Focus on the split between session state and stored memory.
- Video: [The Four Types of Memory Every AI Agent Needs (IBM Technology)](https://www.youtube.com/watch?v=BacJ6sEhqMo). Focus on the names for each memory type.
- Docs: [LangGraph memory](https://docs.langchain.com/oss/python/langgraph/add-memory). Focus on short-term vs long-term memory.
- Docs: [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence). Focus on what a checkpoint stores.

---

## Phase 2: Building an Agent Harness

A harness is all the code around the model: the loop, tools, context, permissions, retries and logs. Plain English: the model is the engine, the harness is the car.

### Lab 2.1 Context window and compaction

**Goal.** Keep long runs inside the model's context window without losing the thread.

- **Hello World:** print an estimated token count (characters ÷ 4) of `messages` on every step.
- **Tweak & Test:** add a tool that returns a long file, and watch the count climb.
- **Deeper Build:** when the estimate passes a budget, ask the model to summarize older turns, replace them with the summary, and keep the system prompt, the task and the last few turns.
- **Real-World Pattern:** compare with compaction, tool-result clearing and prompt caching.

**Libraries:** none required; optionally the provider's token usage field.

**Resources**

- Reading: [Anthropic: Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents). Focus on compaction and structured note-taking.
- Tutorial: [Claude Cookbook: memory, compaction, and tool clearing](https://platform.claude.com/cookbook/tool-use-context-engineering-context-engineering-tools). Focus on the runnable compaction example.
- Video: [Context Engineering for Agents, Lance Martin (Latent Space)](https://www.youtube.com/watch?v=_IlTcWciEC4). Focus on write, select, compress and isolate.
- Docs: [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching). Focus on why a stable prefix is cheaper.

### Lab 2.2 Sandboxed tool execution and permissions

**Goal.** Let the agent act on files and commands safely, and put a permission check in front of risky actions.

- **Hello World:** a `run_command` tool that only allows a short whitelist (for example `ls`, `cat`) inside one workspace folder.
- **Tweak & Test:** ask for a command outside the whitelist and for a path like `../../`, and confirm both are refused with a message the model can read.
- **Deeper Build:** add permission levels: reads run automatically, writes ask for approval in the terminal, network is denied. Then wrap the same tools as a small MCP server.
- **Real-World Pattern:** read how production coding agents sandbox commands and gate permissions.

**Libraries:** MCP Python SDK. It abstracts the transport and discovery of tools between an agent and a tool server; your permission logic stays yours.

**Resources**

- Reading: [Anthropic: Making Claude Code safer with sandboxing](https://www.anthropic.com/research/claude-code-sandboxing). Focus on filesystem and network isolation.
- Video: [The Model Context Protocol (MCP) (Anthropic)](https://www.youtube.com/watch?v=CQywdSdi5iA). Focus on host, client and server roles.
- Docs: [MCP introduction](https://modelcontextprotocol.io/docs/2025-11-25/getting-started/intro). Focus on what MCP standardizes.
- Tutorial: [MCP Python SDK: build your first server](https://py.sdk.modelcontextprotocol.io/get-started/first-steps/). Focus on exposing one tool.
- Reading: [Anthropic: Writing effective tools for AI agents](https://www.anthropic.com/research/writing-tools-for-agents). Focus on clear tool names and error messages.

### Lab 2.3 Checkpointing, retries and tracing

**Goal.** Make the harness survive crashes and flaky calls, and make every step inspectable.

- **Hello World:** append one JSON line per step (model reply, tool call, result, duration) to `trace.jsonl`.
- **Tweak & Test:** stop the program mid-run with Ctrl+C, then restart and resume from the last saved state.
- **Deeper Build:** save a checkpoint after every step, retry transient API errors with exponential backoff, and group trace lines into runs with a run id.
- **Real-World Pattern:** compare with LangGraph checkpointers and a tracing tool such as Langfuse.

**Libraries:** Langfuse (optional). It abstracts trace storage and the timeline view; the events you record are the same ones in your JSONL.

**Resources**

- Docs: [LangGraph checkpointers](https://docs.langchain.com/oss/python/langgraph/checkpointers). Focus on when a checkpoint is written.
- Docs: [Langfuse: get started with tracing](https://langfuse.com/docs/observability/get-started). Focus on traces and spans.
- Docs: [OpenAI Agents SDK tracing](https://openai.github.io/openai-agents-python/tracing/). Focus on how spans nest.
- Reading: [Anthropic: Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents). Focus on progress files.

---

## Phase 3: Managing & Orchestrating Multiple Agents

### Lab 3.1 Subagents and handoffs

**Goal.** Let one agent hand a subtask to another agent that has its own instructions and tools.

- **Hello World:** write `run_subagent(task, system_prompt)` that starts a fresh message list with your Lab 1.1 loop and returns the final text.
- **Tweak & Test:** expose the subagent to the parent as a tool, and give the subagent fewer tools than the parent.
- **Deeper Build:** add a handoff, where control passes to another agent that answers the user directly, and return structured results with Pydantic.
- **Real-World Pattern:** compare "agent as tool" with "handoff" in the OpenAI Agents SDK and LangChain subagents.

**Libraries:** OpenAI Agents SDK or LangChain, only after the hand-built version works. They abstract the nested loop and the transfer of conversation.

**Resources**

- Docs: [OpenAI Agents SDK: Handoffs](https://openai.github.io/openai-agents-python/handoffs/). Focus on handoff vs agent-as-tool.
- Docs: [OpenAI Agents SDK: Agent orchestration](https://openai.github.io/openai-agents-python/multi_agent/). Focus on orchestration patterns.
- Docs: [LangChain subagents](https://docs.langchain.com/oss/python/langchain/multi-agent/subagents). Focus on context isolation.
- Video: [Choosing the Right Multi-Agent Architecture (LangChain)](https://www.youtube.com/watch?v=fqvbxkgU6vE). Focus on when to split into several agents.

### Lab 3.2 Parallel workers and task queues

**Goal.** Split independent work across workers that run at the same time.

- **Hello World:** use `concurrent.futures.ThreadPoolExecutor` to run three questions through three copies of the agent.
- **Tweak & Test:** make one worker raise an error and collect the failures without losing the other results.
- **Deeper Build:** a queue of tasks with a concurrency limit, retries per task, and results written in completion order to a results file.
- **Real-World Pattern:** the orchestrator-workers pattern.

**Libraries:** standard-library `concurrent.futures` and `queue`.

**Resources**

- Reading: [Anthropic: Building effective agents](https://www.anthropic.com/research/building-effective-agents). Focus on the parallelization and orchestrator-workers sections.
- Repo: [Anthropic cookbook agent patterns](https://github.com/anthropics/claude-cookbooks/tree/main/patterns/agents). Focus on the workflow notebooks.
- Repo: [basic_workflows.ipynb](https://github.com/anthropics/claude-cookbooks/blob/main/patterns/agents/basic_workflows.ipynb). Focus on routing and parallelization code.

### Lab 3.3 Shared state and the coordinator pattern

**Goal.** Have workers share a common board while a coordinator plans, assigns and reviews.

- **Hello World:** a shared `blackboard` dict guarded by a `threading.Lock`.
- **Tweak & Test:** let two workers write the same key and watch one overwrite the other; fix it with per-worker keys.
- **Deeper Build:** a coordinator loop that writes a plan to the board, assigns tasks, reads results, and decides whether to stop or send follow-ups.
- **Real-World Pattern:** the lead-researcher and subagent design in Anthropic's research system.

**Libraries:** standard library; LangGraph multi-agent docs for comparison.

**Resources**

- Reading: [Anthropic: How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system). Focus on the orchestrator and worker prompts and on evaluation lessons.
- Docs: [LangChain multi-agent](https://docs.langchain.com/oss/python/langchain/multi-agent). Focus on supervisor vs swarm styles.
- Course: [LangChain Academy: Introduction to LangGraph](https://academy.langchain.com/courses/intro-to-langgraph). Focus on state flowing through a graph.

---

## Phase 4: Harness Management & Evals

### Lab 4.1 Deterministic and LLM-as-judge evals

**Goal.** Measure whether the agent works, with exact checks first and a model judge for open-ended answers.

- **Hello World:** a list of test cases (question, expected substring), run the agent on each, and print pass or fail.
- **Tweak & Test:** add a case that fails and read why.
- **Deeper Build:** add an LLM judge with a written rubric and a 1 to 5 score; compare its grades with your own on five answers.
- **Real-World Pattern:** Inspect AI tasks, solvers and scorers.

**Libraries:** Inspect AI. It abstracts dataset loading, running, scoring and the results viewer; you still write the task and the scorer logic.

**Resources**

- Reading: [Anthropic: Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents). Focus on grader types.
- Tutorial: [Inspect AI tutorial](https://inspect.aisi.org.uk/tutorial). Focus on task, solver, scorer.
- Video: [LLM-as-a-Judge: How to Grade AI Agents, Stanford CS329Z (Stanford Online)](https://www.youtube.com/watch?v=J61-q-mk9y0). Focus on judge bias and calibration.
- Video: [LLM-as-a-Judge 101 (Arize AI)](https://www.youtube.com/watch?v=pnlT_xatpVQ). Focus on rubric design.
- Docs: [OpenAI: Evaluate agent workflows](https://developers.openai.com/api/docs/guides/agent-evals). Focus on trace grading.

### Lab 4.2 Trajectory and benchmark harnesses

**Goal.** Grade the path the agent took, not only its final answer, across a small benchmark.

- **Hello World:** save each run's tool sequence and check that required tools were used.
- **Tweak & Test:** craft a case where the answer is right but the path skipped a required check.
- **Deeper Build:** a tiny benchmark of five tasks, each in its own folder with a test; run the agent on all, score by running the tests, and write a results table.
- **Real-World Pattern:** SWE-bench and mini-SWE-agent.

**Libraries:** none required; mini-SWE-agent as the reference implementation.

**Resources**

- Repo: [SWE-agent/mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent). Focus on how short the core loop is.
- Docs: [mini-SWE-agent overview](https://mini-swe-agent.com/latest/). Focus on how tasks are scored.
- Site: [SWE-bench](https://www.swebench.com/). Focus on how an issue plus tests becomes a task.
- Repo: [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai). Focus on running a benchmark as a task.

### Lab 4.3 Cost, latency and safety guardrails

**Goal.** Put budgets and safety checks around the harness.

- **Hello World:** log input tokens, output tokens and seconds per step, and total them per run.
- **Tweak & Test:** set a token or step budget and confirm the loop stops cleanly when it is hit.
- **Deeper Build:** guardrails before tool execution (block paths outside the workspace, block secret-looking strings in arguments) and after (cap output size), plus a human approval step for risky actions.
- **Real-World Pattern:** interrupts for human approval, and dashboards for cost and latency.

**Libraries:** LangGraph interrupts (optional) for pausing; tracing from Lab 2.3 for cost and latency.

**Resources**

- Docs: [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts). Focus on pause and resume.
- Docs: [Langfuse tracing](https://langfuse.com/docs/observability/get-started). Focus on cost and latency fields.
- Reading: [Anthropic: Making Claude Code safer with sandboxing](https://www.anthropic.com/research/claude-code-sandboxing). Focus on reducing permission prompts safely.

---

## Phase 5: Deep Agents, Long-Running Agents, Software Factories & Knowledge Factories

### Lab 5.1 Planning and filesystem deep agents

**Goal.** Build an agent that writes a plan, keeps notes in files, and delegates, so it can handle long, multi-step tasks.

- **Hello World:** add `write_todo`, `write_file` and `read_file` tools over a workspace folder.
- **Tweak & Test:** give it a task with four parts and check that it writes the todo list and ticks items off.
- **Deeper Build:** add a subagent tool (Lab 3.1) and compaction (Lab 2.1), then compare your harness with Deep Agents.
- **Real-World Pattern:** planning tool + virtual filesystem + subagents.

**Libraries:** Deep Agents. It abstracts the todo list, filesystem tools, subagents and summarization that you built by hand.

**Resources**

- Video: [What are Deep Agents? (LangChain)](https://www.youtube.com/watch?v=433SmtTc0TA). Focus on the four ingredients.
- Video: [Implementing deepagents: a technical walkthrough (LangChain)](https://www.youtube.com/watch?v=TTMYJAw5tiA). Focus on how the middleware is wired.
- Docs: [Deep Agents overview](https://docs.langchain.com/oss/python/deepagents/overview). Focus on built-in tools.
- Repo: [langchain-ai/deepagents](https://github.com/langchain-ai/deepagents). Focus on the examples folder.

### Lab 5.2 Durable long-running background agents

**Goal.** Run agents for hours or days so they survive restarts and can wait.

- **Hello World:** save state after each step, exit, and resume later from the file (extending Lab 2.3).
- **Tweak & Test:** kill the process between a tool call and saving its result; make resume safe by recording each step's id so work is not repeated.
- **Deeper Build:** move the loop into a Temporal workflow, with model and tool calls as activities that retry.
- **Real-World Pattern:** initializer session, progress file and incremental commits for long-running coding agents.

**Libraries:** Temporal. It abstracts durable state, retries and timers; your agent logic stays the same.

**Resources**

- Reading: [Anthropic: Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents). Focus on the handoff between sessions.
- Tutorial: [Temporal: Build a durable AI agent with Python](https://learn.temporal.io/tutorials/ai/durable-ai-agent/). Focus on workflow vs activity.
- Video: [Building Distributed Agents with LangGraph + Temporal (Temporal)](https://www.youtube.com/watch?v=jCHWup7-m8o). Focus on failure recovery.
- Video: [How to Build Reliable Long-Running AI Agents (Arize x Temporal)](https://www.youtube.com/watch?v=TAXglqzS7F0). Focus on durability trade-offs.
- Docs: [Claude Agent SDK: how the agent loop works](https://code.claude.com/docs/en/agent-sdk/agent-loop). Focus on turns and limits.

### Lab 5.3 Software factory: build, test, fix

**Goal.** Turn a spec into working code through an autonomous loop: plan, implement, test, fix, review.

- **Hello World:** give the agent one failing test and file tools; let it edit until the test passes.
- **Tweak & Test:** cap the attempts, and print the diff after each attempt.
- **Deeper Build:** a pipeline with separate planner, implementer and reviewer steps, tests as the gate, and a log of every attempt; run it on a few small specs.
- **Real-World Pattern:** software factory designs where humans write specs and checks, and agents do the building.

**Libraries:** mini-SWE-agent or Claude Agent SDK for comparison after the hand-built loop.

**Resources**

- Video: [Build an agentic software factory: deep dive (Builder.io)](https://www.youtube.com/watch?v=pNmfMi-yjZk). Focus on the pipeline stages.
- Video: [I'm Building an AI Dark Factory That Ships Its Own Code (Cole Medin)](https://www.youtube.com/watch?v=6woc6ii-zoE). Focus on validation gates.
- Site: [StrongDM Software Factory](https://factory.strongdm.ai/). Focus on specs and scenarios as the source of truth.
- Site: [StrongDM Software Factory principles](https://factory.strongdm.ai/principles). Focus on the principles list.
- Repo: [strongdm/attractor](https://github.com/strongdm/attractor). Focus on the non-interactive coding agent spec.
- Docs: [Claude Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview). Focus on built-in coding tools.

### Lab 5.4 Knowledge factory: research pipelines

**Goal.** Build a pipeline that plans research, gathers sources, writes notes, and produces a cited brief.

- **Hello World:** given a folder of local documents, extract notes into files and write a summary that names its source file for each point.
- **Tweak & Test:** add a checker that flags any sentence without a source.
- **Deeper Build:** planner splits the question, parallel workers research (Lab 3.2), a writer merges notes, and the checker sends gaps back for another round.
- **Real-World Pattern:** multi-agent research systems and open deep research projects.

**Libraries:** Deep Agents or LangGraph for the orchestration, after the plain version works.

**Resources**

- Video: [Using deepagents to Build Deep Research (LangChain)](https://www.youtube.com/watch?v=geTtqyFnyHA). Focus on planner, researcher and writer roles.
- Video: [Build Your Own Deep Research Agent with Ivan Leo (Vanishing Gradients)](https://www.youtube.com/watch?v=LUfqQgz1-Os). Focus on the search, read, synthesize loop.
- Video: [Build a Deep Research Agent: Python, OpenAI, Temporal (Temporal)](https://www.youtube.com/watch?v=eyLf4Kqd6lg). Focus on making research durable.
- Repo: [langchain-ai/open_deep_research](https://github.com/langchain-ai/open_deep_research). Focus on the graph structure.
- Reading: [Anthropic: How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system). Focus on citation and evaluation.
- Tutorial: [OpenAI Cookbook: Deep Research API with the Agents SDK](https://developers.openai.com/cookbook/examples/deep_research_api/introduction_to_deep_research_api_agents). Focus on the research pipeline shape.

---

## Suggested pace

About one lab per sitting, two or three sittings a week. Finish each lab's Tweak & Test before moving on; the later phases reuse the loop, memory, tracing and eval code from earlier labs.

## Link check

Every URL in this roadmap was checked on 28 Dec 2026 (SGT): YouTube links through YouTube's oEmbed endpoint, confirming HTTP 200 and a title matching the topic; all other links through an HTTP GET following redirects, confirming 200. Candidates that returned 404 were dropped.
