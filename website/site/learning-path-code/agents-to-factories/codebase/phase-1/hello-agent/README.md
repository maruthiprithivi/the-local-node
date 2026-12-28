# Lab 1.1: Hello World Agent Loop

Raw Python while-loop calling local tools until the model stops or hits max_steps.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-1/hello-agent/lab_1_1_hello_agent.py --mock
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-1/hello-agent/lab_1_1_hello_agent.py
```

## Expected output (offline mock mode)

```text
Answer: 19 + 23 = 42, and I checked the time in Singapore for you.
```

## Follow-along steps

1. Open `lab_1_1_hello_agent.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_1_1_hello_agent.py` and re-run.
