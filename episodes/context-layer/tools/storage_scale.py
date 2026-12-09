"""Storage, build cost and server-side query cost of the pgvector memory table at realistic sizes. Measured, never estimated.

    CTXLAYER_PG_DSN=... CTXLAYER_PG_CONFIG=stock|hnsw python tools/storage_scale.py --people 5000 --seed 7 --out results.json

Loads N people with the same fact shapes the daily-use workload uses (dept, title, manager, apps, groups) by COPY into the
config's schema, then records: bytes (table, indexes, total, payload), load wall time, the plan and the server-side execution time of the
ask query (EXPLAIN ANALYZE, so no network in it), and filtered-search recall (does ask return all of one person's facts). These rows are
bulk loaded synthetic facts; they say nothing about correctness, only about size and speed."""
import argparse
import json
import os
import random
import statistics as st
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "daily"))
from ctxlayer import embedder  # noqa: E402
from ctxlayer.pgvector_adapter import PgVector, embed, CONFIGS  # noqa: E402
from gen_jml_exports import DEPTS, dept_facts  # noqa: E402


def facts_for(rng, wid, n):
    dept = rng.choice(list(DEPTS))
    title = rng.choice(DEPTS[dept]["titles"])
    mgr = "W%05d" % (10001 + rng.randrange(n))
    return sorted(dept_facts(dept, title, mgr))


def scale_people(people_n, seed=7):
    """The synthetic people of one scale point: (rng, {worker id: sorted facts}). Shared with tools/build_embed_inputs.py so the
    texts embedded ahead of time are exactly the texts this module loads and asks."""
    rng = random.Random(f"scale:{seed}:{people_n}")
    people = {"W%05d" % (10001 + i): None for i in range(people_n)}
    for w in people:
        people[w] = facts_for(rng, w, people_n)
    return rng, people


def scale_sample(rng, people, probes):
    """The workers whose ask is timed (drawn right after the people, from the same rng)."""
    return rng.sample(sorted(people), min(probes, len(people)))


def scale_question(w):
    return f"What can {w} access?"


def measure_scale(people_n, seed=7, probes=100):
    """Load people_n synthetic people into the configured pgvector schema and return the measurements (a dict)."""
    rng, people = scale_people(people_n, seed)
    ad = PgVector()
    ad.setup()
    cfg = ad.config
    empty = ad.measure()
    prep_s = 0.0
    if embedder.get().describe()["embedder"] == "cache":
        # a real model's vectors are rendered to text once per distinct fact before the timer starts, so the bulk load time is the database's;
        # the hash embedder is cheap and stays inside the timer as in the 4 Dec batch (embed_prep_s is then 0)
        t_prep = time.perf_counter()
        for f in {f for fs in people.values() for f in fs}:
            embed(f, "document")
        prep_s = time.perf_counter() - t_prep
    t0 = time.perf_counter()
    n_rows = 0
    with ad.conn.cursor() as cur:
        with cur.copy("COPY memory (entity_id, fact, embedding) FROM STDIN") as cp:
            for w, fs in people.items():
                for f in fs:
                    cp.write_row((w, f, embed(f, "document")))
                    n_rows += 1
    load_s = time.perf_counter() - t0
    ad.conn.execute("ANALYZE memory")
    loaded = ad.measure()
    sample = scale_sample(rng, people, probes)
    exec_ms, plan_ms, nodes, recalls = [], [], {}, []
    for w in sample:
        q = embed(scale_question(w), "query")
        r = ad.conn.execute("EXPLAIN (ANALYZE, FORMAT JSON) SELECT fact FROM memory WHERE entity_id = %s ORDER BY embedding <=> %s::" + ad.vtype() + " LIMIT 20", (w, q)).fetchone()[0][0]
        exec_ms.append(r["Execution Time"]); plan_ms.append(r["Planning Time"])
        node = r["Plan"]
        while node.get("Plans"):
            node = node["Plans"][0]
        key = node["Node Type"] + (" " + node["Index Name"] if node.get("Index Name") else "")
        nodes[key] = nodes.get(key, 0) + 1
        got = {x[0] for x in ad.conn.execute("SELECT fact FROM memory WHERE entity_id = %s ORDER BY embedding <=> %s::" + ad.vtype() + " LIMIT 20", (w, q)).fetchall()}
        recalls.append(len(got & set(people[w])) / len(set(people[w])))
    fin = ad.final_storage()
    res = {"config": cfg, "config_label": CONFIGS[cfg][1], "people": people_n, "rows": n_rows, "seed": seed,
           "empty_schema": empty, "after_load": loaded, "final_storage": fin, "bulk_load_wall_s": round(load_s, 3),
           "embedder": embedder.get().describe(), "embed_prep_s": round(prep_s, 3), "vector_dim": embedder.dim(), "pg_column_type": ad.vtype(),
           "bytes_per_row_total": round(loaded["total_bytes"] / n_rows, 1), "bytes_per_row_payload": round(loaded["payload_bytes"] / n_rows, 1),
           "ask_exec_ms_p50": round(st.median(exec_ms), 4), "ask_exec_ms_p95": round(sorted(exec_ms)[int(0.95 * (len(exec_ms) - 1))], 4), "ask_plan_ms_p50": round(st.median(plan_ms), 4),
           "plan_leaf_nodes": nodes, "recall_one_person_k20_mean": round(st.mean(recalls), 4), "recall_min": round(min(recalls), 4), "probes": len(sample),
           "pg_version": ad.conn.execute("show server_version").fetchone()[0]}
    ad.teardown()
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--people", type=int, required=True)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--probes", type=int, default=100)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = measure_scale(a.people, a.seed, a.probes)
    Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=True))
    print(json.dumps({k: res[k] for k in ("config", "people", "rows", "bytes_per_row_total", "bulk_load_wall_s", "ask_exec_ms_p50", "recall_one_person_k20_mean", "plan_leaf_nodes")}))


if __name__ == "__main__":
    main()
