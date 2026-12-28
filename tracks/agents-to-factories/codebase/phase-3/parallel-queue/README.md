# Lab 3.2: Parallel Workers & Task Queue

Drain independent agent jobs concurrently using a thread-safe task queue.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-3/parallel-queue/lab_3_2_parallel_queue.py --mock
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-3/parallel-queue/lab_3_2_parallel_queue.py
```

## Expected output (offline mock mode)

```text
4 results in 0.20s with 3 workers
```

## Follow-along steps

1. Open `lab_3_2_parallel_queue.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_3_2_parallel_queue.py` and re-run.
