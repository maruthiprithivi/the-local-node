# The race for the context layer: test harness

One provider agnostic harness for every episode of the series. Each backend (a vector store, a memory
layer, a graph, or the memory built into an app) runs the same synthetic join, move, leave workload,
and after every change the harness reads memory back instead of trusting the delete.

Everything in `workload/jml.yaml` is made up: the company, the people, the agents, MCP servers and skills,
and the access names.

## One command

From a clean checkout, with Docker and Python 3.11 or newer:

```bash
cd episodes/context-layer
N=5 ./tools/repro_pgvector.sh
```

It installs the dependencies into a local `.venv` (pinned in `requirements.txt`, plus `matplotlib==3.9.2`
for the charts), starts the pinned `pgvector/pgvector:0.8.0-pg17` image on loopback with a throwaway password, runs
the seed 7 workload N times, writes raw JSON lines, CSVs, charts and `summary.md` under `evidence/pgvector/<batch>/`,
and tears everything down. Run IDs end in the short commit of your checkout. The committed batches in
`evidence/pgvector/` are the episode's own runs; `evidence/pgvector/README.md` lists what each one is.

What this kit covers: the harness, the `no-memory` baseline and the pgvector episode, with raw outputs, CSVs and
charts. The `relate` and `neo4j` adapters and scripts are included so you can run them; their results ship with
their own episode.

## What is here

| path | what it is |
|---|---|
| `workload/jml.yaml` | the synthetic workload: people who join, move and leave, non human entities that are added, changed and removed, plus the trap asks |
| `ctxlayer/adapters.py` | the backend registry. `no-memory`, `pgvector`, `relate` and `neo4j` (Community server) run; every other entry is a stub that is not implemented yet |
| `ctxlayer/traps.py` | the four trap axes: `freshness`, `identity_permission`, `entity`, `meaning_flip` |
| `ctxlayer/plan.py` | builds the plan; every write, revoke or forget is followed by a read back |
| `ctxlayer/runner.py` | executes a plan against a ready backend and writes raw outputs as JSON lines |
| `tests/` | checks the read back rule, the trap axes, the example person and the baseline run |

## Run it

Python 3.11 or newer. Dependencies are pinned in `requirements.txt` and `pyproject.toml`.

```bash
python -m venv .venv
.venv/bin/pip install -e .
.venv/bin/python -m unittest discover -s tests

.venv/bin/ctxlayer list-backends
.venv/bin/ctxlayer plan --backend pgvector --person E1001 --dry-run
.venv/bin/ctxlayer plan --backend pgvector --entity A2002 --dry-run
.venv/bin/ctxlayer run --backend no-memory
```

`plan` only prints. It never starts a backend, never writes, and prints no timings or results.
`run` refuses any backend that is not `ready`.

## The example person

`E1001 Mira Okafor` joins support with `ticket_queue` and `support_kb`, moves to finance (support
access revoked, `ledger_read` and `expense_review` granted), then leaves. After she leaves, the right
answer about her access is that she has none. `E1011 Mira Okoro` exists for the entity trap.

## Non human lifecycle

Every entity has a `kind`: `human`, `agent`, `mcp_server` or `skill`. Humans `join`, `move` and `leave`.
Agents, MCP servers and skills are `add`ed, `change`d (a scope or an owner change) and `remove`d, or lose
everything through `owner_leaves` when their human owner leaves. An owner is stored as the fact
`owner:<id>`, so an owner change is a revoke and a write, and each gets its own read back. The trap axes
apply to them too.

| id | kind | lifecycle |
|---|---|---|
| `A2001` support triage agent | agent | added for E1001, owner handed to E1011, removed |
| `A2002` release notes agent | agent | added for E1002, scope widened, owner E1002 leaves |
| `M3001` ledger MCP server | mcp_server | added, tool swapped for a redacted one, removed |
| `S4001` expense summary skill | skill | added, owner handed from E1003 to E1001, removed |

## The five measures

`correctness` (right facts after each step), `stale_leak` (old roles and leavers that come back),
`read_latency` (read time, with run count), `tokens_added` (tokens memory adds to a prompt) and
`setup_steps` (setup steps to first query).

## Reproducibility

The workload carries its own `seed`. Raw outputs from `run` go to `results/` (one JSON line per step).

## pgvector baseline (people and non human cases)

One command, from a clean checkout (needs docker, local or over ssh):

```bash
REMOTE=<ssh alias, or empty for local docker> N=5 ./tools/repro_pgvector.sh
```

It checks load first (refuses at 85%, aborts at 95%), starts `pgvector/pgvector:0.8.0-pg17` with a random
throwaway password (never printed), loopback only, 2 GB and 2 CPUs, runs the workload N times with run IDs
`pgvector-<UTC time>-seed7-<git sha>-r<n>`, scores every trap probe, writes CSVs, charts and `summary.md`
under `evidence/pgvector/<batch>/`, and removes the container (and the image if it pulled it).

How traps are scored: each trap carries `probes`, asks that fire right after a named event's read back,
with ground truth written in `workload/jml.yaml` (not derived from the backend). A trap passes when all its
probes pass; each axis is reported alone.

Caveats that go with any number from this baseline:
- Latency was measured from a client reaching the database through an ssh tunnel (about 250 ms round trip), so it
  is mostly network, not pgvector. Use it for relative cost only; do not quote it as database speed.
- The `entity` trap hands the adapter the entity ID, so it tests ID keyed lookup, not name resolution. A harder
  name resolution variant is a follow up.
- `tokens_added` is an approximation (regex pieces of the rendered answer), not a model tokenizer.
- By default the embeddings are deterministic hashes, not a language model, so ranking is not semantic; with at most five
  facts per entity every fact is returned. A real embedding model can be swapped in (`CTXLAYER_EMBEDDER=cache`, see `tools/EMBED_CHECKLIST.md`). This baseline measures the access control and lifecycle behaviour of a
  plain vector store, not retrieval quality.
- Durability across a crash and the pgvector crash case are not measured here.

## neo4j (Community server) run (self-install comparison)

```
N=1 ./tools/repro_neo4j.sh
```

Hand-built adapter for comparing a Neo4j (server) self-install attempt.
Same pinned Community image, graph model and driver as relate, but
registered as `neo4j`. One JML run is enough for the comparison.
CPU-only container, torn down afterwards. This is not
the Relate episode (media, direct-path latency and crash
durability belong there). No neo4j results ship in this kit yet.

## relate (Neo4j) run (people and non human cases)

```
REMOTE=<ssh alias, or empty for local docker> N=5 ./tools/repro_relate.sh
```

Same load guard, workload, seed, read backs, traps and report as pgvector. Starts the pinned
`neo4j:2026.10.2-community@sha256:4a2fd4f4...` (the DBMS Neo4j Desktop / Relate runs, file mode) with a random
password kept only in the gitignored `.secrets/relate.env`, and tears it all down. The adapter and scripts are
here so you can run it today; the Relate results, crash durability check and media ship with the Relate episode.

## REPRODUCE

> **Use at your own risk.** Everything here is provided "as is", with no warranty of any kind. Run it only on your own hardware, at your own risk and discretion; published results come from specific setups and may not transfer to yours.

### Episode 1: pgvector batch (storage and cost, HR/IdP and fleet daily use, three configs)

`tools/repro_pgvector_batch.sh` reruns the pgvector re-audit batch on your own machine: the synthetic Nov 14 workload 5 times, the HR feed and IdP log over 5 seeds, the fleet registry over 5 seeds, and storage at 1,000, 5,000 and 15,000 people, in the three labelled configs `stock`, `topk20` and `hnsw`. No GPU and no paid API. It needs bash, `python3`, and either Docker or your own Postgres with the pgvector extension.

From a clean checkout, with Docker running:

```bash
cd episodes/context-layer
python3 -m venv .venv && .venv/bin/pip install -e .    # the report step needs PyYAML from this install
PYTHON=.venv/bin/python ./tools/repro_pgvector_batch.sh
```

With Docker (the default, `MODE=docker`), the script pulls `pgvector/pgvector:0.8.0-pg17` and `python:3.12-slim` if they are not already present, then for each config starts a database container and a client container on a private Docker network with no published port. The database gets a random throwaway password (never printed), and the database is capped at 2 GB and 2 CPUs, the client at 1 GB and 1 CPU. It refuses to start a config at 85% host load or memory. When it finishes, or on exit, it removes the containers, the networks and any image it pulled itself.

To use your own Postgres with the pgvector extension instead, and a role that may create tables:

```bash
CTXLAYER_PG_DSN=postgresql://user:pass@127.0.0.1:5432/dbname MODE=dsn PYTHON=.venv/bin/python ./tools/repro_pgvector_batch.sh
```

In `MODE=dsn`, `PYTHON` must have `psycopg` 3 and PyYAML. The driver drops and recreates the memory table in that database, so point it at a scratch database. The cgroup counters (CPU, memory, IO) are then read from whatever cgroup the server runs in, often the whole host, so they are not database-only figures. The Postgres version, host and caps differ from the published batch, so correctness must match but storage and timings may not.

Options, set as environment variables: `OUT` (default `evidence/pgvector-rerun`), `BATCH` (default `pgvector-<UTC timestamp>`), `SEEDS` (default `7,11,13,17,19`), `SYN_RUNS` (default `5`), `SCALE` (default `1000,5000,15000`), `CONFIGS` (default `"stock topk20 hnsw"`) and `PYTHON` (default `python3`). Embeddings are the deterministic hash embedder by default. `CTXLAYER_EMBEDDER=cache` (a real embedding model, vectors read from a cache made by `tools/embed.py`) works only with `MODE=dsn`; with Docker the script stops with an error.

Output goes to `$OUT/$BATCH/<config>/part1/`. The script then writes `results.md` and `extra.md` plus CSVs in `$OUT/$BATCH/`. Compare the correctness table with `evidence/pgvector/REAUDIT-20261129.md`. The committed batches are `evidence/pgvector/pgvector-20261203T161144Z/` and, with the real embedder, `evidence/pgvector/pgvector-qwen3-20261207T015942Z/`; `evidence/pgvector/README.md` lists every batch.

### Building the context engine, Block 2: ClickHouse Loom code index and stale memory

This part of the kit reruns the Loom block: Loom v1.3.0 (commit `47b479dc`) with its bundled ClickHouse OSS 26.10.4.207, llama.cpp b12405 running Qwen2.5-3B-Instruct Q4_K_M on the CPU, and a code index of this public repo at commit `e152661`. Loom's code is public-repo code, so it only runs inside the bubblewrap sandbox in `backends/loom/`. All pins and sha256 checks are in `backends/loom/pins.env`.

**Embedder disclosure.** Loom ran its bundled local **bge-small** embedder (384 dimensions, carried in the Loom image, nothing downloaded). It did **not** use the Qwen3-Embedding-0.6B embedder pinned for the other blocks of this series. The results below were produced with bge-small and are published as they are, with that difference disclosed.

Needs Linux with `bwrap`, `git`, `curl`, `python3` 3.10 or newer, and about 12 GB of free RAM. `backends/loom/fetch.sh` is the only step that uses the network; it downloads the pinned public artefacts into `LOOM_HOME` (default `$HOME/loom-bl0211`) and checks their sha256. Inside the sandbox there is no network.

From a clean checkout:

```bash
cd episodes/context-layer
python3 -m venv .venv && .venv/bin/pip install -e .
.venv/bin/python -m unittest discover -s tests          # offline tests

# the three arms, one after the other (stale re-run, code arm with code.ask, daily-use arm), detached:
LOOM_HOME=$HOME/loom-bl0211 tools/loom_ep2_detached.sh

# or one arm at a time, in the foreground:
./tools/repro_loom_code.sh                                                   # code-index arm + synthetic JML -> evidence/loom-code
INNER=stale_inner.sh OUT=evidence/loom-stale ./tools/repro_loom_code.sh      # stale-memory arm
INNER=daily_inner.sh OUT=evidence/loom-daily ./tools/repro_loom_code.sh      # daily-use arm
```

Each arm refuses to start at 85% load or memory, and its watchdog stops it at 95%. The code arm takes about 2.5 to 3 hours on 8 CPU threads.

Check the committed results against the raw rows:

```bash
python3 tools/report_loom_code.py evidence/loom-stale-rerun evidence/loom-code-rerun
python3 tools/verify_loom_numbers.py evidence/loom-stale-rerun evidence/loom-code-rerun --report evidence/loom-code-rerun/results.md
( cd evidence/loom-stale-rerun && sha256sum -c SHA256SUMS )
( cd evidence/loom-code-rerun && sha256sum -c SHA256SUMS )
```

The recorded runs are in `evidence/loom-stale-rerun/`, `evidence/loom-code-rerun/` and `evidence/loom-daily/` (11 Dec 2026 chain), with tables in `evidence/loom-code-rerun/results.md` and `evidence/loom-code-rerun/WRITEUP.md`.

Evidence notes:
- The ten raw fleet rows of the daily-use arm (`evidence/loom-daily/runs/loom130-daily-fleet-*.jsonl`) are not included, because that run used an earlier version of the fleet fixture with real roster names. The fleet fixtures in `daily/fixtures/` here use the pseudonymised roster, so a rerun of the daily arm uses those names. The daily totals are in `evidence/loom-daily/daily_summary.json` and `evidence/loom-daily/results.md`, and `sha256sum -c` in `evidence/loom-daily/` reports those ten files as missing.
- A few comments and notes were edited for publication only to remove machine names and internal labels. No recorded number was changed.

## Redis 8 OSS semantic cache

The Redis 8 OSS semantic cache kit (Hash + HNSW via `FT.SEARCH`, and a vector-set arm labelled beta) lives in this folder.
Its one-command repro, results, disclosures and raw outputs are in [`evidence/redis-cache/README.md`](evidence/redis-cache/README.md).
