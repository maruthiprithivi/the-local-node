"""List every text the pgvector harness can ask a model to embed, once each, for tools/embed.py.

    python tools/build_embed_inputs.py --out embed-inputs/inputs.jsonl [--seeds 7,11,13,17,19] [--scale 1000,5000,15000] [--scale-seed 7] [--probes 100]

Two roles, never merged (a model embeds a question with an instruction and a stored fact without one):
  document  every fact a write step stores, and every synthetic fact the storage-at-scale jobs bulk load
  query     every question a trap asks, and every "What can <id> access?" the scale jobs time
Sources are exactly the ones tools/pgv_driver.py runs: the Nov 14 synthetic workload, the HR/IdP and fleet daily-use fixtures for each seed,
and the scale points (same generator and same rng as tools/storage_scale.py). Texts are deduplicated by (role, text); the file is sorted, one
JSON object per line {key, role, text}, key = sha256(role + newline + text). Also writes <out>.counts.json (occurrences and distinct texts per source).
The adapter raises if it ever asks for a text that is not in the embedded set, so a miss is loud, never a silent fallback."""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tools"))
sys.path.insert(0, str(HERE / "daily"))

from ctxlayer import adapters, plan, workload  # noqa: E402
from ctxlayer.embedder import text_key  # noqa: E402


def workload_texts(path=None):
    """(documents, queries, occurrences) the pgvector adapter embeds when a workload runs."""
    wl = workload.load(path) if path else workload.load()
    docs, qs, occ = set(), set(), 0
    for s in plan.build(wl, adapters.get("pgvector")):
        if s.action == "write":
            for f in s.facts:
                docs.add(f); occ += 1
        elif s.action == "trap":
            qs.add(s.trap.ask); occ += 1
    return docs, qs, occ


def scale_texts(people_n, seed, probes):
    import storage_scale as ss
    rng, people = ss.scale_people(people_n, seed)
    docs = {f for fs in people.values() for f in fs}
    qs = {ss.scale_question(w) for w in ss.scale_sample(rng, people, probes)}
    return docs, qs, sum(len(fs) for fs in people.values()) + len(qs)


def collect(seeds, scale, scale_seed, probes):
    sources = {"workload/jml.yaml (synthetic Nov 14 workload)": workload_texts()}
    for kind in ("hr-idp", "fleet"):
        for s in seeds:
            sources[f"daily/fixtures/{kind}-seed{s}"] = workload_texts(HERE / "daily" / "fixtures" / f"{kind}-seed{s}" / "workload.yaml")
    for n in scale:
        sources[f"scale {n} people (seed {scale_seed}, {probes} timed asks)"] = scale_texts(n, scale_seed, probes)
    return sources


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", default="7,11,13,17,19")
    ap.add_argument("--scale", default="1000,5000,15000")
    ap.add_argument("--scale-seed", type=int, default=7)
    ap.add_argument("--probes", type=int, default=100)
    a = ap.parse_args(argv)
    seeds = [int(x) for x in a.seeds.split(",") if x]
    scale = [int(x) for x in a.scale.split(",") if x]
    sources = collect(seeds, scale, a.scale_seed, a.probes)
    docs = set().union(*(d for d, _, _ in sources.values()))
    qs = set().union(*(q for _, q, _ in sources.values()))
    rows = [{"key": text_key("document", t), "role": "document", "text": t} for t in sorted(docs)]
    rows += [{"key": text_key("query", t), "role": "query", "text": t} for t in sorted(qs)]
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows))
    counts = {"documents": len(docs), "queries": len(qs), "total": len(rows),
              "occurrences_before_dedup": sum(o for _, _, o in sources.values()),
              "per_source": {k: {"occurrences": o, "distinct_documents": len(d), "distinct_queries": len(q)} for k, (d, q, o) in sources.items()}}
    Path(str(out) + ".counts.json").write_text(json.dumps(counts, indent=1, sort_keys=True))
    print(json.dumps({k: counts[k] for k in ("documents", "queries", "total", "occurrences_before_dedup")}))


if __name__ == "__main__":
    main()
