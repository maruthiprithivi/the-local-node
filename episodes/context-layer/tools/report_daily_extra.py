"""Extra tables for a pgvector batch: step latency (client and database on the same host), probes by subject kind for the synthetic
workload (split by subject kind), dead-tuple facts, size shrink after VACUUM FULL. Usage: report_daily_extra.py evidence/pgvector/<batch>"""
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ctxlayer import workload  # noqa: E402


def detect_mode(batch: Path) -> str:
    """Return dsn, docker, or unknown from the batch's per-config meta.txt files."""
    modes = set()
    for m in sorted(batch.glob("*/meta.txt")):
        text = m.read_text()
        mode_line = next((ln for ln in text.splitlines() if ln.startswith("mode:")), "")
        if mode_line:
            modes.add(mode_line.split(":", 1)[1].strip().split()[0].lower())
        elif "db image:" in text or "private docker network" in text:
            modes.add("docker")
    if modes == {"dsn"}:
        return "dsn"
    if modes == {"docker"}:
        return "docker"
    return "unknown"


def step_latency_heading(mode: str) -> str:
    if mode == "dsn":
        return "## Step latency in ms (client and local Postgres on the same host, no container; NOT comparable with the Nov 14 ssh-tunnel latency)"
    if mode == "docker":
        return "## Step latency in ms (client container and database container on the same host network; NOT comparable with the Nov 14 ssh-tunnel latency)"
    return "## Step latency in ms (client and database on the same host; NOT comparable with the Nov 14 ssh-tunnel latency)"


def pct(xs, q):
    xs = sorted(xs)
    return xs[int((len(xs) - 1) * q)]


def build_extra(batch: Path) -> str:
    recs = defaultdict(list)
    for p in sorted(batch.glob("*/part*/runs/*.jsonl")):
        rs = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
        cfg = rs[0]["run_id"].split("-")[-3]   # <batch>-<config>-<scenario>-<n>; the batch id itself may contain hyphens
        scen = rs[0]["run_id"].split("-")[-2]
        recs[(cfg, scen)] += rs
    kind_of = {e.id: e.kind for e in workload.load().entities}
    L = ["# Extra tables", "", step_latency_heading(detect_mode(batch)), "", "| config | scenario | op | n | p50 | p95 | max |", "|---|---|---|---|---|---|---|"]
    for (cfg, scen), rs in sorted(recs.items()):
        for op, key, act in (("read_back", "read_s", "read_back"), ("ask", "ask_s", "trap"), ("write/revoke/forget", "write_s", None)):
            xs = [r[key] * 1000 for r in rs if key in r]
            if xs:
                L.append(f"| {cfg} | {scen} | {op} | {len(xs)} | {st.median(xs):.2f} | {pct(xs, .95):.2f} | {max(xs):.2f} |")
    L += ["", "## Synthetic workload (stock, 5 runs): probes by subject kind (split by subject kind)", "", "| axis | kind | passed | total |", "|---|---|---|---|"]
    by = defaultdict(lambda: [0, 0])
    for r in recs[("stock", "syn")]:
        if r["action"] == "trap" and r.get("scored"):
            k = kind_of[r["probe"]["entity"]]; by[(r["axis"], k)][0] += r["pass"]; by[(r["axis"], k)][1] += 1
    L += [f"| {a} | {k} | {p} | {n} |" for (a, k), (p, n) in sorted(by.items())]
    L += ["", "## Deleted rows still on disk, and what VACUUM FULL gave back (final step of every run)", "", "| config | scenario | runs | deletes | dead tuples at end | autovacuum runs | total B before -> after VACUUM FULL |", "|---|---|---|---|---|---|---|"]
    for (cfg, scen), rs in sorted(recs.items()):
        fins = [r["storage_final"] for r in rs if "storage_final" in r]
        if not fins:
            continue
        d = [f["pg_stat"]["n_tup_del"] for f in fins]; dead = [f["pg_stat"]["n_dead_tup"] for f in fins]; av = [f["pg_stat"]["autovacuum_count"] for f in fins]
        bf = [f["before_vacuum_full"]["total_bytes"] for f in fins]; af = [f["after_vacuum_full"]["total_bytes"] for f in fins]
        L.append(f"| {cfg} | {scen} | {len(fins)} | {sum(d)} | {sum(dead)} | {sum(av)} | {min(bf)}..{max(bf)} -> {min(af)}..{max(af)} |")
    return "\n".join(L) + "\n"


def main(argv=None):
    argv = sys.argv if argv is None else argv
    b = Path(argv[1])
    text = build_extra(b)
    (b / "extra.md").write_text(text)
    print(text, end="")


if __name__ == "__main__":
    main()
