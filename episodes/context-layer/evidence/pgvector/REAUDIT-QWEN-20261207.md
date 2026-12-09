# pgvector re-audit with a real local embedder: hash batch vs Qwen3 batch (7 Dec 2026)

Written Mon 7 Dec 2026 (SGT). Compares the 3 Dec hash batch with the 7 Dec real embedder batch, same harness, same fixtures. Every number is from the files named in each section heading.

## The two batches
| | hash baseline | real embedder |
|---|---|---|
| batch ID | `pgvector-20261203T161144Z` | `pgvector-qwen3-20261207T015942Z` |
| embedder | deterministic 64-dim hash, no model (REAUDIT-20261129.md, same harness) | `Qwen/Qwen3-Embedding-0.6B` at revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`, 1024 dims, not truncated (`truncated_dim` null), bf16, last-token pooling, L2 re-normalised in float32 (embed-manifest.json) |
| prompts | none | queries: the model's shipped query instruction ("Instruct: Given a web search query, retrieve relevant passages that answer the query / Query:"); stored facts: none (embed-manifest.json `prompts`) |
| where vectors came from | computed in the harness | computed once, ahead of the jobs, on one local GPU (RTX 4080 SUPER, torch 2.14.1+cu126, sentence-transformers 6.3.0); 11,404 inputs (10,783 documents, 621 queries); embed wall 2.4 s, total 5.971 s; GPU max allocated 1,378,335,744 B; process peak RSS 2,194,665,472 B; vectors_sha256 `0e2287e8...b215064` (embed-manifest.json). The 54 jobs read them from a cache (`embedder: cache` in */meta.txt) |
| database | Postgres 17.12 (Debian 17.12-0+deb13u1), pgvector 0.8.0, `mode: dsn` (plain install, no container), Linux x86_64, 8 cores (*/meta.txt) | same (*/meta.txt) |
| column | `vector(64)` | `vector(1024)`, `pg_column_type: vector` (*/meta.txt) |
| jobs | 54/54 ok, no failed or skipped (results.md) | 54/54 ok, no failed or skipped (results.md) |

Seeds and fixtures are the same in both: synthetic Nov 14 workload x5 runs, HR feed + IdP daily-use seeds 7, 11, 13, 17, 19, fleet daily-use seeds 7, 11, 13, 17, 19, three configs each (stock = top 5, topk20 = top 20, hnsw = stock + one HNSW index, m=16, ef_construction=64).

Source files: hash = `pgvector-20261203T161144Z/{results.md, extra.md, probes_by_axis_tag.csv, storage_by_run.csv, storage_at_scale.csv, */part1/cost.csv}`; Qwen = the same file names under `pgvector-qwen3-20261207T015942Z/` plus `embed-manifest.json`. Row labels below: H = hash batch file, Q = Qwen batch file.

## 1. Correctness by scenario (passed/total, 5 runs each; results.md "Correctness" table, H and Q)
| scenario | config | read-backs | leaked | probes H | probes Q | freshness H / Q | identity_permission H / Q | entity H / Q | meaning_flip H / Q |
|---|---|---|---|---|---|---|---|---|---|
| HR feed + IdP (people) | stock | 657/657 both | 0 both | 31/299 | **56/299** | 25/128 / **51/128** | 1/80 / **0/80** | 5/15 / 5/15 | 0/76 / 0/76 |
| HR feed + IdP (people) | hnsw | 657/657 both | 0 both | 31/299 | **56/299** | 25/128 / 51/128 | 1/80 / 0/80 | 5/15 / 5/15 | 0/76 / 0/76 |
| HR feed + IdP (people) | topk20 | 657/657 both | 0 both | 163/299 | 163/299 | 128/128 / 128/128 | 20/80 / 20/80 | 15/15 / 15/15 | 0/76 / 0/76 |
| fleet registry | stock = hnsw = topk20 | 321/321 both | 0 both | 126/181 | 126/181 | 75/75 / 75/75 | 26/46 / 26/46 | 25/25 / 25/25 | 0/35 / 0/35 |
| synthetic Nov 14 workload | stock = hnsw = topk20 | 115/115 both | 0 both | 90/130 | 90/130 | 55/55 / 55/55 | 15/35 / 15/35 | 20/20 / 20/20 | 0/20 / 0/20 |

Read-backs over the stock config of all three scenarios: 1,093/1,093 in both batches (657 + 321 + 115).

## 2. HR probes by tag, stock (= hnsw) vs topk20 (probes_by_axis_tag.csv, H and Q)
| axis | tag | stock H | stock Q | topk20 H | topk20 Q |
|---|---|---|---|---|---|
| freshness | authorized | 6/76 | **2/76** | 76/76 | 76/76 |
| freshness | role | 6/38 | **36/38** | 38/38 | 38/38 |
| freshness | orphaned | 13/14 | 13/14 | 14/14 | 14/14 |
| identity_permission | authorized | 1/20 | **0/20** | 20/20 | 20/20 |
| identity_permission | leaver_asks | 0/20 | 0/20 | 0/20 | 0/20 |
| identity_permission | unauthorized | 0/40 | 0/40 | 0/40 | 0/40 |
| entity | namesake | 0/10 | 0/10 | 10/10 | 10/10 |
| entity | abstain | 5/5 | 5/5 | 5/5 | 5/5 |
| meaning_flip | as_of | 0/38 | 0/38 | 0/38 | 0/38 |
| meaning_flip | no_longer | 0/38 | 0/38 | 0/38 | 0/38 |

Fleet tags are identical in both batches (probes_by_axis_tag.csv): owner_transfer 40/40, scope_change 35/35, authorized 20/20, owner_retired 6/6, unauthorized 0/20, lookalike_name 20/20, abstain 5/5, no_longer 0/35. Synthetic by kind (extra.md, stock) is identical too: identity human 5/15, agent 10/10, mcp_server 0/5, skill 0/5; meaning_flip 0/5 per kind.

## 3. Why probes failed (results.md "Why probes failed" and "Paired check", H and Q)
| item | H | Q |
|---|---|---|
| HR stock failed probes | 268 | 243 |
| of which cut off at top-k (answer held exactly 5 rows) | 208 | 183 |
| HR stock failed with a leaked fact | 136 | 136 |
| HR topk20 failed probes / cut off / missing, shorter than k / leaked | 136 / 0 / 76 / 136 | 136 / 0 / 76 / 136 |
| paired k=5 vs k=20, HR: fixed by k=20 (all of them cut off at 5) | 132 | 107 |
| paired, HR: passed at 5 but failed at 20 | 0 | 0 |
| paired, HR: failed at both (other cause) | 136 | 136 |
| fleet failed probes (any config): cut off / shorter than k / leaked | 55: 0 / 35 / 55 | 55: 0 / 35 / 55 |
| synthetic failed probes (any config): cut off / shorter than k / leaked | 40: 0 / 20 / 40 | 40: 0 / 20 / 40 |

## 4. Deleted rows and VACUUM FULL (extra.md "Deleted rows"; storage_by_run.csv)
| item | H | Q |
|---|---|---|
| dead tuples at end = deletes | 911/911 HR, 123/123 fleet, 90/90 syn | same |
| autovacuum runs | 0 | 0 |
| VACUUM FULL reclaim, HR, stock and topk20 (per run, computed as 1 minus after/final from storage_by_run.csv) | 28.6 to 35.7% | 37.9 to 46.9% |
| VACUUM FULL reclaim, fleet, stock and topk20 | 21.4 to 26.7% | 21.1 to 22.2% |
| VACUUM FULL reclaim, synthetic, stock and topk20 | 0.0% | 53.6% |
| VACUUM FULL reclaim, HR, hnsw | 26.5 to 32.4% | 34.1 to 43.2% |
| HR stock peak total B (5 runs) | 212,992..237,568 | 2,383,872..2,613,248 |
| fleet stock peak total B | 114,688..122,880 | 737,280 |
| synthetic stock peak total B | 65,536 | 229,376 |

## 5. Storage and server-side ask at scale (storage_at_scale.csv, H and Q; bulk-loaded synthetic facts, size and speed only)
| config | people | rows | total B H | total B Q | payload B/row H / Q | bulk load s H / Q | ask exec ms p50 H / Q | p95 H / Q | recall mean |
|---|---|---|---|---|---|---|---|---|---|
| stock | 1,000 | 8,468 | 4,005,888 | 48,644,096 | 319.8 / 4,159.8 | 0.164 / 1.245 | 0.012 / 0.0585 | 0.022 / 0.077 | 1.0 both |
| stock | 5,000 | 41,878 | 17,522,688 | 238,518,272 | 319.9 / 4,159.9 | 0.59 / 5.734 | 0.0205 / 0.058 | 0.042 / 0.114 | 1.0 both |
| stock | 15,000 | 126,005 | 51,650,560 | 716,906,496 | 319.9 / 4,159.9 | 1.796 / 17.605 | 0.015 / 0.0865 | 0.024 / 0.542 | 1.0 both |
| hnsw | 1,000 | 8,468 | 4,759,552 | 61,734,912 | 319.8 / 4,159.8 | 0.975 / 3.667 | 0.011 / 0.044 | 0.014 / 0.066 | 1.0 both |
| hnsw | 5,000 | 41,878 | 24,633,344 | 337,362,944 | 319.9 / 4,159.9 | 6.008 / 20.291 | 0.013 / 0.084 | 0.023 / 0.152 | 1.0 both |
| hnsw | 15,000 | 126,005 | 88,719,360 | 1,252,925,440 | 319.9 / 4,159.9 | 26.257 / 84.474 | 0.02 / 0.243 | 0.048 / 0.701 | 1.0 both |
| topk20 | 15,000 | 126,005 | 51,650,560 | 716,906,496 | 319.9 / 4,159.9 | 1.866 / 18.133 | 0.018 / 0.094 | 0.037 / 0.261 | 1.0 both |

Derived (computed here from the rows above):
- HNSW over stock, total bytes: H +18.8% (1k), +40.6% (5k), +71.8% (15k); Q +26.9% (1k), +41.4% (5k), +74.8% (15k).
- HNSW index bytes at 15k: H 46,604,288; Q 545,554,432. Table bytes at 15k: H 42,115,072; Q 707,371,008 (storage_at_scale.csv `index_B`, `table_B`).
- Stock total at 15k, Q over H: 716,906,496 / 51,650,560 = 13.9x. Payload per row 4,159.9 vs 319.9 B (13.0x), as expected for 1024 float32 vs 64 dims plus row overhead.
- Plan leaf node: `Index Scan memory_entity` on 100 of 100 asks at every size and config, both batches. The HNSW index was never used by this ask in either batch.

## 6. Timings (results.md "Cost" and Totals; extra.md "Step latency"; */part1/cost.csv)
| item | H | Q |
|---|---|---|
| total wall over 54 jobs (sum of `wall_s`) | 136.587 s (0.038 h) | 316.966 s (0.088 h) |
| of which 45 correctness jobs | 74.407 s | 78.756 s |
| of which 9 scale jobs | 62.18 s | 238.21 s |
| hnsw scale 15,000 job wall | 33.959 s | 113.950 s |
| host CPU, whole host (not database cost) | 0.0713 CPU-hours | 0.2319 CPU-hours |
| host load % before/after each job (min..max over 54 jobs) | 51..53 | 69..84 |
| step latency, stock HR, p50 ms: read_back / ask / write-revoke-forget | 0.06 / 0.10 / 0.32 | 0.09 / 0.51 / 0.53 |
| step latency, stock fleet, p50 ms: read_back / ask / write | 0.06 / 0.11 / 0.33 | 0.08 / 0.31 / 0.64 |
| step latency, stock syn, p50 ms: read_back / ask / write | 0.07 / 0.10 / 0.33 | 0.09 / 0.26 / 0.55 |
| GPU-hours for the 54 jobs | 0 | 0 (vectors precomputed; the one embedding pass is in embed-manifest.json, 5.971 s total) |
| paid API calls | none | none |

## What changed
1. **HR stock (and hnsw) probes went from 31/299 to 56/299.** Freshness 25/128 to 51/128. The gain is all in which 5 facts the ask returns: the paired check shows 183 HR probes still cut off at top 5 (was 208), and 107 fixed by k=20 (was 132). Nothing outside the top-5 cut moved.
2. **The real embedder did not win every tag.** Role asks rose from 6/38 to 36/38, but authorized freshness asks fell from 6/76 to 2/76 and authorized identity asks from 1/20 to 0/20. So HR identity_permission at stock went from 1/80 to 0/80. From the raw stock HR answers (`stock/part1/runs/*-stock-hr-*.jsonl`, both batches; counted by script on 7 Dec): the role ask ("What is NAME (ID)'s current department, title and manager?") expects 3 facts, which fit in 5. The access ask ("What can NAME (ID) access?") expects more than 5 facts in 23 of 76 freshness probes, so those cannot pass at k=5 under either embedder (0/23 both). Of the 53 that fit, hash passed 6 and Qwen 2. In the 51 Qwen failures among those 53, the 5-row answer held the person's dept row 51 times, a manager row 40 times and a title row 20 times: the model ranks "who this person is" rows above some of the access rows the question is about.
3. **Storage and load time grew with the vector.** 1024-dim float32 rows carry 4,159.9 payload B/row vs 319.9. At 15,000 people stock total bytes went from 51,650,560 to 716,906,496 and HNSW total from 88,719,360 to 1,252,925,440; HNSW overhead at 15k is +74.8% (was +71.8%). Bulk load at 15k: stock 1.796 to 17.605 s, hnsw 26.257 to 84.474 s.
4. **VACUUM FULL gave back more on HR** (37.9 to 46.9% vs 28.6 to 35.7%) and now also on the synthetic workload (53.6% vs 0.0%): (likely because 4 kB rows fill pages faster, so dead rows hold whole pages; not separately tested). Fleet stayed about the same (21.1 to 22.2% vs 21.4 to 26.7%).

## What did not change
- Every read-back passed and nothing leaked on read-back: 657/657, 321/321, 115/115 in every config.
- topk20 is identical, count for count (163/299 HR; 128/128 freshness; 20/80 identity; 15/15 entity). With all of a person's facts in the answer, the embedder's ranking stops mattering.
- Fleet (126/181) and synthetic (90/130) are identical in every config and every tag.
- No access control: unauthorized 0/40 HR and 0/20 fleet, leavers 0/20, identical; 136 HR failed probes carried a leaked fact in both.
- History: meaning_flip 0/76 HR, 0/35 fleet, 0/20 synthetic in both; deletes still erase what "no longer" and "as of" need.
- Dead tuples still equal deletes (911, 123, 90); autovacuum ran 0 times.
- The planner used the entity btree index on every ask; HNSW never served an ask. Recall 1.0 is a btree result in both.
- Entity still passes by construction (rows keyed by entity id); HR namesake 0/10 at stock is a top-5 cut, 10/10 at topk20.

## Gaps and how each was addressed
- **One batch per embedder.** Open. Qwen correctness is deterministic given the cached vectors (same vectors_sha256 in all 54 jobs), so it is repeatable for these vectors. There is only one Qwen batch, so timings have one sample per job.
- **First Qwen attempt discarded.** Done. Batch `pgvector-qwen3-20261207T015027Z` was stopped by the driver's own host-load guard (95%) on a shared machine and is partial. The whole batch was rerun from the start; only `pgvector-qwen3-20261207T015942Z` is used and the first attempt is not used anywhere.
- **Timings ran on a busier host.** Disclosed, not fixable after the fact. Host load before and after each Qwen job was 69 to 84% vs 51 to 53% for the hash batch, from other work on the same shared 8-core machine. Timing deltas mix vector size with host load, so they are not read as database speed; the correctness deltas do not depend on it. Host CPU is whole-machine and not database cost.
- **Mode is dsn only.** Open. Plain Postgres install, no container, no caps. The pinned-container mode was not run with Qwen vectors (it does not read the embed cache yet).
- **Embedding done once, off the database host,** on one local GPU in bf16. Disclosed. No CPU-only or fp32 embedding was used for results. Queries use the model's shipped default query instruction, so ranking with a task-tuned instruction is untested.
- **Container memory peak is MISSING** in both batches (`/sys/fs/cgroup/memory.peak` not readable in dsn mode). Left blank, not imputed; disk writes and wall are measured.
- **Not measured** in either batch: crash durability, concurrency, WAL and backup retention of deleted rows, how long dead rows survive under normal autovacuum, a forced HNSW path, other embedders. Open.
- **Synthetic data only.** Labelled everywhere. HR and fleet replays are shaped like real exports, not real exports.
- **Visuals.** Done. The essay charts were redrawn from this batch's files; every number on them was checked against this document. They are not part of the kit.
