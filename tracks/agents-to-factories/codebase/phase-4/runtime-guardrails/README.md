# Lab 4.3: Cost, Latency & Safety Guardrails

Enforce token budgets, timeouts, and secret/injection filters on every run.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-4/runtime-guardrails/lab_4_3_guardrails.py --mock
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-4/runtime-guardrails/lab_4_3_guardrails.py
```

## Expected output (offline mock mode)

```text
Answer: Read app.log. Two requests were blocked by guardrails.
```

## Follow-along steps

1. Open `lab_4_3_guardrails.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_4_3_guardrails.py` and re-run.
