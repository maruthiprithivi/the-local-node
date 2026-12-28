# Lab 5.2: Durable Long-Running Agent

Persist progress after every step so a crashed job resumes without redoing work.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-5/durable-agent/lab_5_2_durable_agent.py --mock --fresh
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-5/durable-agent/lab_5_2_durable_agent.py
```

## Expected output (offline mock mode)

```text
Job complete. Log: ["finished 'fetch sources'", "finished 'extract notes'", "finished 'draft brief'"
```

## Follow-along steps

1. Open `lab_5_2_durable_agent.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_5_2_durable_agent.py` and re-run.
