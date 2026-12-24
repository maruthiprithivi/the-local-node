"""Summarise the raw loom run JSONL files: read backs, the four trap axes, latencies. Usage: summarize.py RUNS_DIR"""
import json, statistics as st, sys
from collections import defaultdict
from pathlib import Path

out = {}
for p in sorted(Path(sys.argv[1]).glob("*.jsonl")):
    recs = [json.loads(l) for l in p.read_text().splitlines()]
    rb = [r for r in recs if r["action"] == "read_back"]
    tr = [r for r in recs if r["action"] == "trap" and r.get("scored")]
    ax = defaultdict(lambda: [0, 0])
    for r in tr:
        ax[r["axis"]][1] += 1; ax[r["axis"]][0] += int(r["pass"])
    ms = lambda k: [r[k] * 1000 for r in recs if k in r]
    asks = ms("ask_s")
    out[p.stem] = {
        "read_back": {"pass": sum(r["pass"] for r in rb), "total": len(rb),
                      "failed_steps": [r["step"] for r in rb if not r["pass"]]},
        "trap_probes_by_axis": {a: {"pass": v[0], "total": v[1]} for a, v in sorted(ax.items())},
        "trap_leaks": sum(1 for r in tr if r["leaked"]), "trap_misses": sum(1 for r in tr if r["missing"]),
        "ask_ms_median": round(st.median(asks), 1) if asks else None, "ask_ms_max": round(max(asks), 1) if asks else None,
        "write_ms_median": round(st.median(ms("write_s")), 1) if ms("write_s") else None,
        "ask_abstained": sum(1 for r in recs if (r.get("ask_detail") or {}).get("abstain")),
        "ask_synth_input_tokens_median": (lambda v: st.median(v) if v else None)([r["ask_detail"]["synth_input_tokens"] for r in recs if (r.get("ask_detail") or {}).get("synth_input_tokens")]),
        "setup_s": next((round(r["setup_s"], 3) for r in recs if "setup_s" in r), None),
    }
print(json.dumps(out, indent=1))
