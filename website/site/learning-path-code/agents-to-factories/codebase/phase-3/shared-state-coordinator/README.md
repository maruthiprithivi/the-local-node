# Lab 3.3: Shared Blackboard Coordinator

Coordinate multiple workers reading and writing to a shared state store.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-3/shared-state-coordinator/lab_3_3_shared_state_coordinator.py --mock
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-3/shared-state-coordinator/lab_3_3_shared_state_coordinator.py
```

## Expected output (offline mock mode)

```text
Blackboard keys: ['finding:evals', 'finding:memory', 'finding:tools', 'plan']
```

## Follow-along steps

1. Open `lab_3_3_shared_state_coordinator.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_3_3_shared_state_coordinator.py` and re-run.
