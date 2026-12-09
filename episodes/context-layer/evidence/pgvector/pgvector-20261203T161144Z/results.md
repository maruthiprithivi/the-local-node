# pgvector results, batch pgvector-20261203T161144Z

## hnsw environment

```
config: hnsw
mode: dsn (your own Postgres; not the pinned container)
postgres: 17.12 (Debian 17.12-0+deb13u1)
pgvector: 0.8.0
gpu_device_requests: none (no GPU used)
host: Linux 6.12.113+ x86_64, 8 cores
batch: pgvector-20261203T161144Z
```

## stock environment

```
config: stock
mode: dsn (your own Postgres; not the pinned container)
postgres: 17.12 (Debian 17.12-0+deb13u1)
pgvector: 0.8.0
gpu_device_requests: none (no GPU used)
host: Linux 6.12.113+ x86_64, 8 cores
batch: pgvector-20261203T161144Z
```

## topk20 environment

```
config: topk20
mode: dsn (your own Postgres; not the pinned container)
postgres: 17.12 (Debian 17.12-0+deb13u1)
pgvector: 0.8.0
gpu_device_requests: none (no GPU used)
host: Linux 6.12.113+ x86_64, 8 cores
batch: pgvector-20261203T161144Z
```

## Correctness (all runs, all seeds; error or unfinished runs are never scored)

| config | scenario | runs | read-backs passed | leaked facts | probes passed | freshness | identity_permission | entity | meaning_flip |
|---|---|---|---|---|---|---|---|---|---|
| hnsw | daily use: Local Node fleet registry (agents, MCP servers, skills) | 5 | 321/321 | 0 | 126/181 | 75/75 | 26/46 | 25/25 | 0/35 |
| hnsw | daily use: HR feed + IdP log (people) | 5 | 657/657 | 0 | 31/299 | 25/128 | 1/80 | 5/15 | 0/76 |
| hnsw | synthetic Nov 14 workload (jml.yaml) | 5 | 115/115 | 0 | 90/130 | 55/55 | 15/35 | 20/20 | 0/20 |
| stock | daily use: Local Node fleet registry (agents, MCP servers, skills) | 5 | 321/321 | 0 | 126/181 | 75/75 | 26/46 | 25/25 | 0/35 |
| stock | daily use: HR feed + IdP log (people) | 5 | 657/657 | 0 | 31/299 | 25/128 | 1/80 | 5/15 | 0/76 |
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
| hnsw | hr | freshness | authorized | 6 | 76 |
| hnsw | hr | freshness | orphaned | 13 | 14 |
| hnsw | hr | freshness | role | 6 | 38 |
| hnsw | hr | identity_permission | authorized | 1 | 20 |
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
| stock | hr | freshness | authorized | 6 | 76 |
| stock | hr | freshness | orphaned | 13 | 14 |
| stock | hr | freshness | role | 6 | 38 |
| stock | hr | identity_permission | authorized | 1 | 20 |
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
| hnsw | hr | 268 | 208 | 0 | 136 |
| hnsw | syn | 40 | 0 | 20 | 40 |
| stock | fleet | 55 | 0 | 35 | 55 |
| stock | hr | 268 | 208 | 0 | 136 |
| stock | syn | 40 | 0 | 20 | 40 |
| topk20 | fleet | 55 | 0 | 35 | 55 |
| topk20 | hr | 136 | 0 | 76 | 136 |
| topk20 | syn | 40 | 0 | 20 | 40 |

## Paired check: same probe at k=5 (stock) and k=20 (topk20)

`fixed by k=20` = failed at k=5, passed at k=20; `of which cut off` = those where the k=5 answer held exactly 5 rows and missed an expected fact. This is the proof that top-5 truncation, not the store, caused those failures.

| scenario | probes compared | fixed by k=20 | of which cut off at 5 | passed at k=5 but failed at k=20 | failed at both (other cause) |
|---|---|---|---|---|---|
| syn | 130 | 0 | 0 | 0 | 40 |
| hr | 299 | 132 | 132 | 0 | 136 |
| fleet | 181 | 0 | 0 | 0 | 55 |

## Storage per config (on-disk bytes of the memory table + its indexes, measured with pg_total_relation_size after every write step)

Sizes are in 8 kB pages, so tiny tables are dominated by fixed index overhead; payload is the logical size of the live rows. `dead tuples at end` are deleted rows that are still physically on disk until vacuum (pg_stat_user_tables, read after the last scored step). `after VACUUM FULL` is a separate action run after scoring.

| config | scenario | runs | peak total B | peak payload B (max over steps) | peak live rows | final total B | dead tuples at end | inserts | deletes | after VACUUM FULL B |
|---|---|---|---|---|---|---|---|---|---|---|
| hnsw | daily use: Local Node fleet registry (agents, MCP servers, skills) | 5 | 163840..172032 | 29292..30224 | 91..94 | 163840..172032 | 24..26 | 116..117 | 24..26 | 131072..139264 |
| hnsw | daily use: HR feed + IdP log (people) | 5 | 262144..286720 | 69092..84468 | 216..264 | 262144..286720 | 154..198 | 401..440 | 154..198 | 188416..204800 |
| hnsw | synthetic Nov 14 workload (jml.yaml) | 5 | 90112 | 2860 | 9 | 90112 | 18 | 24 | 18 | 81920 |
| stock | daily use: Local Node fleet registry (agents, MCP servers, skills) | 5 | 114688..122880 | 29292..30224 | 91..94 | 114688..122880 | 24..26 | 116..117 | 24..26 | 90112 |
| stock | daily use: HR feed + IdP log (people) | 5 | 212992..237568 | 69092..84468 | 216..264 | 212992..237568 | 154..198 | 401..440 | 154..198 | 147456..163840 |
| stock | synthetic Nov 14 workload (jml.yaml) | 5 | 65536 | 2860 | 9 | 65536 | 18 | 24 | 18 | 65536 |
| topk20 | daily use: Local Node fleet registry (agents, MCP servers, skills) | 5 | 114688..122880 | 29292..30224 | 91..94 | 114688..122880 | 24..26 | 116..117 | 24..26 | 90112 |
| topk20 | daily use: HR feed + IdP log (people) | 5 | 212992..237568 | 69092..84468 | 216..264 | 212992..237568 | 154..198 | 401..440 | 154..198 | 147456..163840 |
| topk20 | synthetic Nov 14 workload (jml.yaml) | 5 | 65536 | 2860 | 9 | 65536 | 18 | 24 | 18 | 65536 |

## Storage and server-side speed at scale (bulk-loaded synthetic facts, same shapes as the HR daily-use fixtures; size and speed only, not correctness)

ask exec ms is EXPLAIN ANALYZE execution time of the ask query inside the database (no network). recall is the share of one person's facts returned by the ask at LIMIT 20 (1.0 = all).

| config | people | rows | table B | index B | total B | total B/row | payload B/row | bulk load s | ask exec ms p50 | p95 | plan leaf node | recall mean | recall min | total B after VACUUM FULL |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hnsw | 1000 | 8468 | 3309568 | 1449984 | 4759552 | 562.1 | 319.8 | 0.975 | 0.011 | 0.014 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 5144576 |
| hnsw | 5000 | 41878 | 14319616 | 10313728 | 24633344 | 588.2 | 319.9 | 6.008 | 0.013 | 0.023 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 34283520 |
| hnsw | 15000 | 126005 | 42115072 | 46604288 | 88719360 | 704.1 | 319.9 | 26.257 | 0.02 | 0.048 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 91373568 |
| stock | 1000 | 8468 | 3309568 | 696320 | 4005888 | 473.1 | 319.8 | 0.164 | 0.012 | 0.022 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 3506176 |
| stock | 5000 | 41878 | 14319616 | 3203072 | 17522688 | 418.4 | 319.9 | 0.59 | 0.0205 | 0.042 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 17063936 |
| stock | 15000 | 126005 | 42115072 | 9535488 | 51650560 | 409.9 | 319.9 | 1.796 | 0.015 | 0.024 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 51191808 |
| topk20 | 1000 | 8468 | 3309568 | 696320 | 4005888 | 473.1 | 319.8 | 0.157 | 0.012 | 0.015 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 3506176 |
| topk20 | 5000 | 41878 | 14319616 | 3203072 | 17522688 | 418.4 | 319.9 | 0.609 | 0.017 | 0.03 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 17063936 |
| topk20 | 15000 | 126005 | 42115072 | 9535488 | 51650560 | 409.9 | 319.9 | 1.866 | 0.018 | 0.037 | {"Index Scan memory_entity": 100} | 1.0 | 1.0 | 51191808 |

## Cost (this host, local runs; no paid API is called by this harness and no GPU device is attached)

| run | config | workload | wall s | host CPU usec (whole host) | container mem peak B (cumulative) | container io write B | host load % before/after |
|---|---|---|---|---|---|---|---|
| hnsw-syn-1 | hnsw | workload/jml.yaml (synthetic, Nov 14 workload) | 1.571 | 2107825 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 630784 | 52/52 |
| hnsw-syn-2 | hnsw | workload/jml.yaml (synthetic, Nov 14 workload) | 1.564 | 1935824 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 643072 | 52/52 |
| hnsw-syn-3 | hnsw | workload/jml.yaml (synthetic, Nov 14 workload) | 1.585 | 2644821 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 933888 | 52/52 |
| hnsw-syn-4 | hnsw | workload/jml.yaml (synthetic, Nov 14 workload) | 1.566 | 2227690 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 696320 | 52/52 |
| hnsw-syn-5 | hnsw | workload/jml.yaml (synthetic, Nov 14 workload) | 1.570 | 2179767 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 573440 | 52/52 |
| hnsw-hr-7 | hnsw | fixtures/hr-idp-seed7/workload.yaml | 1.793 | 2291569 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 4567040 | 52/52 |
| hnsw-hr-11 | hnsw | fixtures/hr-idp-seed11/workload.yaml | 1.779 | 2225580 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 5038080 | 52/52 |
| hnsw-hr-13 | hnsw | fixtures/hr-idp-seed13/workload.yaml | 1.906 | 3039974 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 4878336 | 52/52 |
| hnsw-hr-17 | hnsw | fixtures/hr-idp-seed17/workload.yaml | 1.818 | 2715919 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 4960256 | 52/52 |
| hnsw-hr-19 | hnsw | fixtures/hr-idp-seed19/workload.yaml | 1.814 | 2631863 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 5455872 | 52/52 |
| hnsw-fleet-7 | hnsw | fixtures/fleet-seed7/workload.yaml | 1.630 | 2467743 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1798144 | 52/52 |
| hnsw-fleet-11 | hnsw | fixtures/fleet-seed11/workload.yaml | 1.669 | 2679921 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1560576 | 52/52 |
| hnsw-fleet-13 | hnsw | fixtures/fleet-seed13/workload.yaml | 1.653 | 1191965 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1454080 | 52/52 |
| hnsw-fleet-17 | hnsw | fixtures/fleet-seed17/workload.yaml | 1.647 | 1975969 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 2363392 | 52/52 |
| hnsw-fleet-19 | hnsw | fixtures/fleet-seed19/workload.yaml | 1.641 | 2251879 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1757184 | 52/52 |
| hnsw-scale-1000 | hnsw | scale 1000 people | 2.928 | 5355773 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 30195712 | 52/52 |
| hnsw-scale-5000 | hnsw | scale 5000 people | 8.887 | 21710677 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 161169408 | 52/52 |
| hnsw-scale-15000 | hnsw | scale 15000 people | 33.959 | 92193868 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 519712768 | 52/53 |
| stock-syn-1 | stock | workload/jml.yaml (synthetic, Nov 14 workload) | 1.563 | 2523864 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 995328 | 51/52 |
| stock-syn-2 | stock | workload/jml.yaml (synthetic, Nov 14 workload) | 1.571 | 1167943 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 397312 | 52/51 |
| stock-syn-3 | stock | workload/jml.yaml (synthetic, Nov 14 workload) | 1.555 | 3977249 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 2990080 | 51/52 |
| stock-syn-4 | stock | workload/jml.yaml (synthetic, Nov 14 workload) | 1.572 | 3667593 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1519616 | 52/52 |
| stock-syn-5 | stock | workload/jml.yaml (synthetic, Nov 14 workload) | 1.568 | 2143962 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 552960 | 52/52 |
| stock-hr-7 | stock | fixtures/hr-idp-seed7/workload.yaml | 1.747 | 2403936 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 4206592 | 52/52 |
| stock-hr-11 | stock | fixtures/hr-idp-seed11/workload.yaml | 1.734 | 2303921 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 8171520 | 52/51 |
| stock-hr-13 | stock | fixtures/hr-idp-seed13/workload.yaml | 1.745 | 2523936 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 4497408 | 51/51 |
| stock-hr-17 | stock | fixtures/hr-idp-seed17/workload.yaml | 1.746 | 2283937 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 4841472 | 51/51 |
| stock-hr-19 | stock | fixtures/hr-idp-seed19/workload.yaml | 1.715 | 1815981 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 10260480 | 51/52 |
| stock-fleet-7 | stock | fixtures/fleet-seed7/workload.yaml | 1.611 | 2195868 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1507328 | 52/52 |
| stock-fleet-11 | stock | fixtures/fleet-seed11/workload.yaml | 1.614 | 2339910 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1585152 | 52/51 |
| stock-fleet-13 | stock | fixtures/fleet-seed13/workload.yaml | 1.614 | 2143979 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 4030464 | 51/52 |
| stock-fleet-17 | stock | fixtures/fleet-seed17/workload.yaml | 1.615 | 3167944 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1515520 | 52/52 |
| stock-fleet-19 | stock | fixtures/fleet-seed19/workload.yaml | 1.604 | 2183969 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1314816 | 52/51 |
| stock-scale-1000 | stock | scale 1000 people | 1.763 | 2671948 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 25378816 | 51/52 |
| stock-scale-5000 | stock | scale 5000 people | 2.456 | 3207823 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 72859648 | 52/52 |
| stock-scale-15000 | stock | scale 15000 people | 3.991 | 9071457 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 236150784 | 52/52 |
| topk20-syn-1 | topk20 | workload/jml.yaml (synthetic, Nov 14 workload) | 1.566 | 1971931 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 827392 | 52/52 |
| topk20-syn-2 | topk20 | workload/jml.yaml (synthetic, Nov 14 workload) | 1.565 | 2261323 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 704512 | 52/52 |
| topk20-syn-3 | topk20 | workload/jml.yaml (synthetic, Nov 14 workload) | 1.555 | 2163695 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 593920 | 52/52 |
| topk20-syn-4 | topk20 | workload/jml.yaml (synthetic, Nov 14 workload) | 1.552 | 1511632 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 737280 | 52/52 |
| topk20-syn-5 | topk20 | workload/jml.yaml (synthetic, Nov 14 workload) | 1.561 | 1643938 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 409600 | 52/52 |
| topk20-hr-7 | topk20 | fixtures/hr-idp-seed7/workload.yaml | 1.758 | 3327883 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 4984832 | 52/52 |
| topk20-hr-11 | topk20 | fixtures/hr-idp-seed11/workload.yaml | 1.741 | 2279988 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 4653056 | 52/52 |
| topk20-hr-13 | topk20 | fixtures/hr-idp-seed13/workload.yaml | 1.756 | 2803927 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 4317184 | 52/52 |
| topk20-hr-17 | topk20 | fixtures/hr-idp-seed17/workload.yaml | 1.786 | 2419944 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 5402624 | 52/52 |
| topk20-hr-19 | topk20 | fixtures/hr-idp-seed19/workload.yaml | 1.724 | 2215880 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 4534272 | 52/52 |
| topk20-fleet-7 | topk20 | fixtures/fleet-seed7/workload.yaml | 1.610 | 2323951 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1318912 | 52/52 |
| topk20-fleet-11 | topk20 | fixtures/fleet-seed11/workload.yaml | 1.610 | 1935872 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1310720 | 52/52 |
| topk20-fleet-13 | topk20 | fixtures/fleet-seed13/workload.yaml | 1.619 | 3411890 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1622016 | 52/52 |
| topk20-fleet-17 | topk20 | fixtures/fleet-seed17/workload.yaml | 1.606 | 2491863 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 1523712 | 52/52 |
| topk20-fleet-19 | topk20 | fixtures/fleet-seed19/workload.yaml | 1.618 | 2363752 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 2162688 | 52/52 |
| topk20-scale-1000 | topk20 | scale 1000 people | 1.755 | 2894639 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 25280512 | 52/52 |
| topk20-scale-5000 | topk20 | scale 5000 people | 2.418 | 4603832 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 73613312 | 52/52 |
| topk20-scale-15000 | topk20 | scale 15000 people | 4.023 | 8579640 | MISSING:UndefinedFile reading /sys/fs/cgroup/memory.peak | 235458560 | 52/52 |

Totals: wall 0.038 h over 54 jobs; host CPU (whole host) 0.0713 CPU-hours; client host CPU (whole host) 0.0004 CPU-hours; GPU-hours 0 (no GPU device attached, see gpu_device_requests in meta); paid API calls: none (the harness makes no model or API calls).


## Failed or skipped jobs (kept visible; each needs a root cause and a re-run)

none



