# Lab 2.3: Checkpoints, Retries & Traces

Save step checkpoints, retry flaky tools, and log structured JSONL traces.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-2/checkpoint-retry-trace/lab_2_3_checkpoint_retry_trace.py --mock
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-2/checkpoint-retry-trace/lab_2_3_checkpoint_retry_trace.py
```

## Expected output (offline mock mode)

```text
Trace events: ['retry', 'model', 'tool', 'model', 'tool', 'model']
```

## Follow-along steps

1. Open `lab_2_3_checkpoint_retry_trace.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_2_3_checkpoint_retry_trace.py` and re-run.
