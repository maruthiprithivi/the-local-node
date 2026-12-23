# prefix-reuse follow-up (stock baseline and daily use), prepared 5 Dec 2026

## REPRODUCE

> **Use at your own risk.** This kit is provided "as is", with no warranty of any kind. Run it only on your own hardware, at your own risk and discretion. The results come from one setup (one host, one model, one seed) and may not transfer to yours.

Plan and tooling for two follow-up runs to BL-0031 (`episodes/prefix-reuse-3way`, commit `e152661`). **The runs are done (11 Dec 2026):** results, validity notes and the deviations are in `RESULTS.md`; the raw files are in `evidence/`.

- `PREREG.md`: what is measured, what "stock" means, hypotheses, failure rules, comparability breaks, gaps. Read first.
- `run_all.sh` (all engines), `launch/run_engine.sh` (one engine), `run1_stock_prefix.py`, `run2_daily_use.py`, `analyze_run*.py`, `compare_bl0031.py`.
- `workload.jsonl` (built by `build_workload.py`, a scripted replay with real tool outputs from this public repo; not a recording of a human session), `RENDER_HASH`, `SHA256SUMS`.
- `mock_engines.py` and `tests/`: off-box self-tests. `python3 -m unittest tests.test_pipeline tests.test_stockcheck tests.test_guard tests.test_ladder tests.test_orchestration`
- `guard.sh`: thermal, throttle and memory guard. It removes only containers labelled `pr-fu=1`.

Nothing in this directory arms a timer or calls a live model. Starting a run is a manual step.
