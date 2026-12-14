# AMENDMENT 20261211 (11 Dec 2026 SGT)

I raised the memory caps on the two GB10 hosts to 95% (11 Dec 2026, 07:17 SGT). This amendment makes the kit's memory limit configurable and changes nothing else.

- `launch/common.sh` `mem_projection_ok` and `fu_common.py` `gate`: the 0.85 limit is now `float(os.environ.get("MEM_CAP", "0.85"))`. The default is unchanged, so the 47 offline tests pass as before. The run sets `MEM_CAP=0.95`. `guard.sh` already cut at 95% and is unchanged.
- `run_all.sh`: `DEADLINE_EPOCH_OVERRIDE` (epoch seconds) replaces `date -d "today HH:MM"` when set, so a deadline can fall after midnight. `DEADLINE_HHMM` must still be set.
- PREREG.md is unchanged. The per-engine deviations (vLLM/SGLang `--gpu-memory-utilization 0.25` etc.) were forced by another vLLM server that was already running on the host (`resident-vllm`) as well as the old 85% line, and stay as preregistered, so nothing about the system under test changes. Only the margin check is relaxed.
