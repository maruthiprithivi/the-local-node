| arm | threshold | probes | hits | correct | false | status |
|---|---:|---:|---:|---:|---:|---|
| ft.search-hnsw | 0.8 | 260 -> 260 | 71 -> 71 | 54 -> 54 | 17 -> 17 | match |
| ft.search-hnsw | 0.85 | 260 -> 260 | 35 -> 35 | 29 -> 29 | 6 -> 6 | match |
| ft.search-hnsw | 0.9 | 260 -> 260 | 4 -> 4 | 3 -> 3 | 1 -> 1 | match |
| ft.search-hnsw | 0.95 | 260 -> 260 | 0 -> 0 | 0 -> 0 | 0 -> 0 | match |
| vector-set-beta | 0.8 | 260 -> 260 | 207 -> 207 | 130 -> 129 | 77 -> 78 | match |
| vector-set-beta | 0.85 | 260 -> 260 | 146 -> 146 | 103 -> 103 | 43 -> 43 | match |
| vector-set-beta | 0.9 | 260 -> 260 | 71 -> 71 | 54 -> 54 | 17 -> 17 | match |
| vector-set-beta | 0.95 | 260 -> 260 | 4 -> 4 | 3 -> 3 | 1 -> 1 | match |

10k fill RAM (ft.search-hnsw): recorded 126795008 B, repro 126795792 B (host-dependent, not gated)

10k fill RAM (vector-set-beta): recorded 29737584 B, repro 29754416 B (host-dependent, not gated)

recorded: redis 8.4.8 embedder Qwen/Qwen3-Embedding-0.6B@97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3 device cuda (7 Dec run) dtype bfloat16
repro:    redis 8.4.8 embedder Qwen/Qwen3-Embedding-0.6B@97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3 device cpu dtype float32 machine aarch64

verdict (tolerance 2 per count): PASS
