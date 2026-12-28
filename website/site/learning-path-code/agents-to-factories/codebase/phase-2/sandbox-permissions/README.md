# Lab 2.2: Sandboxed Tools & Permissions

Enforce allowlists and workspace path boundaries before running shell or file tools.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-2/sandbox-permissions/lab_2_2_sandbox_permissions.py --mock
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-2/sandbox-permissions/lab_2_2_sandbox_permissions.py
```

## Expected output (offline mock mode)

```text
Answer: Listed the workspace and wrote notes.txt. The rm command and the path escape were denied.
```

## Follow-along steps

1. Open `lab_2_2_sandbox_permissions.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_2_2_sandbox_permissions.py` and re-run.
