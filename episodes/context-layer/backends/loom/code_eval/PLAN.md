# BL-0211 Loom Build 1: what is measured, fixed before any run (30 Nov 2026)

Stack: Loom v1.3.0 (tag commit 47b479dc), bundled ClickHouse OSS, the image's local embedder (bge-small, 384-d), LLM provider `local`
(llama.cpp CPU, Qwen2.5-3B-Instruct Q4_K_M, the model Loom's docs name), all inside the bwrap sandbox on one Linux host (no network after the
pinned fetch). Corpus: the public the-local-node repo at e152661 (nothing private). A local Qwen3.8 model drafted helper code;
it was reviewed and tested by hand.

## Arm 1: code.search where-is (30 questions, `questions.jsonl`)
- Gold = one function (file + line range) in the pinned checkout, written by hand before any run; `build_questions.py` verifies each gold
  exists exactly once. Difficulty tier is mechanical: `named` (>=2 question words also in the function or file name), `partial` (1),
  `paraphrase` (0). Reported per tier, never only the average.
- Hit: file@5 = gold file among the top 5 results; unit@5 = a top-5 unit overlaps the gold line range in the gold file.
- Loom arms, labelled exactly: `code.search hybrid, rerank none, expand false, top_k 5` (headline); `legs=lexical` and `legs=vector`
  as ablations (no LLM call in any of them). `code.ask` (LLM synthesis on the 3B CPU model) is a separate, smaller arm and scored by its citations.
- Baseline, labelled exactly: ripgrep `rg -i -F` over tracked files; terms = question words minus function words; files rank by
  (distinct terms matched, hits, path); top 5; context = matching lines +-2. Two variants: `all text files` and `code files only`
  (.py .sh .js .ts .mjs). Pre-run check on the pinned checkout (no Loom involved): all text 16/30, code only 26/30 file@5, so the
  baseline is strong and the story is not "grep fails".
- Tokens: `tokens_returned` from Loom vs chars/4 of the baseline context (same estimator Loom uses); baseline reported uncapped and capped at 10,000 chars.
- Latency p50/p95 per call, from the harness clock; RAM of the stack from /proc RSS of ClickHouse, llama-server and Loom (and the sandbox cgroup if readable).

## Arm 2: stale-memory harness (50 memories, 5 kinds of change, `change_harness.py`)
- 50 distinct top-level Python functions (unique name >= 6 chars, plain parameters, at most 2 per file) picked deterministically by seed;
  the 30 where-is gold functions are excluded. One memory per function in the repo's code namespace: "we chose `fn` because ...".
- Changes, one commit each: 10 rename, 10 signature change (`strict_mode=False` added), 10 delete; controls: 10 formatting-only edits
  (must stay `fresh`) and 10 bystander edits (a different function in the same file; the memory must stay `fresh`).
- Precondition: every memory must read `fresh` before its commit. One that never links is reported as `not linked` and counted in the
  denominator, never dropped.
- Outcome per memory = Loom's own link state after the commit is indexed (`fresh`, `moved`, `changed`, `unresolved`, `missing`), read by `memory.get`
  and `code.symbol` lessons. Stale-flag rate = share of delete + signature changes whose state is not `fresh`; rename is reported as followed
  (`moved`) or not; false-flag rate = share of the 20 controls that left `fresh`. Time from push to state change is logged.
- Honest limit: this checks Loom's link states, not whether an agent then acts on the flag.

## Arm 3: JML rerun on v1.3.0 with memory.ask scored
Same harness, seeds and workloads as the BL-0129 smoke and the pgvector re-audit; `memory.search` (retrieval) and `memory.ask` (LLM answer path)
both scored, with the answer text mapped to facts by exact fact-string containment (labelled; no LLM judge). identity_permission stays "not enforceable in
single-user mode" and is reported as such.

## Rules that apply
No imputed data; error rows kept and root-caused; every seed and the full set; stock Loom defaults except those named above; G5 token-cap probe on
`code.ask` / `memory.ask` before the scored run; G17 isolation smoke (namespace per arm); G19 construction test against the real pinned image;
G26 no box job over about 10 minutes and no live model call on the development box (runs on the test host); 85/95 load caps; nothing pushed.

## Addendum, 30 Nov 10:35 SGT (merge of the parallel pull-run code; still before any scored run)

**One client, one question set.** `ctxlayer/loom_code.py` (the pull run's client, tokenizer, link-state, RAM helpers) is the only Loom client. The pull run's own
ripgrep ranking, change plan and `code_questions.json` were removed; the driver `ctxlayer/loom_code_run.py` now uses `code_eval/` for all three.
Questions: set A = the 30 hand-written W01-W30 (fixed 09:37, before any run). Set B = entries of the pull run's `code_questions.json` folded in only
where the gold is a function defined **exactly once in the whole checkout at e152661** and not already in A: 15 kept (W31-W45), 15 dropped with reasons
(`questions_dropped.json`: 11 same gold as A, 1 `score` defined 3 times, 1 `make` defined 2 times, 2 class-level gold). All A gold also passes the whole-checkout
uniqueness check. Headline = A (n=30); B and A+B (n=45) are reported next to it. Tiers are recomputed mechanically for every question.

**Retrieval arms (file@5 and unit@5; unit = same file and a top-5 unit whose lines overlap the gold function).** Loom `code.search`: `loom_hybrid_rerank_none`
(headline), `loom_lexical_only`, `loom_vector_only`, `loom_deployment_default` (shipped defaults, labelled). Baselines: `ripgrep_all_text_files`, `ripgrep_code_files_only`
(unit@5 is not defined for ripgrep: it returns files). Tokens: the same tokenizer for every arm (the sandbox llama-server's tokenizer; chars/4 only if it is down,
and the summary says which). `code.ask`: separate arm on set A, scored on its citations (never on answer text), error rows kept visible.

**Stale-memory arm, 60 memories.** 10 each of: rename, signature, delete, body (positive control: real edit of the target), noop (comment / blank line only),
bystander (another function in the same file changes). Expected `flagged` for the first four, `fresh` for the last two. Targets exclude every where-is gold function; picked
deterministically (sha256 of seed|path|name, at most 2 per file), the whole plan dry-run on a scratch copy so an edit that cannot apply is replaced before the run, and
those replacements are recorded. `not linked` before the change stays in the denominator. Headline numbers: stale-flag rate for delete+signature (strict), rename reported as
`moved` = followed, body flag rate, false-flag rate on noop+bystander, time-to-flag.

**G5 token-cap probe, rule fixed now.** 12 items covering every LLM item type in this run: code.ask x named(3)/partial(3)/paraphrase(2), memory.ask x single fact /
multi-fact synthesis / numeric aggregate / unanswerable. Read from the on-wire tap: **GO iff no completion hit its `max_tokens` (or finish_reason=length), 0 errors on 12/12 items,
and item p95 latency <= 120 s.** NO-GO = the run stops before the long phases and the cause is fixed first (the cap is Loom's own; a lift would be recorded as a deviation).
**G17**: two namespaces, one item each; each must find only its own item. Identity permission is not enforceable in single-user mode and is reported as that.
**Compute**: whole stack pinned with `taskset -c 0-15` (LOOM_CPUSET) until BL-0148 leaves cores 24-27 at 15:00; llama 8 threads; caps 85/95 by watchdog.

## Addendum 2, 30 Nov 11:40 SGT (after the first official run failed at plan time; no stale outcome had been seen)

The first official run (11:07) stopped in the stale phase before touching anything: with at most 2 targets per file the pool (133 candidates in 37 files, after
excluding the 45 where-is gold functions) cannot fill 10 x 6 kinds (RuntimeError "not enough applicable targets", 7 slots short). Root cause is the pool, not Loom.
Fix, decided before any stale result exists: `per_path` 2 -> 3 (dry run: 60 targets found, 2 candidates replaced because their edit would not apply). The stale arm runs
on its own fresh stack from the same pinned fetch (`backends/loom/stale_inner.sh`, evidence dir official-stale); the first run's other phases (index, G17, G5, unit+real,
retrieval, code.ask, synthetic JML) stand and its failed stale attempt is kept in its evidence as a recorded failure.

## Addendum 3, 7 Dec 08:05 SGT (two error rows in the official stale rerun, root-caused; both were instrumentation/plan defects, not Loom behaviour)

The 30 Nov stale rerun (evidence/loom-stale, 60 rows) has 2 error rows, which EVAL-STANDARD forbids scoring or dropping. Causes: (1) noop `sb_delete`: a ONE-LINE def (`def sb_delete(name): ...`), the comment edit landed outside the function span and the "caught up" probe never saw it; (2) delete `render` in `evidence/pgvector/media/cast2mp4.py`: a file Loom's default rules exclude from the index (75 files excluded), so the symbol never existed in the index and a delete is unobservable. Also seen: two rename targets (`latest`, `record`) never linked (state `none`: a plain-word name that is not unique in Loom's symbol index): that is a Loom behaviour and stays in the denominator as `not linked`; and `flag_s` was recorded for them although `none` is not a flag (report now counts time-to-flag for linked memories only).
Fixes before the re-run: candidates exclude one-line defs; the runner only plans targets that `code.symbol` finds in the index at that path; per_path starts at 3 and widens only if the pool is short (value recorded as `per_path_used`); `none` is never a flag. The 30 Nov stale evidence stays as the first stale attempt; the full 60-memory stale arm is re-run on a fresh stack and its numbers replace it as the headline (both reported).
