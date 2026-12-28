# Lab 4.2: Trajectory Benchmark Harness

Grade tool-call sequences and pass rates across a small isolated benchmark suite.

## Run offline (no API key needed)

```bash
pip install -r codebase/requirements.txt
python codebase/phase-4/trajectory-benchmark/lab_4_2_trajectory_benchmark.py --mock
```

## Run with a live OpenAI-compatible API key

```bash
export OPENAI_API_KEY="your-key"
python codebase/phase-4/trajectory-benchmark/lab_4_2_trajectory_benchmark.py
```

## Expected output (offline mock mode)

```text
Benchmark: 2/3 solved, 2/3 with a sound trajectory
```

## Follow-along steps

1. Open `lab_4_2_trajectory_benchmark.py` and read the main loop from top to bottom.
2. Run it in `--mock` mode first to watch the exact steps print out.
3. Try the `# TWEAK & TEST:` exercises inside `lab_4_2_trajectory_benchmark.py` and re-run.
