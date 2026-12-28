# Lab 1.2: ReAct + Structured Outputs

Reason, act, and observe with a strict schema check on the final answer.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-1/react-structured/lab_1_2_react_structured.py --mock
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-1/react-structured/lab_1_2_react_structured.py
```

## Expected output (offline mock mode)

```text
Structured answer: {'answer': 'Kopi and teh cost 3.00 SGD', 'total_sgd': 3.0, 'items': ['kopi', 'teh
```

## Follow-along steps

1. Open `lab_1_2_react_structured.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_1_2_react_structured.py` and re-run.
