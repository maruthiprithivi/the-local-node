# Lab 5.1: Deep Agent (Plan + Filesystem)

Manage an explicit todo list, write working files to disk, and delegate subtasks.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-5/deep-agent/lab_5_1_deep_agent.py --mock
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-5/deep-agent/lab_5_1_deep_agent.py
```

## Expected output (offline mock mode)

```text
Workspace files: ['notes.md', 'summary.md']
```

## Follow-along steps

1. Open `lab_5_1_deep_agent.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_5_1_deep_agent.py` and re-run.
