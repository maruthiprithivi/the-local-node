# Lab 1.3: Session State and Memory

Persist conversation history and long-term facts on disk across runs.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-1/state-memory/lab_1_3_state_memory.py --mock
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-1/state-memory/lab_1_3_state_memory.py
```

## Expected output (offline mock mode)

```text
Long-term memory on disk: {'name': 'Maruthi'}
```

## Follow-along steps

1. Open `lab_1_3_state_memory.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_1_3_state_memory.py` and re-run.
