# Extra tables

## Step latency in ms (client and local Postgres on the same host, no container; NOT comparable with the Nov 14 ssh-tunnel latency)

| config | scenario | op | n | p50 | p95 | max |
|---|---|---|---|---|---|---|
| hnsw | fleet | read_back | 321 | 0.06 | 0.17 | 0.62 |
| hnsw | fleet | ask | 181 | 0.10 | 0.29 | 0.66 |
| hnsw | fleet | write/revoke/forget | 321 | 0.70 | 2.17 | 19.49 |
| hnsw | hr | read_back | 657 | 0.07 | 0.16 | 0.67 |
| hnsw | hr | ask | 299 | 0.12 | 0.24 | 0.49 |
| hnsw | hr | write/revoke/forget | 657 | 0.45 | 3.26 | 10.19 |
| hnsw | syn | read_back | 115 | 0.07 | 0.31 | 5.41 |
| hnsw | syn | ask | 130 | 0.11 | 0.29 | 0.65 |
| hnsw | syn | write/revoke/forget | 115 | 0.36 | 1.70 | 3.27 |
| stock | fleet | read_back | 321 | 0.06 | 0.14 | 0.59 |
| stock | fleet | ask | 181 | 0.11 | 0.31 | 0.72 |
| stock | fleet | write/revoke/forget | 321 | 0.33 | 1.42 | 5.02 |
| stock | hr | read_back | 657 | 0.06 | 0.14 | 0.78 |
| stock | hr | ask | 299 | 0.10 | 0.24 | 0.67 |
| stock | hr | write/revoke/forget | 657 | 0.32 | 2.20 | 7.20 |
| stock | syn | read_back | 115 | 0.07 | 0.28 | 0.61 |
| stock | syn | ask | 130 | 0.10 | 0.29 | 0.50 |
| stock | syn | write/revoke/forget | 115 | 0.33 | 1.55 | 6.27 |
| topk20 | fleet | read_back | 321 | 0.05 | 0.13 | 0.79 |
| topk20 | fleet | ask | 181 | 0.09 | 0.27 | 0.80 |
| topk20 | fleet | write/revoke/forget | 321 | 0.32 | 1.55 | 5.74 |
| topk20 | hr | read_back | 657 | 0.05 | 0.12 | 0.50 |
| topk20 | hr | ask | 299 | 0.09 | 0.19 | 0.53 |
| topk20 | hr | write/revoke/forget | 657 | 0.37 | 2.59 | 43.59 |
| topk20 | syn | read_back | 115 | 0.06 | 0.23 | 0.78 |
| topk20 | syn | ask | 130 | 0.09 | 0.32 | 0.67 |
| topk20 | syn | write/revoke/forget | 115 | 0.29 | 1.06 | 1.54 |

## Synthetic workload (stock, 5 runs): probes by subject kind (split by subject kind)

| axis | kind | passed | total |
|---|---|---|---|
| entity | agent | 5 | 5 |
| entity | human | 5 | 5 |
| entity | mcp_server | 5 | 5 |
| entity | skill | 5 | 5 |
| freshness | agent | 15 | 15 |
| freshness | human | 10 | 10 |
| freshness | mcp_server | 15 | 15 |
| freshness | skill | 15 | 15 |
| identity_permission | agent | 10 | 10 |
| identity_permission | human | 5 | 15 |
| identity_permission | mcp_server | 0 | 5 |
| identity_permission | skill | 0 | 5 |
| meaning_flip | agent | 0 | 5 |
| meaning_flip | human | 0 | 5 |
| meaning_flip | mcp_server | 0 | 5 |
| meaning_flip | skill | 0 | 5 |

## Deleted rows still on disk, and what VACUUM FULL gave back (final step of every run)

| config | scenario | runs | deletes | dead tuples at end | autovacuum runs | total B before -> after VACUUM FULL |
|---|---|---|---|---|---|---|
| hnsw | fleet | 5 | 123 | 123 | 0 | 163840..172032 -> 131072..139264 |
| hnsw | hr | 5 | 911 | 911 | 0 | 262144..286720 -> 188416..204800 |
| hnsw | syn | 5 | 90 | 90 | 0 | 90112..90112 -> 81920..81920 |
| stock | fleet | 5 | 123 | 123 | 0 | 114688..122880 -> 90112..90112 |
| stock | hr | 5 | 911 | 911 | 0 | 212992..237568 -> 147456..163840 |
| stock | syn | 5 | 90 | 90 | 0 | 65536..65536 -> 65536..65536 |
| topk20 | fleet | 5 | 123 | 123 | 0 | 114688..122880 -> 90112..90112 |
| topk20 | hr | 5 | 911 | 911 | 0 | 212992..237568 -> 147456..163840 |
| topk20 | syn | 5 | 90 | 90 | 0 | 65536..65536 -> 65536..65536 |
