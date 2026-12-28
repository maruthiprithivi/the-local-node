# Lab 3.1: Subagents and Handoffs

Delegate scoped subtasks to specialist subagents and merge their results.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-3/subagents-handoffs/lab_3_1_subagents_handoffs.py --mock
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-3/subagents-handoffs/lab_3_1_subagents_handoffs.py
```

## Expected output (offline mock mode)

```text
Final: Harness, in plain words: the car around the engine. It is the loop, tools and memory around a
```

## Follow-along steps

1. Open `lab_3_1_subagents_handoffs.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_3_1_subagents_handoffs.py` and re-run.
