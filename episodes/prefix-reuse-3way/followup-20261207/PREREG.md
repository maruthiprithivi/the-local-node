# PREREG: prefix reuse, stock settings and daily use (follow-up to BL-0031)

Written 5 Dec 2026 (SGT) before any run. Kit commit base: `e152661` (BL-0031 source). Nothing in this file may be edited after the first GPU run; a change after that goes in an "Amendments" section at the bottom with the date and the reason.

Two runs, one server instance per engine, one engine at a time on one host:

- **Run 1: stock baseline.** vLLM, SGLang and Ollama on their default configuration, same model and prefix lengths as BL-0031.
- **Run 2: daily use.** A repeated system prompt with varying user turns and agent tool loops, fixed seed.

Standards this meets: evaluation standard section 3 (stock baseline, disclosed changes), section 4 (realistic daily use), section 1/2 (no imputation, full set, failures become rows), section 6 (gaps section below), section 7 (85% add-no-load, 95% cut).

## 1. What "stock" means here, and the one deviation

Stock = the engine as its image ships it: no tuning flags, no env variables that change engine behaviour, the model's own max length / context, CUDA graphs and prefix caching as the engine defaults them.

**One deviation per engine, forced by the host's memory rules, disclosed in every label.** On a 121.6 GiB unified-memory host with 85% add-no-load, a true stock vLLM (`--gpu-memory-utilization` 0.9) and SGLang (auto memory fraction) cannot start without breaking the cap. Each engine gets exactly one memory-envelope setting and nothing else:

| Engine | Label used in every table | Envelope setting |
|---|---|---|
| vLLM | `vLLM stock except memory envelope` | `--gpu-memory-utilization 0.25` |
| SGLang | `SGLang stock except memory envelope` | `--mem-fraction-static 0.25` |
| Ollama | `Ollama stock` (container `--memory 28g`) | none on the engine; the cgroup cap only |

Run 1 and 2 never use the words "default" or "stock" without that qualifier for vLLM and SGLang.

Harness items that are not engine tuning, all disclosed: vLLM gets `VLLM_SERVER_DEV_MODE=1` (needed for `/reset_prefix_cache`, which both runs call to get a defined cold state); requests are sent with temperature 0 and seed 0 (per-request sampling, not a server setting); Ollama gets `OLLAMA_HOST` (the image needs to listen inside its own network namespace); the model is imported with a Modelfile that contains only `FROM` the GGUF.

`stockcheck.py` reads the engine's own start-up log, the launch command and the container env after each run, and writes `stockcheck.json`. It records, per engine, which defaults the engine actually reported (prefix caching on/off, chunked prefill, eager vs CUDA graphs, max length, radix cache, Ollama default context and keep-alive) and compares them with what `defaults_expected.json` predicted. A mismatch is a finding that is reported, never an error that is hidden. A run whose check fails is labelled "not stock" and cannot be the baseline.

## 2. Named configurations (the only allowed changes, each needs its trigger)

A change is made only when the engine's own log proves the cause. `ladder.py` decides from the log, not from me. Each change is a separate row with its own name; stock stays the baseline and is always reported.

| Name | Change | Trigger (from the engine's log) |
|---|---|---|
| `vllm-maxlen` | `--max-model-len 32768` | stock start-up fails and the log says the 262144 context does not fit the KV cache |
| `sglang-mamba` | `--max-mamba-cache-size 64` | stock start-up fails and the log says there is not enough GPU memory for the hybrid (mamba) state cache |
| `ollama-ctx` | `OLLAMA_CONTEXT_LENGTH=32768` | stock start-up fails with an out-of-memory error at the VRAM-tiered default context (262144) |
| `vllm-enable-prefix-caching` | `--enable-prefix-caching` | stock start-up succeeds and the engine's log reports prefix caching OFF as shipped; this runs as an extra named row |

If stock fails and no trigger matches, the failure is root-caused by hand from the logs, written up, and the engine's baseline cell stays empty with the cause. It is not imputed from BL-0031.

## 3. Run 1 protocol (stock prefix probe)

- Model `Qwen3.5-4B-BF16` (HF tree for vLLM/SGLang, the BL-0031 GGUF for Ollama, sha `4ba990ad...`; weights are hash-checked before the run).
- Prefix lengths 256, 1024, 4096 tokens of `" alpha"`, built with the model's tokenizer and asserted to the exact count. Two suffixes: `"\nQuestion A: Reply OK."` and `"\nQuestion B: Reply OK."`. `max_tokens` 16.
- Per repeat: reset the engine's prefix cache, send prefix+A (cold, must be a miss), send prefix+B (repeated prefix). For Ollama an unload and a reload with server defaults replaces the reset, then a primer request, as in BL-0031.
- **Repeats: 10 per cell** (BL-0031 had 3). 3 prefixes x 10 repeats x 2 requests = 60 requests per engine.
- Cache accounting: vLLM `prefix_cache_hits_total` delta (the same source as BL-0031), SGLang `cached_tokens` in `meta_info`, Ollama `prompt_eval_cached_count`. If a stock server exposes none, the cell says "not measurable". It is never shown as 0.
- Differences from BL-0031 that break comparability are in section 8.

### Run 1 hypotheses (predictions written before the run; they are not pass gates)

BL-0031 values are in `baseline-bl0031/` (3 repeats each, tuned settings).

- **H1.1 vLLM:** repeated-prefix hit fraction is 0 at 256 (block granularity), at least 0.4 at 1024, at least 0.85 at 4096. Median cold/repeated TTFT at 4096 is at least 2x.
- **H1.2 SGLang:** hit fraction at least 0.95 at every length. Cold/repeated TTFT at 4096 at least 3x.
- **H1.3 Ollama:** hit fraction near 0 at 256 and 1024 and near 0.5 at 4096 as in BL-0031. If the stock default context (262144) or stock batching moves any cell by more than 0.1 in hit fraction from BL-0031, that is reported as configuration sensitivity.
- **H1.4 stock vs BL-0031 settings:** per cell, the stock median TTFT (cold and repeated) is within 25% of BL-0031's, except where the engine's reported stock defaults differ (eager vs CUDA graphs). Cells outside 25% are listed with the default that explains them or are marked unexplained.

## 4. Run 2 protocol (daily use)

**What it is.** A scripted replay of how a developer uses a local coding assistant over the public Local Node repo: one repeated system prompt with a tool schema (about 2,450 tokens, shared by every request), four sessions (onboarding, "why zero hits", extending the kit, review), 22 user turns, and agent tool loops inside each turn. Tool results are real outputs computed from blobs of commit `e152661`. User turns, assistant text and edit acknowledgements are authored. **The file labels itself as a scripted replay and not a recording of a human session; it is never described as real user data.** It contains no private data, no secrets and no hostnames. `workload.jsonl` is reproducible with `build_workload.py` (sha256 recorded in `SHA256SUMS`).

**Determinism.** Seed 20261207. Pass p orders the sessions with `RNG(seed*10+p)`. 3 passes; 50 requests per pass, 150 per engine, 2,465 to 9,041 tokens, mean about 4,570. Prompts are rendered client-side with the model's chat template (`enable_thinking=False`) and sent as raw text to all engines, so every engine sees byte-identical prompts. The rendered hash `275cb2a8c06f094a20e8878d7493a985c2c42ba62397ddd2768369c136fd6571` (`RENDER_HASH`) is checked inside the run container before any request; a mismatch stops the run before any request.

**Each pass:** reset the cache; send the requests; at the midpoint a **330 s idle gap** (longer than Ollama's 5 min keep-alive and long enough to expose any idle eviction); end with a cold-control block: every 6th request is replayed with a unique salt at the front, so it must miss. The control gives the real TTFT cost of no reuse on the same prompt length.

**Oracle.** For each request, the longest common token prefix with any earlier request in the same pass, capped at n-1. This is the most any exact prefix cache could reuse. The chat template drops `<think>` blocks of earlier assistant turns, which breaks the prefix at turn boundaries; the oracle already accounts for it, so "capture of oracle" is fair across engines.

**Metrics (all promised ones, per engine):** TTFT p50 and p95 (nearest rank) per group; cached tokens, prompt tokens, hit fraction, **capture of oracle** (cached/oracle); by group (all; first in pass; after idle; turn start; within turn) and by prompt length bucket and by pass; error, not-run and control counts; finish reasons; token-count mismatches; median TTFT saved by reuse (control minus real). Memory used fraction is recorded per request. Output tokens and finish_reason are logged for every call.

### Run 2 hypotheses (predictions, not gates)

- **H2.1 capture:** overall capture of oracle is at least 0.9 for SGLang, at least 0.8 for vLLM, and Ollama is reported without a prediction (its one-slot cache is not expected to hold four interleaved sessions).
- **H2.2 cold start:** the first request of every pass (cold system prompt) has cached tokens near 0 for all engines.
- **H2.3 idle:** after the 330 s gap vLLM and SGLang keep their cache (capture on the first post-idle request is within 0.1 of turn-start capture). Ollama unloads after its 5 min keep-alive: `/api/ps` is empty after the gap and the post-idle request is a cold reload (cached about 0).
- **H2.4 within-turn:** inside an agent tool loop (step > 0) hit fraction is at least 0.8 for engines whose oracle capture is at least 0.9.
- **H2.5 savings:** median control/real TTFT is above 1.0 for every engine (reuse saves time on the same prompt).

### Run 2 invariants (violations are measurement bugs, root-caused before any result is reported)

- `cached_tokens <= oracle_tokens` on every measurable request (`cached_exceeds_oracle_count` is 0).
- Server-reported `prompt_tokens` equals the client's rendered token count (Ollama: `prompt_eval_count + cached` equals it). `token_count_mismatches` is empty.
- Every control has cached tokens at most 16 (the salt framing can share a few leading tokens) or is listed as an invalid control.
- Every reset has recorded evidence that it worked.

## 5. Failure handling (no imputation, nothing dropped)

- Every request becomes a row. A failed request is an `error` row with the raw error; an unreachable remainder is a `not_run` row with the reason. Nothing is scored as 0, filled in, copied from BL-0031 or removed.
- A cell with fewer valid pairs than planned prints "valid/recorded/planned" next to the number. A cell whose cache accounting is unmeasurable prints "not measurable".
- Five consecutive request errors stop that engine's run (recorded as such). The root cause comes from the engine's log and the raw error, then the case is re-run in a later slot or the item is `blocked` with the cause. A hypothesis is not a finding until `finish_reason` and the log confirm it.
- Re-runs are additional runs with their own directories. For the 11 Dec 2026 run, the two invalid attempts that came before the complete rerun are documented in `RESULTS.md`, section "Validity notes (read these with the numbers)", note 1; their files are not in `evidence/` because they produced no usable measurements (a permissions error writing the readiness file, then a stop at the memory watermark).

## 6. Machine safety (applies to the run, enforced by scripts)

- One heavy job at a time. Engines run in order vLLM, SGLang, Ollama.
- Memory: the launch is refused if used + the engine's envelope + the driver would pass 85% of 121.6 GiB (103.4 GiB). `guard.sh` samples every second and removes only containers labelled `pr-fu=1` on: ACPI zone at 85 C or above, GPU throttle bits other than 0x4, memory at 95% or above, or the sampler going blind for 45 s. It writes a `STOP` marker that every script respects.
- Never in 01:45-03:00 SGT; never starts without a hard-stop time (`DEADLINE_HHMM`); nothing is armed by this kit.
- No keys, no docker socket, no sudo, no published ports, no network for the servers or the driver.
- Public repository: the branch is local only. Nothing is pushed, posted or sent from this work without the repo owner's own OK.

## 7. Reporting rules

- Headline tables show stock rows first, labelled exactly as in section 1. Named configurations are separate rows labelled with their name and trigger.
- Run 1 is shown next to BL-0031 per cell, with the comparability breaks in section 8 printed above the table (`compare_bl0031.py` prints the banner).
- Hypotheses are reported hit or miss, with the numbers. A miss is a finding.
- The result write-up has a section titled "Gaps and how each was addressed" and the evaluation standard checklist.

## 8. Comparability breaks against BL-0031

| Break | Effect |
|---|---|
| Stock settings instead of the BL-0031 tuning (eager mode, explicit context and batch settings, keep-alive set) | Run 1 numbers are expected to differ; that is the purpose. |
| Memory envelope flags (section 1) | The cache pool size differs from stock; reported on every vLLM and SGLang row. |
| 10 repeats instead of 3 | Medians are more stable; p95 uses nearest rank over 10. |
| Failures are rows, not aborts | More cells may carry "invalid" counts than BL-0031 shows. |
| Ollama request drops `num_ctx`, `num_batch`, `keep_alive` | Server defaults apply; the default context is 262144 on this host. |
| Run 1 and Run 2 share one server instance per engine | Run 2 starts after a reset, so caches from run 1 do not carry over. |
| Host and thermal state | Planned on the BL-0031 host. If the slot moves to another host, the table says so next to every number. |

## 9. Gaps and how each was addressed (written before the run; updated in the result write-up)

| Gap | What is done about it |
|---|---|
| "Stock" is impossible on this host without breaking the memory cap | One memory-envelope setting per engine, disclosed in every label; the stock start-up log is read and stored so a reader can see what the engine chose. |
| The daily-use workload is scripted | It is labelled as a scripted replay with real tool outputs from the public repo; it is not presented as real user data. It exercises what a real session does to the cache: a long shared prefix, growing histories, tool loops, session switching, an idle gap. A live-session capture is out of scope and listed as a limit. |
| Prompts are rendered client-side and sent as raw text | Every engine gets identical bytes, which is what the oracle needs. It does not exercise each engine's own chat-template path or tool-call parser; listed as a limit. |
| Three passes, one seed | All passes run; the seed varies only the session order. No other seeds are claimed. |
| BL-0031 baseline came from tuned settings | Differences are shown per cell, never merged with the stock numbers. |
| Cache accounting differs by engine (hits counter, `cached_tokens`, `prompt_eval_cached_count`) | The source is recorded on every row; the comparison uses the oracle ratio, which is computed from tokens and not from any engine's definition of a block. |
| SGLang image is on the other host | Copied with `docker save | docker load` (no tar on disk) by digest, as in BL-0031; the image id is checked before launch. |
| Power and thermal state of the host is uncontrolled | ACPI and throttle samples are stored with the run; TTFT cells from a throttled sample would be flagged. |
| Ollama's single-slot cache may behave differently from the others | Reported as measured; no tuning to make it look better. |

## 10. evaluation standard pre-report checklist (to paste into the result Notes when the runs are finished)

```
Eval standard checklist (evaluation standard), <date SGT>:
[ ] Failures root-caused from raw errors and finish_reason logs; no imputation; failed cases fixed and re-run or item is blocked
[ ] All seeds and the full set were run; no one-seed or subset shortcut in the headline
[ ] System labelled exactly as configured; no default implied that was not run
[ ] Every promised metric was measured, or is visibly missing with a reason
[ ] Comparability breaks (resumes, hosts, volumes, configs) are disclosed next to the affected numbers
[ ] Stock-config baseline reported; any config change is a separate, named, proven configuration
[ ] Realistic daily-use scenario included (how a developer using a local coding assistant would use this)
[ ] Private data scrubbed of secrets and never published; synthetic data never passed off as real
[ ] Write-up has a section "Gaps and how each was addressed" covering every gap
[ ] Machine caps respected (85/95); no multi-hour nonstop run
[ ] If any of this goes public: the repo owner's own OK, and reproduction code on GitHub
```

## Amendments

- **14 Dec 2026 (publication note).** After the run, this folder was published to the public repository following the repo owner's review. The wording in section 6 ("Public repository: the branch is local only...") and in the checklist line "If any of this goes public: the repo owner's own OK, and reproduction code on GitHub" described the state before publication. The measurement plan, hypotheses and failure rules above are unchanged. The run itself is described in `RESULTS.md`.
