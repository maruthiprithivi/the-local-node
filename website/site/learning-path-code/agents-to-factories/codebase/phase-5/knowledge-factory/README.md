# Lab 5.4: Autonomous Knowledge Factory

Plan topics, read sources in parallel, synthesize notes, and verify citations.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-5/knowledge-factory/lab_5_4_knowledge_factory.py --mock
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-5/knowledge-factory/lab_5_4_knowledge_factory.py
```

## Expected output (offline mock mode)

```text
Brief: A harness is the code around a model [harness.md]. Evals catch regressions [evals.md]. Agents
```

## Follow-along steps

1. Open `lab_5_4_knowledge_factory.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_5_4_knowledge_factory.py` and re-run.
