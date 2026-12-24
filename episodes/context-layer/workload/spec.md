# Spec — Redis 8 OSS semantic cache (paraphrase freeze)

Frozen, 2026-12-07 (Asia/Singapore). Official run uses this frozen set, not the v0 draft at 3206f53. Changes after this freeze are a new version plus a new hash, with a stated reason.

Sources: this kit (`episodes/context-layer`) and its recorded pins.

## Purpose

Question (from the item): how many repeated, reworded questions can skip the local model, and how often does the cache hand back a wrong answer?

The run compares two Redis 8 OSS arms on the same frozen paraphrase set, at four similarity thresholds, and reports hit rate, false-hit rate, hit vs miss latency, tokens and GPU-seconds saved, and RAM.

## Workload (frozen)

- File: `workload/paraphrases.json` (`workload` = `paraphrases-v1`, `status` = `frozen`).
- Positives: 60 intent groups × 5 questions = 300. Themes (12 groups each): `jml-access`, `jml-agents`, `jml-process`, `course-faq`, `course-ops`.
- Protocol (already in `ctxlayer/rcache/evalrun.py`): warm the first phrasing of each intent with a model call and store it (60 misses per arm). Probe the other four phrasings (240 positives that should hit the same intent) plus the 20 negatives (intent not in the cache; any hit is a false hit). Similarity is computed once per probe; thresholds are applied afterwards.
- In-set hard negatives: neighbouring same-theme intents are deliberately close (e.g. ticket-queue vs KB access). A probe that matches a *different* cached intent is a false hit.
- Explicit negatives (20, in `paraphrases.json`, not hardcoded in the CLI): 10 out-of-domain items moved from `cli.py` at 3206f53, plus 10 hand-written near-misses added at this freeze (shared wording, different question). Both kinds are labelled (`kind`: `ood` or `near-miss`). Disclose them; they are synthetic and hand-written, not model-drafted.
- The set is synthetic JML-world + course FAQ, not real bot prompts, by design. It is written as questions an employee, admin, or course learner would actually ask. It is not a production-log sample.

## Arms

Run both arms, same workload, same embedder, same generator, one detached run, flush the cache between arms (`tools/repro_redis_cache.sh`).

| Arm id (report this label) | Implementation | Notes |
|---|---|---|
| `ft.search-hnsw` | Hash + HNSW via `FT.SEARCH`, COSINE, TTL (default 3600 s) | Primary arm |
| `vector-set-beta` | Redis vector sets (`VADD`/`VSIM`) | Labelled **beta** in every table and sentence |

RedisVL, LangCache, Agent Memory and Redis Iris are out of this kit.

## Thresholds

`0.80`, `0.85`, `0.90`, `0.95` — taken from `evalrun.sweep`. Report every threshold for both arms. Do not pick a favourite after seeing scores.

Comparability break (disclose next to any cross-arm comparison): `FtSearchCache` reports `similarity = 1 - COSINE distance` (cosine similarity). `VectorSetCache` reports the raw Redis `VSIM` score, which the kit's fake Redis treats as `(1 + cosine) / 2` on 0..1. Those numbers are not the same scale unless a live check shows otherwise. Record one exact-repeat lookup score on each arm (the warm phrasing looked up again) in the run log. If both are ~1.0, say so; if they differ, do not treat the same threshold as equivalent across arms.

## Metrics

Measure every item, or leave it visibly blank with a reason. No row is dropped or imputed. Errors, timeouts, refusals and bad outputs are counted and kept in the raw JSONL, not scored as 0 or as a miss-by-default without a recorded error.

- **Hit rate**: correct hits / 240 positive probes (cached intent equals the probe's intent and similarity ≥ t).
- **False-hit rate**: false hits / all probes (240 positives + 20 negatives). A false hit is any hit whose cached intent is not the probe's intent; every negative hit is false. Also report `false_share_of_hits`, and break false hits into wrong-intent positives vs negative hits (`ood` vs `near-miss`).
- **Latency**: p50 and p95 of `lookup_ms`, separately for hits and misses, at each threshold. The kit summary currently emits only `hit_ms_p50` and `miss_ms_p50`. Compute p95 from the raw probe rows. Keep every miss row in the JSONL.
- **Tokens and GPU-seconds saved**: sum of the recorded warm-call cost of the intent a *correct* hit avoids. Do not credit false hits.
- **RAM**: record `used_memory` and `entries` (60 after warm). Report RAM per 10k entries as `(used_memory / entries) * 10000`, labelled as a linear extrapolation from N=60, not a measured 10k load — unless a separate 10k fill probe is also run and fits the caps, in which case report that as its own named measurement.

## Eval-standard rules

- Full set, both arms, all four thresholds. No subset headline.
- Label each arm exactly as configured (`ft.search-hnsw` or `vector-set-beta`), never a shorter name that implies a default that was not run.
- Root-cause every failed row from raw errors and, for every model call, `finish_reason` and token counts. Fix and re-run, or leave the item blocked with the cause.
- Write-up must include a section titled "Gaps and how each was addressed".
- The set is synthetic; never pass it off as real user traffic.

## Pins

| Pin | Value |
|---|---|
| Workload | `workload/paraphrases.json` (paraphrases-v1), sha256 in `workload/SHA256SUMS` |
| Redis | `redis:8.4.8@sha256:b9e537e7a39419c7cc2da1b359932a69de48a891c91f3fb605e19021148bc0fb` (AGPLv3 option of the tri-licence). Loopback only, throwaway container, 2g/2cpu as in the repro script |
| redis-py | `redis==8.2.0` |
| Embedder | `Qwen/Qwen3-Embedding-0.6B`, HF revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`, dim 1024. Queries use the model's query prompt convention recorded there |
| Generator | local `qwen3.8-27b` on a local OpenAI-compatible endpoint, temperature 0, seed 7, `max_tokens` 200 as in `cli.py`. Concurrency ≤ 4 |
| Warm calls | 60 per arm (120 if both arms are flushed and re-warmed). Probes do not call the generator |

## Stop rules and slot (7 Dec 2026)

- Model host: low-duty only, concurrency ≤ 4. Stop adding new load at 75 °C (10 s mean must stay under 78 °C). Everything off by 19:50 SGT for the 20:15 Qwen4 swap.
- Embed host (Redis container and embedder): one job at a time; 85% load cap (add no load) / 95% (cut own load).
- Default cache TTL is 3600 s. If a run might exceed that, raise TTL before the official run and disclose it as a named config; do not let silent expiry look like a miss.
- No spend. No secrets printed. Public-repo code only in a sandbox.

## Predictions and pass criteria

This block has no numeric pass bar and no pre-registered hit-rate or false-hit-rate prediction. Report the metrics as measured. G19 9/9 (2026-12-07) is a construction-test gate already passed; it is not a cache-quality bar.

## Disclosed limits

- Synthetic JML + course FAQ only; not real bot prompts.
- 19 wording fixes at freeze (label drift or cross-group leakage) are listed in `paraphrases.json` under `freeze_edits`. No new positive intents were invented.
- Explicit near-miss negatives were added by hand at freeze because they were missing from the file.
- Cross-arm threshold scores may not share a similarity scale (see Thresholds).
- RAM per 10k is an extrapolation unless a 10k probe is run.
- `vector-set-beta` is beta and may change or break.
