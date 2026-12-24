# BL-0211 technical write-up, regenerated on the 11 Dec 2026 re-run chain

Regenerated Tue 15 Dec 2026 SGT, offline. Supersedes the stale, citation and daily sections of `evidence/loom-code/WRITEUP.md`, which describe the 30 Nov first runs. Scored inputs: `evidence/loom-stale-rerun`, `evidence/loom-code-rerun`, `evidence/loom-daily`, all from chain `ep2-chain-20261211T041123Z` on one Linux test host (harness 89a6bb6+cd968b8).

Checks run 15 Dec 2026 morning SGT: `sha256sum -c` on all three SHA256SUMS passed; `python tools/verify_loom_numbers.py evidence/loom-stale-rerun evidence/loom-code-rerun --report evidence/loom-code-rerun/results.md` exited 0 ("All report tables and recorded gates match raw evidence."). Unit plus real-library tests in the code re-run sandbox: 38 tests, OK (`evidence/loom-code-rerun/unit.log`). Sandbox check: egress to five external hosts blocked, no key-like environment inherited, root read-only, home /state (`evidence/loom-code-rerun/sandbox-check.txt`).

## Pins

Loom v1.3.0 at 47b479dcdae4c089aef2690428fa4c9a8f54554c, bundled ClickHouse OSS 26.10.4.207, llama.cpp b12405, Qwen2.5-3B-Instruct Q4_K_M on CPU, ripgrep 14.1.1, public the-local-node at e152661c671ec14acfde55af37f1a7a0b9f7b2f5, bubblewrap 0.9.0, cpuset 0-15 (`evidence/loom-daily/versions.txt`, same pins in the other two). Embedder: the image-local bge-small, dim 384 (`evidence/loom-stale-rerun/backfill.log`). This is not the series' shared Qwen3-Embedding-0.6B pin; see Gaps.

Index: 548 of 623 files, 75 excluded, 3150 chunks, 2228 symbols, 0 backfill errors (same counts in the stale and code re-runs).

## Stale memory (evidence/loom-stale-rerun/code/stale.jsonl, 60 rows, 0 errors)

| kind | planned | final states | reported |
| --- | --- | --- | --- |
| rename | 10 | 9 moved, 1 changed | followed 9/10 |
| signature | 10 | 9 changed, 1 not linked | flagged 9/10 |
| delete | 10 | 10 missing; all 10 absent from default search afterwards | flagged 10/10 |
| body | 10 | 10 changed | flagged 10/10 |
| noop control | 10 | 9 fresh, 1 not linked | false flags 0/10 |
| bystander control | 10 | 9 fresh, 1 not linked | false flags 0/10 |

Headlines: strict stale flag (signature + delete) 19/20; rename followed 9/10; body flag 10/10; control false flag 0/20.

The three not-linked rows (`render` signature, `latest` noop, `record` bystander) never had a fresh link before the change (`state_before` none), so they stay in the denominator as not linked. The one rename that ended `changed` is `bootstrap` renamed to `bootstrap_v2`. Link states only; whether an agent acted on them was not measured.

The 30 Nov first passes are superseded: the first official run's stale phase failed at planning (per_path=2 gave 53 applicable targets, 60 needed; fixed in PLAN addendum 2), and the 30 Nov stale rerun had 2 error rows from our own probe and plan defects (a noop on a one-line def, and a delete of a function in a file Loom excludes), fixed in f10b50a (PLAN addendum 3). The 11 Dec re-run uses the fixed plan on a fresh stack.

## Where-is retrieval (evidence/loom-code-rerun/code/retrieval.jsonl; Set A is the headline)

| arm | Set A file@5 | Set A unit@5 | Set A median prompt tokens | Set A p50 / p95 ms |
| --- | --- | --- | --- | --- |
| loom_hybrid_rerank_none | 27/30 | 24/30 | 2932.5 | 142.1 / 180.2 |
| loom_deployment_default | 27/30 | 24/30 | 2931.5 | 141.4 / 216.4 |
| loom_vector_only | 28/30 | 26/30 | 2903.5 | 116.1 / 133.3 |
| loom_lexical_only | 14/30 | 13/30 | 2816.5 | 118.9 / 197.4 |
| ripgrep_all_text_files | 16/30 | n/a | 39472.5 (capped 3161.5) | 105.8 / 142.4 |
| ripgrep_code_files_only | 26/30 | n/a | 23906 (capped 3239.5) | 77.2 / 107.8 |

Set B (15 supplementary questions): hybrid 14/15, vector-only 15/15, code-only ripgrep 15/15. Paired Set A file hits, hybrid and code-only ripgrep: Loom only 3, grep only 2, both 24, neither 1, exact sign p = 1. Set A headline misses for the hybrid arm: W03, W21, W22. 270 logged rows, 0 errors.

code.ask citations (evidence/loom-code-rerun/code/ask.jsonl, 30 rows): file@5 26/30, unit@5 23/30, 0 errors, 0 without citations, 0 abstained; p50 / p95 34 / 61.4 s. One row (W07) is a cache hit at 0.027 s; the other 29 are misses, and their p50 / p95 are 34.2 / 61.4 s. Only citations are graded, not answer text.

G17 isolation smoke passed; G5 token-cap probe GO (12 items, 29 calls, 0 capped, 0 errors).

## Daily use (evidence/loom-daily/daily_summary.json, sha256 4b3219d7…, 20 runs, seeds 7 11 13 17 19)

| scenario and mode | read-backs | entity | freshness | identity_permission | meaning_flip |
| --- | --- | --- | --- | --- | --- |
| fleet, ask | 298/321 | 25/25 | 59/75 | 25/46 | 0/35 |
| fleet, search | 298/321 | 25/25 | 60/75 | 26/46 | 0/35 |
| HR/IdP, ask | 657/657 | 5/15 | 53/128 | 0/80 | 0/76 |
| HR/IdP, search | 657/657 | 6/15 | 53/128 | 0/80 | 0/76 |

`probes_by_axis_tag.csv` holds only its header, so per-tag splits are not available from this chain. `identity_permission` is not an access-control result: in single-user mode there is no authenticated asker.

The synthetic JML seed-7 runs inside the code re-run: read-back 23/23 in all four cells (search and ask, namespace and shared), entity 3/4 on ask and 4/4 on search, meaning_flip 0/4 (`evidence/loom-code-rerun/results.md`).

## Resources and load

Stack RSS at the end of the code re-run: 11563.8 MiB (llama-server 8799.5, ClickHouse 1335.5, python 1309.2) (`evidence/loom-code-rerun/ram_end.json`). Daily arm idle snapshot: 5796.6 MiB (`evidence/loom-daily/ram_idle.json`). Watchdog samples: highest 75% in the stale re-run, 79% in the code re-run, 87% in the daily arm (three daily samples at 86, 87, 86). Each arm's load.txt records 32% before start. No kill or cut line appears in the sample files. The daily arm's samples went above the 85% stop-adding line; no new arm starts after that point inside the chain except the remaining daily runs, so this is recorded as a disclosure, not hidden.

## Gaps and how each was addressed

- Embedder: Loom ran its bundled local bge-small (384 dims). The acceptance criterion asks for the series' shared real local embedder (Qwen3-Embedding-0.6B). Not met by this chain; disclosed here and in the draft. Changing it needs a new run, which is not started from this pull.
- First-pass stale results superseded, with reasons above.
- Three stale targets never linked; kept in the denominator.
- One code.ask cache hit (W07); latency reported with and without it.
- CPU-only 3B model, one host, synthetic daily fixtures, one corpus pin.
- Per-tag daily probe splits unavailable (empty CSV).
- Ask cache and wire sampling: recorded responses are qwen2.5:3b at temperature 0.0 with no seed.
