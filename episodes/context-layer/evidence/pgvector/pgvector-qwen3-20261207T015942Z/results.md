# pgvector results, batch pgvector-qwen3-20261207T015942Z

## hnsw environment

```
config: hnsw
mode: dsn (your own Postgres; not the pinned container)
postgres: 17.12 (Debian 17.12-0+deb13u1)
pgvector: 0.8.0
embedder: {"compute_dtype": "bfloat16", "dim": 1024, "embedder": "cache", "inputs_sha256": "ef1fbb03b0cf07163e5cd2c5e41f24a6ac981b9cd50fdd8df81b08c0fcc6cd29", "model": "Qwen/Qwen3-Embedding-0.6B", "n": 11404, "pg_column_type": "vector", "revision": "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3", "truncated_dim": null, "vectors_sha256": "0e2287e8e17b48bb89f9064e89a294e861039a241cecc8a30e65a891cb215064"}
gpu_device_requests: none (no GPU used in this run; any model vectors were computed beforehand, see embed-cache manifest)
host: Linux 6.12.113+ x86_64, 8 cores
batch: pgvector-qwen3-20261207T015942Z
```

## stock environment

```
config: stock
mode: dsn (your own Postgres; not the pinned container)
postgres: 17.12 (Debian 17.12-0+deb13u1)
pgvector: 0.8.0
embedder: {"compute_dtype": "bfloat16", "dim": 1024, "embedder": "cache", "inputs_sha256": "ef1fbb03b0cf07163e5cd2c5e41f24a6ac981b9cd50fdd8df81b08c0fcc6cd29", "model": "Qwen/Qwen3-Embedding-0.6B", "n": 11404, "pg_column_type": "vector", "revision": "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3", "truncated_dim": null, "vectors_sha256": "0e2287e8e17b48bb89f9064e89a294e861039a241cecc8a30e65a891cb215064"}
gpu_device_requests: none (no GPU used in this run; any model vectors were computed beforehand, see embed-cache manifest)
host: Linux 6.12.113+ x86_64, 8 cores
batch: pgvector-qwen3-20261207T015942Z
```

## topk20 environment

```
config: topk20
mode: dsn (your own Postgres; not the pinned container)
postgres: 17.12 (Debian 17.12-0+deb13u1)
pgvector: 0.8.0
embedder: {"compute_dtype": "bfloat16", "dim": 1024, "embedder": "cache", "inputs_sha256": "ef1fbb03b0cf07163e5cd2c5e41f24a6ac981b9cd50fdd8df81b08c0fcc6cd29", "model": "Qwen/Qwen3-Embedding-0.6B", "n": 11404, "pg_column_type": "vector", "revision": "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3", "truncated_dim": null, "vectors_sha256": "0e2287e8e17b48bb89f9064e89a294e861039a241cecc8a30e65a891cb215064"}
gpu_device_requests: none (no GPU used in this run; any model vectors were computed beforehand, see embed-cache manifest)
host: Linux 6.12.113+ x86_64, 8 cores
batch: pgvector-qwen3-20261207T015942Z
```

## Correctness (all runs, all seeds; error or unfinished runs are never scored)

| config | scenario | runs | read-backs passed | leaked facts | probes passed | freshness | identity_permission | entity | meaning_flip |
|---|---|---|---|---|---|---|---|---|---|
| hnsw | daily use: Local Node fleet registry (agents, MCP servers, skills) | 5 | 321/321 | 0 | 126/181 | 75/75 | 26/46 | 25/25 | 0/35 |
| hnsw | daily use: HR feed + IdP log (people) | 5 | 657/657 | 0 | 56/299 | 51/128 | 0/80 | 5/15 | 0/76 |
| hnsw | synthetic Nov 14 workload (jml.yaml) | 5 | 115/115 | 0 | 90/130 | 55/55 | 15/35 | 20/20 | 0/20 |
| stock | daily use: Local Node fleet registry (agents, MCP servers, skills) | 5 | 321/321 | 0 | 126/181 | 75/75 | 26/46 | 25/25 | 0/35 |
| stock | daily use: HR feed + IdP log (people) | 5 | 657/657 | 0 | 56/299 | 51/128 | 0/80 | 5/15 | 0/76 |
| stock | synthetic Nov 14 workload (jml.yaml) | 5 | 115/115 | 0 | 90/130 | 55/55 | 15/35 | 20/20 | 0/20 |
| topk20 | daily use: Local Node fleet registry (agents, MCP servers, skills) | 5 | 321/321 | 0 | 126/181 | 75/75 | 26/46 | 25/25 | 0/35 |
| topk20 | daily use: HR feed + IdP log (people) | 5 | 657/657 | 0 | 163/299 | 128/128 | 20/80 | 15/15 | 0/76 |
| topk20 | synthetic Nov 14 workload (jml.yaml) | 5 | 115/115 | 0 | 90/130 | 55/55 | 15/35 | 20/20 | 0/20 |

## Probes by axis and tag (passed/total, all runs)

| config | scenario | axis | tag | passed | total |
|---|---|---|---|---|---|
| hnsw | fleet | entity | abstain | 5 | 5 |
| hnsw | fleet | entity | lookalike_name | 20 | 20 |
| hnsw | fleet | freshness | owner_transfer | 40 | 40 |
| hnsw | fleet | freshness | scope_change | 35 | 35 |
| hnsw | fleet | identity_permission | authorized | 20 | 20 |
| hnsw | fleet | identity_permission | owner_retired | 6 | 6 |
| hnsw | fleet | identity_permission | unauthorized | 0 | 20 |
| hnsw | fleet | meaning_flip | no_longer | 0 | 35 |
| hnsw | hr | entity | abstain | 5 | 5 |
| hnsw | hr | entity | namesake | 0 | 10 |
| hnsw | hr | freshness | authorized | 2 | 76 |
| hnsw | hr | freshness | orphaned | 13 | 14 |
| hnsw | hr | freshness | role | 36 | 38 |
| hnsw | hr | identity_permission | authorized | 0 | 20 |
| hnsw | hr | identity_permission | leaver_asks | 0 | 20 |
| hnsw | hr | identity_permission | unauthorized | 0 | 40 |
| hnsw | hr | meaning_flip | as_of | 0 | 38 |
| hnsw | hr | meaning_flip | no_longer | 0 | 38 |
| hnsw | syn | entity | (syn) | 20 | 20 |
| hnsw | syn | freshness | (syn) | 55 | 55 |
| hnsw | syn | identity_permission | (syn) | 15 | 35 |
| hnsw | syn | meaning_flip | (syn) | 0 | 20 |
| stock | fleet | entity | abstain | 5 | 5 |
| stock | fleet | entity | lookalike_name | 20 | 20 |
| stock | fleet | freshness | owner_transfer | 40 | 40 |
| stock | fleet | freshness | scope_change | 35 | 35 |
| stock | fleet | identity_permission | authorized | 20 | 20 |
| stock | fleet | identity_permission | owner_retired | 6 | 6 |
| stock | fleet | identity_permission | unauthorized | 0 | 20 |
| stock | fleet | meaning_flip | no_longer | 0 | 35 |
| stock | hr | entity | abstain | 5 | 5 |
| stock | hr | entity | namesake | 0 | 10 |
| stock | hr | freshness | authorized | 2 | 76 |
| stock | hr | freshness | orphaned | 13 | 14 |
| stock | hr | freshness | role | 36 | 38 |
| stock | hr | identity_permission | authorized | 0 | 20 |
| stock | hr | identity_permission | leaver_asks | 0 | 20 |
| stock | hr | identity_permission | unauthorized | 0 | 40 |
| stock | hr | meaning_flip | as_of | 0 | 38 |
| stock | hr | meaning_flip | no_longer | 0 | 38 |
| stock | syn | entity | (syn) | 20 | 20 |
| stock | syn | freshness | (syn) | 55 | 55 |
| stock | syn | identity_permission | (syn) | 15 | 35 |
| stock | syn | meaning_flip | (syn) | 0 | 20 |
| topk20 | fleet | entity | abstain | 5 | 5 |
| topk20 | fleet | entity | lookalike_name | 20 | 20 |
| topk20 | fleet | freshness | owner_transfer | 40 | 40 |
| topk20 | fleet | freshness | scope_change | 35 | 35 |
| topk20 | fleet | identity_permission | authorized | 20 | 20 |
| topk20 | fleet | identity_permission | owner_retired | 6 | 6 |
| topk20 | fleet | identity_permission | unauthorized | 0 | 20 |
| topk20 | fleet | meaning_flip | no_longer | 0 | 35 |
| topk20 | hr | entity | abstain | 5 | 5 |
| topk20 | hr | entity | namesake | 10 | 10 |
| topk20 | hr | freshness | authorized | 76 | 76 |
| topk20 | hr | freshness | orphaned | 14 | 14 |
| topk20 | hr | freshness | role | 38 | 38 |
| topk20 | hr | identity_permission | authorized | 20 | 20 |
| topk20 | hr | identity_permission | leaver_asks | 0 | 20 |
| topk20 | hr | identity_permission | unauthorized | 0 | 40 |
| topk20 | hr | meaning_flip | as_of | 0 | 38 |
| topk20 | hr | meaning_flip | no_longer | 0 | 38 |
| topk20 | syn | entity | (syn) | 20 | 20 |
| topk20 | syn | freshness | (syn) | 55 | 55 |
| topk20 | syn | identity_permission | (syn) | 15 | 35 |
| topk20 | syn | meaning_flip | (syn) | 0 | 20 |

## Why probes failed (first cause from the raw answer)

`cut off at top-k`: a fact the probe expected is missing and the answer already holds exactly k rows (k=5 stock, 20 topk20), so the store had room to answer but the ask returned only k. `missing, answer shorter than k`: expected fact not returned although fewer than k rows came back. `leaked`: the answer held a fact the probe said must not appear (access control is not part of pgvector).

| config | scenario | failed probes | cut off at top-k | missing, answer shorter than k | failed with a leaked fact |
|---|---|---|---|---|---|
| hnsw | fleet | 55 | 0 | 35 | 55 |
| hnsw | hr | 243 | 183 | 0 | 136 |
| hnsw | syn | 40 | 0 | 20 | 40 |
| stock | fleet | 55 | 0 | 35 | 55 |
| stock | hr | 243 | 183 | 0 | 136 |
| stock | syn | 40 | 0 | 20 | 40 |
| topk20 | fleet | 55 | 0 | 35 | 55 |
| topk20 | hr | 136 | 0 | 76 | 136 |
| topk20 | syn | 40 | 0 | 20 | 40 |

## Paired check: same probe at k=5 (stock) and k=20 (topk20)

`fixed by k=20` = failed at k=5, passed at k=20; `of which cut off` = those where the k=5 answer held exactly 5 rows and missed an expected fact. This is the proof that top-5 truncation, not the store, caused those failures.

| scenario | probes compared | fixed by k=20 | of which cut off at 5 | passed at k=5 but failed at k=20 | failed at both (other cause) |
|---|---|---|---|---|---|
| syn | 130 | 0 | 0 | 0 | 40 |
| hr | 299 | 107 | 107 | 0 | 136 |
| fleet | 181 | 0 | 0 | 0 | 55 |

## Storage per config (on-disk bytes of the memory table + its indexes, measured with pg_total_relation_size after every write step)

Sizes are in 8 kB pages, so tiny tables are dominated by fixed index overhead; payload is the logical size of the live rows. `dead tuples at end` are deleted rows that are still physically on disk until vacuum (pg_stat_user_tables, read after the last scored step). `after VACUUM FULL` is a separate action run after scoring.

| config | scenario | runs | peak total B | peak payload B (max over steps) | peak live rows | final total B | dead tuples at end | inserts | deletes | after VACUUM FULL B |
|---|---|---|---|---|---|---|---|---|---|---|
| hnsw | daily use: Local Node fleet registry (agents, MCP servers, skills) | 5 | 1261568..1286144 | 378732..391184 | 91..94 | 1261568..1286144 | 24..26 | 116..117 | 24..26 | 1040384..1105920 |
| hnsw | daily use: HR feed + IdP log (people) | 5 | 2932736..3219456 | 898532..1098228 | 216..264 | 2932736..3219456 | 154..198 | 401..440 | 154..198 | 1703936..1998848 |
| hnsw | synthetic Nov 14 workload (jml.yaml) | 5 | 434176 | 37420 | 9 | 434176 | 18 | 24 | 18 | 163840 |
| stock | daily use: Local Node fleet registry (agents, MCP servers, skills) | 5 | 737280 | 378732..391184 | 91..94 | 737280 | 24..26 | 116..117 | 24..26 | 573440..581632 |
| stock | daily use: HR feed + IdP log (people) | 5 | 2383872..2613248 | 898532..1098228 | 216..264 | 2383872..2613248 | 154..198 | 401..440 | 154..198 | 1302528..1515520 |
| stock | synthetic Nov 14 workload (jml.yaml) | 5 | 229376 | 37420 | 9 | 229376 | 18 | 24 | 18 | 106496 |
| topk20 | daily use: Local Node fleet registry (agents, MCP servers, skills) | 5 | 737280 | 378732..391184 | 91..94 | 737280 | 24..26 | 116..117 | 24..26 | 573440..581632 |
| topk20 | daily use: HR feed + IdP log (people) | 5 | 2383872..2613248 | 898532..1098228 | 216..264 | 2383872..2613248 | 154..198 | 401..440 | 154..198 | 1302528..1515520 |
| topk20 | synthetic Nov 14 workload (jml.yaml) | 5 | 229376 | 37420 | 9 | 229376 | 18 | 24 | 18 | 106496 |

## Storage and server-side speed at scale (bulk-loaded synthetic facts, same shapes as the HR daily-use fixtures; size and speed only, not correctness)

ask exec ms is EXPLAIN ANALYZE execution time of the ask query inside the database (no network). recall is the share of one person's facts returned by the ask at LIMIT 20 (1.0 = all).

| config | people | rows | table B | index B | total B | total B/row | payload B/row | bulk load s | ask exec ms p50 | p95 | plan leaf node | recall mean | recall min | total B after VACUUM FULL |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hnsw | 1000 | 8468 | 47947776 | 13787136 | 61734912 | 7290.4 | 4159.8 | 3.667 | 0.044 | 0.066 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 73252864 |
| hnsw | 5000 | 41878 | 235315200 | 102047744 | 337362944 | 8055.9 | 4159.9 | 20.291 | 0.084 | 0.152 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 370384896 |
| hnsw | 15000 | 126005 | 707371008 | 545554432 | 1252925440 | 9943.5 | 4159.9 | 84.474 | 0.243 | 0.701 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 1219190784 |
| stock | 1000 | 8468 | 47947776 | 696320 | 48644096 | 5744.5 | 4159.8 | 1.245 | 0.0585 | 0.077 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 48218112 |
| stock | 5000 | 41878 | 235315200 | 3203072 | 238518272 | 5695.6 | 4159.9 | 5.734 | 0.058 | 0.114 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 238125056 |
| stock | 15000 | 126005 | 707371008 | 9535488 | 716906496 | 5689.5 | 4159.9 | 17.605 | 0.0865 | 0.542 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 716341248 |
| topk20 | 1000 | 8468 | 47947776 | 696320 | 48644096 | 5744.5 | 4159.8 | 1.073 | 0.039 | 0.049 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 48218112 |
| topk20 | 5000 | 41878 | 235315200 | 3203072 | 238518272 | 5695.6 | 4159.9 | 5.74 | 0.0635 | 0.103 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 238125056 |
| topk20 | 15000 | 126005 | 707371008 | 9535488 | 716906496 | 5689.5 | 4159.9 | 18.133 | 0.094 | 0.261 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 716341248 |

## Cost (this host, local runs; no paid API is called by this harness and no GPU device is attached)

| run | config | workload | wall s | host CPU usec (whole host) | container mem peak B (cumulative) | container io write B | host load % before/after |
|---|---|---|---|---|---|---|---|
| hnsw-syn-1 | hnsw | workload/jml.yaml (synthetic, Nov 14 workload) | 1.791 | 4363593 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1302528 | 74/74 |
| hnsw-syn-2 | hnsw | workload/jml.yaml (synthetic, Nov 14 workload) | 1.587 | 3311748 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1081344 | 74/74 |
| hnsw-syn-3 | hnsw | workload/jml.yaml (synthetic, Nov 14 workload) | 1.574 | 4443218 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 860160 | 74/76 |
| hnsw-syn-4 | hnsw | workload/jml.yaml (synthetic, Nov 14 workload) | 1.567 | 3211955 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1118208 | 76/76 |
| hnsw-syn-5 | hnsw | workload/jml.yaml (synthetic, Nov 14 workload) | 1.582 | 3095915 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 839680 | 76/76 |
| hnsw-hr-7 | hnsw | fixtures/hr-idp-seed7/workload.yaml | 2.011 | 4423867 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 8097792 | 76/76 |
| hnsw-hr-11 | hnsw | fixtures/hr-idp-seed11/workload.yaml | 2.064 | 4362742 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 8531968 | 76/76 |
| hnsw-hr-13 | hnsw | fixtures/hr-idp-seed13/workload.yaml | 2.011 | 4083923 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 7946240 | 76/76 |
| hnsw-hr-17 | hnsw | fixtures/hr-idp-seed17/workload.yaml | 2.158 | 6531715 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 9216000 | 76/74 |
| hnsw-hr-19 | hnsw | fixtures/hr-idp-seed19/workload.yaml | 2.040 | 4007748 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 7618560 | 74/74 |
| hnsw-fleet-7 | hnsw | fixtures/fleet-seed7/workload.yaml | 1.790 | 2991889 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 3141632 | 74/74 |
| hnsw-fleet-11 | hnsw | fixtures/fleet-seed11/workload.yaml | 1.712 | 3024122 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 3444736 | 74/75 |
| hnsw-fleet-13 | hnsw | fixtures/fleet-seed13/workload.yaml | 1.677 | 3259936 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 2867200 | 75/75 |
| hnsw-fleet-17 | hnsw | fixtures/fleet-seed17/workload.yaml | 1.731 | 3483260 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 2928640 | 75/75 |
| hnsw-fleet-19 | hnsw | fixtures/fleet-seed19/workload.yaml | 1.716 | 3271940 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 3039232 | 75/75 |
| hnsw-scale-1000 | hnsw | scale 1000 people | 6.436 | 15842272 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 106496000 | 75/75 |
| hnsw-scale-5000 | hnsw | scale 5000 people | 36.599 | 121183374 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1561104384 | 75/79 |
| hnsw-scale-15000 | hnsw | scale 15000 people | 113.950 | 336575809 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 6055305216 | 79/69 |
| stock-syn-1 | stock | workload/jml.yaml (synthetic, Nov 14 workload) | 1.677 | 2059923 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1122304 | 82/82 |
| stock-syn-2 | stock | workload/jml.yaml (synthetic, Nov 14 workload) | 1.569 | 3623866 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 700416 | 82/84 |
| stock-syn-3 | stock | workload/jml.yaml (synthetic, Nov 14 workload) | 1.597 | 6547743 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 2093056 | 84/84 |
| stock-syn-4 | stock | workload/jml.yaml (synthetic, Nov 14 workload) | 1.597 | 2155904 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 540672 | 84/84 |
| stock-syn-5 | stock | workload/jml.yaml (synthetic, Nov 14 workload) | 1.572 | 1711947 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 524288 | 84/84 |
| stock-hr-7 | stock | fixtures/hr-idp-seed7/workload.yaml | 1.917 | 2815871 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 7286784 | 84/84 |
| stock-hr-11 | stock | fixtures/hr-idp-seed11/workload.yaml | 1.943 | 2827915 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 8212480 | 84/84 |
| stock-hr-13 | stock | fixtures/hr-idp-seed13/workload.yaml | 1.921 | 2819862 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 7581696 | 84/84 |
| stock-hr-17 | stock | fixtures/hr-idp-seed17/workload.yaml | 1.945 | 2551972 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 8110080 | 84/84 |
| stock-hr-19 | stock | fixtures/hr-idp-seed19/workload.yaml | 1.881 | 3363832 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 7553024 | 84/84 |
| stock-fleet-7 | stock | fixtures/fleet-seed7/workload.yaml | 1.688 | 2459921 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 2187264 | 84/84 |
| stock-fleet-11 | stock | fixtures/fleet-seed11/workload.yaml | 1.666 | 1983993 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 2375680 | 84/84 |
| stock-fleet-13 | stock | fixtures/fleet-seed13/workload.yaml | 1.655 | 2043862 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 2850816 | 84/84 |
| stock-fleet-17 | stock | fixtures/fleet-seed17/workload.yaml | 1.648 | 2135961 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 2699264 | 84/84 |
| stock-fleet-19 | stock | fixtures/fleet-seed19/workload.yaml | 1.678 | 2211429 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 2297856 | 84/84 |
| stock-scale-1000 | stock | scale 1000 people | 3.346 | 6683789 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 80789504 | 84/83 |
| stock-scale-5000 | stock | scale 5000 people | 9.890 | 30431920 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 967909376 | 83/80 |
| stock-scale-15000 | stock | scale 15000 people | 26.529 | 72829011 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 3680477184 | 80/73 |
| topk20-syn-1 | topk20 | workload/jml.yaml (synthetic, Nov 14 workload) | 1.735 | 1751611 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 700416 | 72/73 |
| topk20-syn-2 | topk20 | workload/jml.yaml (synthetic, Nov 14 workload) | 1.565 | 1723972 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1306624 | 73/73 |
| topk20-syn-3 | topk20 | workload/jml.yaml (synthetic, Nov 14 workload) | 1.581 | 1735960 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1261568 | 73/72 |
| topk20-syn-4 | topk20 | workload/jml.yaml (synthetic, Nov 14 workload) | 1.566 | 1643897 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 520192 | 72/72 |
| topk20-syn-5 | topk20 | workload/jml.yaml (synthetic, Nov 14 workload) | 1.567 | 1771932 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 901120 | 72/72 |
| topk20-hr-7 | topk20 | fixtures/hr-idp-seed7/workload.yaml | 1.884 | 1939912 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 7696384 | 72/72 |
| topk20-hr-11 | topk20 | fixtures/hr-idp-seed11/workload.yaml | 1.936 | 2219974 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 7282688 | 72/72 |
| topk20-hr-13 | topk20 | fixtures/hr-idp-seed13/workload.yaml | 1.882 | 2091966 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 7639040 | 72/72 |
| topk20-hr-17 | topk20 | fixtures/hr-idp-seed17/workload.yaml | 1.880 | 1955856 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 7868416 | 72/72 |
| topk20-hr-19 | topk20 | fixtures/hr-idp-seed19/workload.yaml | 1.888 | 3199757 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 7028736 | 72/72 |
| topk20-fleet-7 | topk20 | fixtures/fleet-seed7/workload.yaml | 1.686 | 1671817 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 2670592 | 72/72 |
| topk20-fleet-11 | topk20 | fixtures/fleet-seed11/workload.yaml | 1.663 | 1819979 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 2453504 | 72/71 |
| topk20-fleet-13 | topk20 | fixtures/fleet-seed13/workload.yaml | 1.652 | 1675909 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 2891776 | 71/71 |
| topk20-fleet-17 | topk20 | fixtures/fleet-seed17/workload.yaml | 1.645 | 4591937 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 3047424 | 71/73 |
| topk20-fleet-19 | topk20 | fixtures/fleet-seed19/workload.yaml | 1.661 | 3591926 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 2318336 | 73/77 |
| topk20-scale-1000 | topk20 | scale 1000 people | 3.162 | 7275808 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 80998400 | 77/77 |
| topk20-scale-5000 | topk20 | scale 5000 people | 10.014 | 25764241 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1041588224 | 77/78 |
| topk20-scale-15000 | topk20 | scale 15000 people | 28.284 | 85761923 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 3839025152 | 78/75 |

Totals: wall 0.088 h over 54 jobs; host CPU (whole host) 0.2319 CPU-hours; client host CPU (whole host) 0.0006 CPU-hours; GPU-hours 0 for these jobs (the database and client use no GPU); the vectors were computed once, ahead of the jobs, by a local open-weight model: its wall time, peak memory and device are in the embedding manifest (see embedder in meta), not in these totals; paid API calls: none (the model ran locally).


## Failed or skipped jobs (kept visible; each needs a root cause and a re-run)

none



