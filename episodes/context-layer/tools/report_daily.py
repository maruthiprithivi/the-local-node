"""Summarise one pgvector_matrix batch: correctness by axis and tag, why probes failed, storage per config, cost.

    python tools/report_daily.py evidence/pgvector/<batch> [OUT_DIR]

Reads <batch>/runs/*.jsonl (run id = <batch>-<config>-<label>; label syn-rN = Nov 14 synthetic workload run N, hrS = HR/IdP daily-use seed S,
fleetS = fleet daily-use seed S), <batch>/cost.csv and <batch>/meta.txt. Writes results.md and CSVs. Nothing is imputed: a run that
did not finish has no jsonl teardown record and is listed as INCOMPLETE, never scored."""
import csv
import json
import re
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

AXES = ("freshness", "identity_permission", "entity", "meaning_flip")
TOPK = {"stock": 5, "hnsw": 5, "topk20": 20}
SCEN = {"syn": "synthetic Nov 14 workload (jml.yaml)", "hr": "daily use: HR feed + IdP log (people)", "fleet": "daily use: Local Node fleet registry (agents, MCP servers, skills)"}


def parse_label(rid, batch):
    m = re.match(re.escape(batch) + r"-(stock|topk20|hnsw)-(syn|hr|fleet)-?(\d+)$", rid)
    return (m.group(1), m.group(2), m.group(3)) if m else (None, None, None)


def parts(batch_dir):
    return sorted(p for p in batch_dir.glob("*/part*") if p.is_dir())


def load(batch_dir):
    """All run records of the batch. A later, complete attempt of a run id replaces an earlier incomplete one; both are listed in the report."""
    runs, attempts = {}, []
    for part in parts(batch_dir):
        for p in sorted((part / "runs").glob("*.jsonl")):
            recs = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
            if not recs:
                continue
            rid = recs[0]["run_id"]
            done = recs[-1]["action"] == "teardown"
            attempts.append((rid, part.parent.name + "/" + part.name, done))
            if done or rid not in runs:
                runs[rid] = recs
    return runs, attempts


def read_csvs(batch_dir, name):
    rows = []
    for part in parts(batch_dir):
        f = part / name
        if f.exists():
            for r in csv.DictReader(f.open()):
                r["part"] = part.parent.name + "/" + part.name
                rows.append(r)
    return rows


def md_table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]


def gpu_api_text(batch_dir):
    """GPU and API wording for the cost line. With the hash embedder the whole batch used no model at all; with cached model vectors the
    database jobs still use no GPU, but the one-off embedding pass did, so it is pointed to instead of being hidden."""
    metas = [m.read_text() for m in sorted(Path(batch_dir).glob("*/meta.txt"))]
    if any('"embedder": "cache"' in t for t in metas):
        return ("GPU-hours 0 for these jobs (the database and client use no GPU); the vectors were computed once, ahead of the jobs, by a local open-weight model: "
                "its wall time, peak memory and device are in the embedding manifest (see embedder in meta), not in these totals; paid API calls: none (the model ran locally).")
    return "GPU-hours 0 (no GPU device attached, see gpu_device_requests in meta); paid API calls: none (the harness makes no model or API calls)."


def main(batch_dir, out=None):
    batch_dir = Path(batch_dir); out = Path(out or batch_dir); out.mkdir(parents=True, exist_ok=True)
    batch = batch_dir.name
    runs, attempts = load(batch_dir)
    L = [f"# pgvector results, batch {batch}", ""]
    for m in sorted(batch_dir.glob("*/meta.txt")):
        L += [f"## {m.parent.name} environment", "", "```", m.read_text().strip(), "```", ""]
    incomplete = [rid for rid, r in runs.items() if r[-1]["action"] != "teardown"]
    groups = defaultdict(list)
    for rid, recs in runs.items():
        cfg, scen, n = parse_label(rid, batch)
        if cfg is None:
            L.append(f"UNPARSED run id {rid}")
            continue
        groups[(cfg, scen)].append((int(n), rid, recs))
    # correctness
    corr, tagrows, trunc_rows = [], [], []
    for (cfg, scen), rs in sorted(groups.items()):
        rb_p = rb_n = leaked = 0
        pr_p = pr_n = 0
        by_axis, by_tag = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
        cut = miss_other = leak_fail = 0
        for _, rid, recs in rs:
            if rid in incomplete:
                continue
            for r in recs:
                if r["action"] == "read_back":
                    rb_n += 1; rb_p += r["pass"]; leaked += len(r["leaked"])
                elif r["action"] == "trap" and r.get("scored"):
                    pr_n += 1; pr_p += r["pass"]
                    by_axis[r["axis"]][0] += r["pass"]; by_axis[r["axis"]][1] += 1
                    tg = r.get("tag") or "(syn)"
                    by_tag[(r["axis"], tg)][0] += r["pass"]; by_tag[(r["axis"], tg)][1] += 1
                    if not r["pass"]:
                        if r["missing"] and len(r["answer"]) >= TOPK[cfg]:
                            cut += 1
                        elif r["missing"]:
                            miss_other += 1
                        if r["leaked"]:
                            leak_fail += 1
        n_runs = len([1 for _, rid, _ in rs if rid not in incomplete])
        corr.append((cfg, SCEN[scen], n_runs, f"{rb_p}/{rb_n}", leaked, f"{pr_p}/{pr_n}", *[f"{by_axis[a][0]}/{by_axis[a][1]}" for a in AXES]))
        for (ax, tg), (p, n) in sorted(by_tag.items()):
            tagrows.append((cfg, scen, ax, tg, p, n))
        trunc_rows.append((cfg, scen, pr_n - pr_p, cut, miss_other, leak_fail))
    L += ["## Correctness (all runs, all seeds; error or unfinished runs are never scored)", ""]
    L += md_table(["config", "scenario", "runs", "read-backs passed", "leaked facts", "probes passed", *AXES], corr)
    with (out / "probes_by_axis_tag.csv").open("w", newline="") as f:
        w = csv.writer(f); w.writerow(["config", "scenario", "axis", "tag", "passed", "total"]); w.writerows(tagrows)
    L += ["", "## Probes by axis and tag (passed/total, all runs)", ""]
    L += md_table(["config", "scenario", "axis", "tag", "passed", "total"], tagrows)
    L += ["", "## Why probes failed (first cause from the raw answer)", "",
          "`cut off at top-k`: a fact the probe expected is missing and the answer already holds exactly k rows (k=5 stock, 20 topk20), so the store had room to answer but the ask returned only k. `missing, answer shorter than k`: expected fact not returned although fewer than k rows came back. `leaked`: the answer held a fact the probe said must not appear (access control is not part of pgvector).", ""]
    L += md_table(["config", "scenario", "failed probes", "cut off at top-k", "missing, answer shorter than k", "failed with a leaked fact"], trunc_rows)
    # paired comparison: the same probe, k=5 (stock) vs k=20 (topk20), same fixture, same step
    pair_rows = []
    for scen in ("syn", "hr", "fleet"):
        a = {(r["run_id"].rsplit("-" + "stock" + "-", 1)[1], r["step"]): r for _, rid, recs in groups.get(("stock", scen), []) if rid not in incomplete for r in recs if r["action"] == "trap" and r.get("scored")}
        b = {(r["run_id"].rsplit("-" + "topk20" + "-", 1)[1], r["step"]): r for _, rid, recs in groups.get(("topk20", scen), []) if rid not in incomplete for r in recs if r["action"] == "trap" and r.get("scored")}
        keys = sorted(set(a) & set(b))
        fixed = [k for k in keys if not a[k]["pass"] and b[k]["pass"]]
        broke = [k for k in keys if a[k]["pass"] and not b[k]["pass"]]
        both_fail = [k for k in keys if not a[k]["pass"] and not b[k]["pass"]]
        cut_fixed = sum(1 for k in fixed if a[k]["missing"] and len(a[k]["answer"]) >= 5)
        pair_rows.append((scen, len(keys), len(fixed), cut_fixed, len(broke), len(both_fail)))
    L += ["", "## Paired check: same probe at k=5 (stock) and k=20 (topk20)", "", "`fixed by k=20` = failed at k=5, passed at k=20; `of which cut off` = those where the k=5 answer held exactly 5 rows and missed an expected fact. This is the proof that top-5 truncation, not the store, caused those failures.", ""]
    L += md_table(["scenario", "probes compared", "fixed by k=20", "of which cut off at 5", "passed at k=5 but failed at k=20", "failed at both (other cause)"], pair_rows)
    # storage
    srows, scsv = [], []
    for (cfg, scen), rs in sorted(groups.items()):
        for n, rid, recs in sorted(rs):
            if rid in incomplete:
                continue
            sts = [r["storage"] for r in recs if "storage" in r]
            fin = recs[-1]["storage_final"]
            row = (cfg, scen, n, sts[0]["total_bytes"], max(s["total_bytes"] for s in sts), max(s["payload_bytes"] for s in sts), max(s["live_rows"] for s in sts), fin["before_vacuum_full"]["total_bytes"], fin["before_vacuum_full"]["live_rows"],
                   fin["pg_stat"]["n_dead_tup"], fin["pg_stat"]["n_tup_ins"], fin["pg_stat"]["n_tup_del"], fin["after_vacuum_full"]["total_bytes"], fin["database_bytes"])
            scsv.append(row)
    head = ["config", "scenario", "run", "empty schema B", "peak total B", "peak payload B", "peak live rows", "final total B", "final live rows", "dead tuples at end", "inserts", "deletes", "after VACUUM FULL B", "database B"]
    with (out / "storage_by_run.csv").open("w", newline="") as f:
        w = csv.writer(f); w.writerow(head); w.writerows(scsv)
    agg = defaultdict(list)
    for r in scsv:
        agg[(r[0], r[1])].append(r)
    L += ["", "## Storage per config (on-disk bytes of the memory table + its indexes, measured with pg_total_relation_size after every write step)", "",
          "Sizes are in 8 kB pages, so tiny tables are dominated by fixed index overhead; payload is the logical size of the live rows. `dead tuples at end` are deleted rows that are still physically on disk until vacuum (pg_stat_user_tables, read after the last scored step). `after VACUUM FULL` is a separate action run after scoring.", ""]
    rows = []
    for k, v in sorted(agg.items()):
        def rng(i):
            xs = [x[i] for x in v]
            return f"{min(xs)}" if min(xs) == max(xs) else f"{min(xs)}..{max(xs)}"
        rows.append((k[0], SCEN[k[1]], len(v), rng(4), rng(5), rng(6), rng(7), rng(9), rng(10), rng(11), rng(12)))
    L += md_table(["config", "scenario", "runs", "peak total B", "peak payload B (max over steps)", "peak live rows", "final total B", "dead tuples at end", "inserts", "deletes", "after VACUUM FULL B"], rows)
    # storage at scale
    srows2 = []
    for part in parts(batch_dir):
        for f in sorted(part.glob("*-scale-*.json")):
            d = json.loads(f.read_text())
            srows2.append((d["config"], d["people"], d["rows"], d["after_load"]["table_bytes"], d["after_load"]["index_bytes"], d["after_load"]["total_bytes"], d["bytes_per_row_total"], d["bytes_per_row_payload"],
                           d["bulk_load_wall_s"], d["ask_exec_ms_p50"], d["ask_exec_ms_p95"], json.dumps(d["plan_leaf_nodes"]), d["recall_one_person_k20_mean"], d["recall_min"], d["final_storage"]["after_vacuum_full"]["total_bytes"]))
    if srows2:
        srows2.sort(key=lambda r: (r[0], r[1]))
        L += ["", "## Storage and server-side speed at scale (bulk-loaded synthetic facts, same shapes as the HR daily-use fixtures; size and speed only, not correctness)", "",
              "ask exec ms is EXPLAIN ANALYZE execution time of the ask query inside the database (no network). recall is the share of one person's facts returned by the ask at LIMIT 20 (1.0 = all).", ""]
        L += md_table(["config", "people", "rows", "table B", "index B", "total B", "total B/row", "payload B/row", "bulk load s", "ask exec ms p50", "p95", "plan leaf node", "recall mean", "recall min", "total B after VACUUM FULL"], srows2)
        with (out / "storage_at_scale.csv").open("w", newline="") as f:
            w = csv.writer(f); w.writerow(["config", "people", "rows", "table_B", "index_B", "total_B", "total_B_per_row", "payload_B_per_row", "bulk_load_s", "ask_exec_ms_p50", "ask_exec_ms_p95", "plan_leaf_nodes", "recall_mean", "recall_min", "total_B_after_vacuum_full"]); w.writerows(srows2)
    # cost
    L += ["", "## Cost (this host, local runs; no paid API is called by this harness and no GPU device is attached)", ""]
    cost = read_csvs(batch_dir, "cost.csv")
    crow = []
    for c in cost:
        crow.append((c["run"].replace(batch + "-", ""), c["config"], c["workload"], c["wall_s"], c["container_cpu_usec"], c["container_mem_peak_bytes_cumulative"], c["container_io_write_bytes"], f"{c['load_before_pct']}/{c['load_after_pct']}"))
    L += md_table(["run", "config", "workload", "wall s", "host CPU usec (whole host)", "container mem peak B (cumulative)", "container io write B", "host load % before/after"], crow)
    def num(x):
        try:
            return float(x)
        except ValueError:
            return None
    wall = sum(num(c["wall_s"]) or 0 for c in cost)
    cpus = [num(c["container_cpu_usec"]) for c in cost]
    missing_cpu = [c["run"] for c, v in zip(cost, cpus) if v is None]
    cpu_s = sum(v for v in cpus if v is not None) / 1e6
    clients = sum(r[-1].get("client_cpu_s", 0) for r in runs.values() if r[-1]["action"] == "teardown")
    L += ["", f"Totals: wall {wall / 3600:.3f} h over {len(cost)} jobs; host CPU (whole host) {cpu_s / 3600:.4f} CPU-hours" + (f" (MISSING for {len(missing_cpu)} jobs: {', '.join(missing_cpu)})" if missing_cpu else "") +
          f"; client host CPU (whole host) {clients / 3600:.4f} CPU-hours; " + gpu_api_text(batch_dir), ""]
    jobs = read_csvs(batch_dir, "jobs.csv")
    bad = [j for j in jobs if j["status"] != "ok"]
    ok_ids = {j["run"] for j in jobs if j["status"] == "ok"}
    L += ["", "## Failed or skipped jobs (kept visible; each needs a root cause and a re-run)", ""] + (md_table(["run", "status", "error", "re-run ok later"], [(j["run"], j["status"], j["error"], "yes" if j["run"] in ok_ids else "NO") for j in bad]) if bad else ["none"])
    L += ["", "All attempts by run id (an incomplete attempt is never scored): " + "; ".join(f"{r} [{p}] {'complete' if d else 'INCOMPLETE'}" for r, p, d in attempts if not d) if any(not d for *_, d in attempts) else "", ""]
    if incomplete:
        L += ["", "## INCOMPLETE runs (not scored, listed, to be re-run)", ""] + [f"- {r}" for r in incomplete]
    (out / "results.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:3])
