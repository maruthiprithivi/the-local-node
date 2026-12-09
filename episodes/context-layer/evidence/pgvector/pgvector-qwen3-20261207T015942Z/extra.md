# Extra tables

## Step latency in ms (client and local Postgres on the same host, no container; NOT comparable with the Nov 14 ssh-tunnel latency)

| config | scenario | op | n | p50 | p95 | max |
|---|---|---|---|---|---|---|
| hnsw | fleet | read_back | 321 | 0.09 | 0.20 | 0.46 |
| hnsw | fleet | ask | 181 | 0.32 | 0.76 | 1.10 |
| hnsw | fleet | write/revoke/forget | 321 | 1.26 | 3.24 | 47.21 |
| hnsw | hr | read_back | 657 | 0.10 | 0.22 | 6.16 |
| hnsw | hr | ask | 299 | 0.53 | 0.83 | 1.04 |
| hnsw | hr | write/revoke/forget | 657 | 0.72 | 6.20 | 44.36 |
| hnsw | syn | read_back | 115 | 0.10 | 0.23 | 0.63 |
| hnsw | syn | ask | 130 | 0.23 | 0.68 | 2.10 |
| hnsw | syn | write/revoke/forget | 115 | 0.69 | 1.80 | 5.94 |
| stock | fleet | read_back | 321 | 0.08 | 0.21 | 0.51 |
| stock | fleet | ask | 181 | 0.31 | 0.83 | 0.96 |
| stock | fleet | write/revoke/forget | 321 | 0.64 | 1.97 | 3.87 |
| stock | hr | read_back | 657 | 0.09 | 0.26 | 0.67 |
| stock | hr | ask | 299 | 0.51 | 0.87 | 1.09 |
| stock | hr | write/revoke/forget | 657 | 0.53 | 3.97 | 10.18 |
| stock | syn | read_back | 115 | 0.09 | 0.29 | 1.90 |
| stock | syn | ask | 130 | 0.26 | 0.52 | 0.92 |
| stock | syn | write/revoke/forget | 115 | 0.55 | 1.76 | 4.02 |
| topk20 | fleet | read_back | 321 | 0.07 | 0.23 | 0.55 |
| topk20 | fleet | ask | 181 | 0.32 | 0.72 | 1.02 |
| topk20 | fleet | write/revoke/forget | 321 | 0.57 | 1.91 | 7.16 |
| topk20 | hr | read_back | 657 | 0.08 | 0.17 | 0.68 |
| topk20 | hr | ask | 299 | 0.48 | 0.82 | 6.38 |
| topk20 | hr | write/revoke/forget | 657 | 0.50 | 3.62 | 9.05 |
| topk20 | syn | read_back | 115 | 0.08 | 0.16 | 0.36 |
| topk20 | syn | ask | 130 | 0.21 | 0.46 | 1.01 |
| topk20 | syn | write/revoke/forget | 115 | 0.47 | 1.50 | 3.30 |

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
| hnsw | fleet | 5 | 123 | 123 | 0 | 1261568..1286144 -> 1040384..1105920 |
| hnsw | hr | 5 | 911 | 911 | 0 | 2932736..3219456 -> 1703936..1998848 |
| hnsw | syn | 5 | 90 | 90 | 0 | 434176..434176 -> 163840..163840 |
| stock | fleet | 5 | 123 | 123 | 0 | 737280..737280 -> 573440..581632 |
| stock | hr | 5 | 911 | 911 | 0 | 2383872..2613248 -> 1302528..1515520 |
| stock | syn | 5 | 90 | 90 | 0 | 229376..229376 -> 106496..106496 |
| topk20 | fleet | 5 | 123 | 123 | 0 | 737280..737280 -> 573440..581632 |
| topk20 | hr | 5 | 911 | 911 | 0 | 2383872..2613248 -> 1302528..1515520 |
| topk20 | syn | 5 | 90 | 90 | 0 | 229376..229376 -> 106496..106496 |
