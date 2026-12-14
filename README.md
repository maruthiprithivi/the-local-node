# The Local Node

> **Use at your own risk.** Everything here is provided "as is", with no warranty of any kind. Run it only on your own hardware, at your own risk and discretion; published results come from specific setups and may not transfer to yours.

Open, practical learning materials for people who build and explain technology. Follow a topic from its first working example through measurement, tradeoffs, and a project you can show.

## Learn

| Track | Start learning | Explore the source |
| --- | --- | --- |
| AI Field Engineer | [12-day guided course](https://thelocalnode.dev/ai-field-engineer/) | [Course sequence and runnable code](tracks/ai-field-engineer/COURSE.md) |

The AI Field Engineer track starts with one model reply, then covers serving, benchmarking, evaluation, tuning, and customer recommendations. You can use the free local exercises before choosing any paid cloud labs.

## Follow along

Use the [course-to-code index](tracks/ai-field-engineer/COURSE.md) to follow the same sequence as the website. Every lab README links back to its lesson; website code sections link to the corresponding GitHub folder and file. The index is generated from the website course model so the order stays aligned.

The [playbook](PLAYBOOK.md) is the standard way to reproduce an episode demo end to end.

See [contributing](CONTRIBUTING.md) for lesson updates, alignment checks and the pre-push secret scan. Keep real credentials and private material out of this public repository; use your own environment values with the placeholder `.env.example`.

## In this repository

- [`tracks/`](tracks/) contains the learning materials, with one directory per topic.
- [`PLAYBOOK.md`](PLAYBOOK.md) is how to reproduce an episode demo on the reference machines.
- [`episodes/01-kv-cache/`](episodes/01-kv-cache/) is the follow-along kit for episode one. It sizes a model's KV cache, measures that cache on Ollama, and renders the chart.
- [`episodes/02-super-agent/`](episodes/02-super-agent/) is the reproduction kit for comparing DeepSeek's Super-agent prototype with a single agent session on the same five bug fixes.
- [`episodes/03-lfm3-tool-loop/`](episodes/03-lfm3-tool-loop/) is the reproduction kit for testing how many chained tool calls LiquidAI LFM3-1.7B gets right with ~3K-token tool results, plus its decode-speed numbers.
- [`episodes/04-prompt-trim/`](episodes/04-prompt-trim/) is the reproduction kit for trimming Qwen Code's system prompt on a local Qwen3.8-27B: the prompt levels, settings, analysis scripts and results.
- [`episodes/05-prefix-reuse/`](episodes/05-prefix-reuse/) is the reproduction kit for a raw-text prefix-reuse timing and cache microbenchmark on vLLM, SGLang and Ollama.
- [`episodes/prefix-reuse-3way/`](episodes/prefix-reuse-3way/) is the reproduction kit for prefix reuse on vLLM, SGLang and Ollama from one BF16 source (Qwen3.5-4B): raw per-pair JSONL, the analyzer, launch scripts and a no-GPU check that re-derives every number.
- [`episodes/sandcastle/`](episodes/sandcastle/) is the evidence kit for a local run of Sandcastle 0.14.0: the same slugify coding-agent task across series A, B and C, with the task repo, harness, logs and recordings.
- [`episodes/session-logs-replay/`](episodes/session-logs-replay/) is the reproduction kit for replaying coding-agent session logs and counting how often a final "done" message hid an error, a retry, or a test that never ran.
- [`episodes/context-layer/`](episodes/context-layer/) is the test harness and pgvector reproduction kit for the race for the context layer: one synthetic join, move, leave workload (people, agents, MCP servers and skills), a read back after every change, four trap axes, raw runs, CSVs and charts.
- [`website/`](website/) contains the code that publishes the guided courses.
- [`assets/brand/`](assets/brand/) contains shared artwork for The Local Node.

Have a correction or a clearer example? Open an issue or edit the relevant lesson and send a pull request. Each track's README tells you where to start.
