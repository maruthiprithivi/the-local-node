# Redis 8 OSS semantic cache (Building the context engine, Block 3)

How many repeated, reworded questions can skip the local model, and how often does the cache hand back a wrong answer?

This kit runs a semantic cache on **Redis 8.4.8 OSS** (self-hosted, free, AGPLv3 licence option) in two arms:

- `ft.search-hnsw`: a Hash per entry plus an HNSW vector index queried with `FT.SEARCH` (COSINE), with a TTL.
- `vector-set-beta`: Redis vector sets (`VADD` / `VSIM`). This arm is **beta**.

The embedder is `Qwen/Qwen3-Embedding-0.6B` at revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`, run in-process. RedisVL, LangCache and hosted services are not used. Everything runs locally; nothing needs an account or a paid service.

## REPRODUCE

> **Use at your own risk.** Everything here is provided "as is", with no warranty of any kind. Run it only on your own hardware, at your own risk and discretion; published results come from specific setups and may not transfer to yours.

You need Linux or macOS with Docker (local daemon on a unix socket), Python 3.11 or newer, `git`, and about 4 GB of free disk for the pinned image, the Python packages and the embedder snapshot. A GPU is optional.

```bash
git clone https://github.com/maruthiprithivi/the-local-node.git
cd the-local-node/episodes/context-layer
./tools/repro_redis_cache.sh
```

On a CPU-only host, or any host where the embedder runs in float32, allow a small count difference:

```bash
TOL=2 ./tools/repro_redis_cache.sh
```

What the command does:

1. Creates a fresh virtual environment in the output folder and installs pinned packages (`redis==8.2.0`, `sentence-transformers==6.3.0`, `transformers==5.27.1`, `huggingface_hub==2.7.0`, `numpy==2.5.5`, plus the torch build pip picks for your platform).
2. Runs the offline unit tests for this kit (32 tests).
3. Downloads the pinned embedder snapshot from Hugging Face (no token) and checks every file against `tools/embedder-manifest.sha256`. If you already have the snapshot, pass `SNAPSHOT=<dir named by the revision>`.
4. Pulls `redis:8.4.8@sha256:b9e537e7a39419c7cc2da1b359932a69de48a891c91f3fb605e19021148bc0fb` and starts a throwaway container on `127.0.0.1` with a per-run password.
5. Replays the 60 recorded warm answers from `evidence/redis-cache/live-20261207/warm-answers.jsonl` through both arms, so **no language model is called**.
6. Compares hits, correct hits and false hits per arm and threshold with the recorded 7 Dec 2026 run, writes `compare.md`, and removes only the container it started.

Output goes to `evidence/redis-cache/repro-<stamp>/` (or `OUT=<new folder>`). `OUT` must not exist yet. The last lines of `compare.md` give the verdict, `PASS` or a list of rows outside the tolerance. The script refuses to start above 85% load or memory and stops its own work above 95% or at 85 C.

## Disclosures

- **Latency, hit versus miss, is not separable at N=60.** Every lookup embeds the question first, and the embedder call (median about 9.4 ms) dominates the lookup (median about 9.6 ms). The Redis-side part is about 0.2 ms for `ft.search-hnsw` and about 0.35 ms for `vector-set-beta`. So hit and miss lookups look alike (for example `ft.search-hnsw` at 0.80: hit p50 9.65 ms, miss p50 9.63 ms). The real saving on a hit is the skipped model call, which took a mean of 17.9 s for the recorded warm answers (capped at 200 tokens). The per-threshold hit and miss latency columns in the raw rows are kept, but they should not be read as a hit-versus-miss speed difference.
- **The workload is synthetic by design.** `workload/paraphrases.json` is a made-up set written for a fictional company ("Example Co") and a course FAQ: 60 intent groups with 5 phrasings each (300 questions) plus 20 hand-written negatives. It contains no real bot prompts or user traffic, so there is no real-traffic hit rate, and daily-use realism is partial.

Other limits, stated next to the numbers:

- The similarity scales differ. `ft.search-hnsw` reports cosine similarity; `vector-set-beta` reports the Redis `VSIM` score, which is (1 + cosine) / 2. The same threshold is not the same cutoff: the `vector-set-beta` 0.90 row has the same counts as `ft.search-hnsw` 0.80. Do not read the beta arm's higher hit rate at 0.80 as vector sets beating FT.SEARCH.
- 57 of the 60 warm answers were cut at 200 tokens, so tokens and GPU-seconds saved are for capped answers and are lower bounds. Answer quality was not judged: "correct" means the cached entry's intent label equals the probe's intent.
- One run, one seed. The intervals are Clopper-Pearson 95% over probes and do not model the grouping into intents, so they are narrower than the true uncertainty. There are only 20 negatives.
- RAM per 10,000 entries comes from a synthetic fill with random unit vectors. The arms are not like-for-like (FLOAT32 vectors plus text plus TTL, against int8 without TTL).
- Two named embedder configurations exist and are never merged. The recorded run (`sym-prompt`) put the query prompt on stored questions and probes. The preregistered variant (`asym-prompt`, `tools/rcache_live_asym.py`) puts no prompt on stored questions; it does worse at the same thresholds (`ft.search-hnsw` 0.80: 10.4% hit rate against 22.5%).

## Results (recorded run, 7 Dec 2026)

Run IDs `redis-ft.search-hnsw-20261207T084532-fd6bb0` and `redis-vector-set-beta-20261207T084543-315f52`. 240 reworded positive probes and 20 negatives per arm. Hit rate = correct hits / 240. False hits = wrong-intent hits plus hits on negatives, over 260 probes.

| arm | threshold (native) | hit rate | false hits |
|---|---:|---:|---:|
| ft.search-hnsw | 0.80 | 22.5% (54/240) | 6.5% (17/260) |
| ft.search-hnsw | 0.85 | 12.1% (29/240) | 2.3% (6/260) |
| ft.search-hnsw | 0.90 | 1.2% (3/240) | 0.4% (1/260) |
| ft.search-hnsw | 0.95 | 0.0% (0/240) | 0.0% (0/260) |
| vector-set-beta | 0.80 (= cosine 0.60) | 54.2% (130/240) | 29.6% (77/260) |
| vector-set-beta | 0.85 (= cosine 0.70) | 42.9% (103/240) | 16.5% (43/260) |
| vector-set-beta | 0.90 (= cosine 0.80) | 22.5% (54/240) | 6.5% (17/260) |
| vector-set-beta | 0.95 (= cosine 0.90) | 1.2% (3/240) | 0.4% (1/260) |

With this embedder and these thresholds the cache saves little and is often wrong when it answers. The nearest cached entry has the correct intent for only 150 of 240 (`ft.search-hnsw`) and 151 of 240 (`vector-set-beta`) positive probes, so no threshold can pass about 62%.

RAM for 10,000 entries (synthetic fill, measured delta over the empty index): `ft.search-hnsw` 126,795,008 B (about 126.8 MB), `vector-set-beta` 29,737,584 B (about 29.7 MB).

## Replays

| replay | host | embedder | verdict (tolerance 2 per count) |
|---|---|---|---|
| 16 Dec 2026 | x86_64, Redis 8.4.8 amd64 | device and dtype not recorded | PASS, 8 of 8 rows |
| 18 Dec 2026 | aarch64, Redis 8.4.8 arm64 container | CPU, float32 | PASS, 8 of 8 rows |

In both replays the only count difference is one borderline probe in `vector-set-beta` at 0.80 (correct 130 to 129, false 77 to 78). The recorded 7 Dec run used a GPU with bfloat16. The 18 Dec arm64 replay output is in `evidence/redis-cache/repro-20261218-arm64/`.

## Files

| path | what it is |
|---|---|
| `tools/repro_redis_cache.sh` | the one-command replay repro |
| `tools/rcache_live.py`, `tools/rcache_compare.py` | the two-arm replay and the comparator |
| `tools/rcache_live_asym.py` | the `asym-prompt` variant runner |
| `tools/rcache_warm.py` | records the 60 warm model answers (not needed for the replay) |
| `tools/embedder-manifest.sha256` | file digests of the pinned embedder snapshot |
| `ctxlayer/rcache/` | cache arms, embedders, evaluation core |
| `tests/test_rcache*.py`, `tests/test_repro_*.py`, `tests/repro_harness.py` | unit and repro-script tests |
| `workload/paraphrases.json`, `workload/spec.md`, `workload/SHA256SUMS` | the frozen synthetic set and its spec |
| `evidence/redis-cache/live-20261207/` | recorded run: raw JSONL, warm answers, Redis metadata, run notes, the failed thinking-length pilot row, temperature samples |
| `evidence/redis-cache/repro-20261218-arm64/` | arm64 replay output |

The public copy of `workload/paraphrases.json` and `workload/spec.md` differs from the frozen files only in metadata wording (machine and role labels removed); no question, intent or negative changed. Frozen sha256: `paraphrases.json` `ed27e72193b50d4252db15cefc4938a294356215d08530a24c05d516f6414b08`, `spec.md` `e09ea9196e19c53cac9602bad808e22cf2e5b5353edb8a8f2cf73cfffcc82991`. The public copies are listed in `workload/SHA256SUMS`.
