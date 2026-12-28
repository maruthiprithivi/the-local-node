# Lab 2.4: Dynamic Agent Skills Loader (PStack & Matt Pocock)

Build a progressive-disclosure `SKILL.md` loader inside your own agent harness.
At startup the agent sees only skill names and one-line descriptions; when a task
matches, it calls `load_skill(name)` to pull the full procedure into context.

## Run offline (no API key needed)

```bash
python codebase/phase-2/agent-skills/lab_2_4_agent_skills.py --mock
```

## Run live (DeepSeek API, Ollama, or vLLM)

```bash
DEEPSEEK_API_KEY="your-key" python codebase/phase-2/agent-skills/lab_2_4_agent_skills.py --provider deepseek
python codebase/phase-2/agent-skills/lab_2_4_agent_skills.py --provider ollama --model qwen3:14b
python codebase/phase-2/agent-skills/lab_2_4_agent_skills.py --provider vllm --model Qwen/Qwen3-14B
```

## Expected output (offline mock mode)

```text
Answer: Applied matt-pocock-tdd (red-green-refactor vertical slice) and pstack-adversarial-review (boundary invariant check). Ready to ship.
```

## Plug in real OSS skills

Drop any `SKILL.md` folder from:
- Poteto's PStack: https://github.com/poteto/plugins/tree/main/pstack
- Matt Pocock's Skills For Real Engineers: https://github.com/mattpocock/skills
into `skills/<skill-name>/SKILL.md` and re-run.
