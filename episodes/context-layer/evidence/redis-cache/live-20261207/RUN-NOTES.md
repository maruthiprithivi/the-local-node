# Redis 8 OSS semantic cache: live run, 7 Dec 2026. Synthetic JML + course-FAQ set, not real traffic.

Code: kit commit 9014736 (development branch) on top of freeze b28a393. Workload `paraphrases-v1` sha256 ed27e721…6414b08, spec.md sha256 e09ea919…cc82991 (both verified before the run).
Run IDs: `redis-ft.search-hnsw-20261207T084532-fd6bb0`, `redis-vector-set-beta-20261207T084543-315f52` (batch `redis-cache-live-20261207T084532`, times UTC).
Raw: `redis-cache-live.jsonl` (260 probe rows per arm with lookup_ms, embed_ms, redis_ms; threshold rows with p50/p95; exact_repeat, memory, fill10k_probe). Warm calls: `warm-answers.jsonl` (60 rows, finish_reason, tokens, seconds).

## Setup (as run)
- Redis `redis:8.4.8@sha256:b9e537e7…` (amd64 on the embed host), loopback 127.0.0.1:56379, 2g/2cpu, bench.slice, torn down after (container + image removed). redis-py 8.2.0 with protocol=2.
- Embedder Qwen/Qwen3-Embedding-0.6B rev 97b0c614…, in-process on the embed host RTX 4080 SUPER, bf16, 1024 dims, the model's query prompt on every text (stored and probed), no HTTP port opened. 6 untimed warm-up embeds.
- Generator: the LLM host `qwen3.8-27b-nvfp4`, temperature 0, seed 7, max_tokens 200, concurrency 4. 61 calls in total (see gaps), peak concurrency 4, the LLM host max thermal zone 69 C / GPU 65 C (5 s samples, 16:36-16:46 SGT), 75 C gate never reached.
- Both arms replay the same 60 recorded warm answers (one call per intent, first phrasing), so the model was called 60 times, not 120. Cost per saved call = that recorded call's tokens/seconds (seconds measured under concurrency 4).

## Results (240 positives, 20 negatives; thresholds applied to one similarity per probe)
See the table in the item log. Hit rate = correct hits / 240. False-hit rate = false hits / 260.

## Gaps and how each was addressed
1. First warm call (thinking on) used all 200 tokens in reasoning: finish_reason=length, empty content. Root cause: reasoning budget under max_tokens 200. Fix: `chat_template_kwargs.enable_thinking=false` (max_tokens kept 200); the 60 calls were then run. The failed pilot row is kept (`pilot-call1-thinking-length.jsonl`). Thinking-off is a deviation from cli.py's request body.
2. 57 of the 60 warm answers hit the 200-token limit (finish_reason=length), so cached answers are truncated. Tokens/GPU-seconds saved are therefore for 200-token-capped answers. Not a retrieval issue; every answer is non-empty.
3. Two code bugs found live and fixed before the numbers: FT.CREATE HNSW attribute count was 10 (needs 12, EF_RUNTIME fell outside) and redis-py 8 defaults to RESP3 while cache.py parses RESP2 (now protocol=2). Failed attempts' logs kept (`run-attempt1-*`, `run-attempt2-*`, shared folder only). No numbers came from those attempts; unit tests do not catch either because they use a fake Redis.
4. Similarity scales differ across arms (spec): ft = cosine; vector-set VSIM = (1+cos)/2. Live exact-repeat check: ft 1.000 x3; vector-set 0.999, 1.000, 1.000 (vector sets quantize to int8 by default). The same threshold is NOT the same cutoff: the vector-set 0.90 row has identical counts to ft 0.80, and vector-set 0.95 to ft 0.90.
5. RAM per 10k: the N=60 linear extrapolation is misleading for ft.search-hnsw (HNSW pre-allocates; 60 entries cost 6.1 MB, extrapolates to 1.26 GB per 10k). The separately named measured 10k fill probe (synthetic random unit vectors, same cache code path, answers cycled from the 60 recorded) is the number to use. Both are in the raw JSONL.
6. Latency: the lookup_ms includes the embedder call (about 9.6 ms, GPU bf16, batch of 1) so hit and miss lookups look alike; Redis-side time is `redis_ms` (about 0.2 ms ft, 0.35 ms vector-set at N=60). The miss cost is the model call (mean 17.9 s, 200-token cap), which is not part of lookup_ms.
7. Hit rates are low at the lowest threshold with this embedder and the query prompt on both sides; no prompt or threshold tuning was done after seeing scores (per spec). The verdict came from an independent scoring pass.
8. One run only, no CIs; probes ordered as in the file; embedder warm-up excluded; p95 computed from raw lookup_ms with linear interpolation.
