# Lab 2.1: Context Window Compaction

Track token budget and summarize older turns before overflowing context.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-2/context-compaction/lab_2_1_context_compaction.py --mock
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-2/context-compaction/lab_2_1_context_compaction.py
```

## Expected output (offline mock mode)

```text
Answer: Summary: all four notes describe agent harness details.
```

## Follow-along steps

1. Open `lab_2_1_context_compaction.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_2_1_context_compaction.py` and re-run.
