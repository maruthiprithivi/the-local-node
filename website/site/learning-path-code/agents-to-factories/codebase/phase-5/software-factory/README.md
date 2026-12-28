# Lab 5.3: Autonomous Software Factory

Turn a spec into code, run automated tests, and loop on failures until green.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-5/software-factory/lab_5_3_software_factory.py --mock
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-5/software-factory/lab_5_3_software_factory.py
```

## Expected output (offline mock mode)

```text
Shipped -> .factory/solution.py
```

## Follow-along steps

1. Open `lab_5_3_software_factory.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_5_3_software_factory.py` and re-run.
