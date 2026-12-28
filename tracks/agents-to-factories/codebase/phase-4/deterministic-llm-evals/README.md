# Lab 4.1: Exact Checks + LLM Judge

Combine deterministic assertions with rubric-based LLM-as-judge scoring.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-4/deterministic-llm-evals/lab_4_1_evals.py --mock
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-4/deterministic-llm-evals/lab_4_1_evals.py
```

## Expected output (offline mock mode)

```text
Exact checks: 3/3 passed. Average judge score: 4.7/5
```

## Follow-along steps

1. Open `lab_4_1_evals.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_4_1_evals.py` and re-run.
