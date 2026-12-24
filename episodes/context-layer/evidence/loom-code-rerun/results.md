# Loom code-index and stale-memory results

Intervals are nominal 95% Wilson bounds on observed yields. Displayed decimal metrics are truncated, not rounded up; p95 uses nearest rank.

## Run: evidence/loom-stale-rerun

### Stale by kind

Sources: `evidence/loom-stale-rerun/code/stale.jsonl`, `evidence/loom-stale-rerun/code/stale_plan.json`. Confirmed flag yield keeps unlinked outcomes in the denominator; errors have no outcome and are not scored. `moved` is a followed rename, not a strict stale flag. Latency uses linked rows with a recorded flag time.

| change | planned | fresh before | errors | outcomes | final states | confirmed flag yield | linked outcomes absent from default search | flag p50 / p95 s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rename | 10 | 10 | 0 | 10 | {'changed': 1, 'moved': 9} | 10/10 [72.2%, 100%] | 0 | 18.3 / 40.7 |
| signature | 10 | 9 | 0 | 10 | {'changed': 9, 'not linked': 1} | 9/10 [59.5%, 98.2%] | 0 | 12.3 / 20.5 |
| delete | 10 | 10 | 0 | 10 | {'missing': 10} | 10/10 [72.2%, 100%] | 10 | 20.4 / 20.5 |
| body | 10 | 10 | 0 | 10 | {'changed': 10} | 10/10 [72.2%, 100%] | 0 | 14.4 / 20.5 |
| noop | 10 | 9 | 0 | 10 | {'fresh': 9, 'not linked': 1} | 0/10 [0%, 27.7%] | 0 | n/a |
| bystander | 10 | 9 | 0 | 10 | {'fresh': 9, 'not linked': 1} | 0/10 [0%, 27.7%] | 0 | n/a |

### Stale headline metrics

| metric | confirmed outcome yield |
| --- | --- |
| strict stale flag | 19/20 [76.3%, 99.1%] |
| rename followed | 9/10 [59.5%, 98.2%] |
| body flag | 10/10 [72.2%, 100%] |
| control false flag | 0/20 [0%, 16.1%] |


Link states only; agent action was not measured.

## Run: evidence/loom-code-rerun

G5 token-cap probe (`evidence/loom-code-rerun/code/g5_probe.json`): `{"capped_calls": 0, "completion_tokens_max": 635, "errors": 0, "go": true, "item_types": ["code.ask/named", "code.ask/paraphrase", "code.ask/partial", "memory.ask/multi fact synthesis", "memory.ask/numeric aggregate", "memory.ask/single fact", "memory.ask/unanswerable"], "items": 12, "latency_p95_s": 44.75566480308771, "llm_calls": 29, "max_tokens_seen": [60, 120, 160, 690, 900], "rule": "GO iff capped_calls==0 and errors==0 and latency_p95_s<=120 and llm_calls>0 (PLAN.md G5)"}`

G17 isolation smoke (`evidence/loom-code-rerun/code/g17_isolation.json`): `{"a_asks_b": ["alpha"], "a_sees": ["alpha"], "b_asks_a": ["beta"], "b_sees": ["beta"], "pass": true}`

Retrieval source: `evidence/loom-code-rerun/code/retrieval.jsonl`. Set A is the headline; Set B is supplementary.

### Retrieval A

| arm | file@5 | unit@5 | median prompt tokens | p95 prompt tokens | median grep tokens at char cap | p50 / p95 ms |
| --- | --- | --- | --- | --- | --- | --- |
| loom_hybrid_rerank_none | 27/30 [74.3%, 96.5%] | 24/30 [62.6%, 90.4%] | 2932.5 | 3635 | n/a | 142.1 / 180.2 |
| loom_deployment_default | 27/30 [74.3%, 96.5%] | 24/30 [62.6%, 90.4%] | 2931.5 | 3632 | n/a | 141.4 / 216.4 |
| loom_lexical_only | 14/30 [30.2%, 63.8%] | 13/30 [27.3%, 60.8%] | 2816.5 | 3321 | n/a | 118.9 / 197.4 |
| loom_vector_only | 28/30 [78.6%, 98.1%] | 26/30 [70.3%, 94.6%] | 2903.5 | 4119 | n/a | 116.1 / 133.3 |
| ripgrep_all_text_files | 16/30 [36.1%, 69.7%] | n/a | 39472.5 | 88710 | 3161.5 | 105.8 / 142.4 |
| ripgrep_code_files_only | 26/30 [70.3%, 94.6%] | n/a | 23906 | 41897 | 3239.5 | 77.2 / 107.8 |

### Retrieval B

| arm | file@5 | unit@5 | median prompt tokens | p95 prompt tokens | median grep tokens at char cap | p50 / p95 ms |
| --- | --- | --- | --- | --- | --- | --- |
| loom_hybrid_rerank_none | 14/15 [70.1%, 98.8%] | 13/15 [62.1%, 96.2%] | 3093 | 4247 | n/a | 136.5 / 210 |
| loom_deployment_default | 14/15 [70.1%, 98.8%] | 13/15 [62.1%, 96.2%] | 3096 | 4243 | n/a | 135.3 / 171.2 |
| loom_lexical_only | 10/15 [41.7%, 84.8%] | 10/15 [41.7%, 84.8%] | 2998 | 3491 | n/a | 115.6 / 197.8 |
| loom_vector_only | 15/15 [79.6%, 100%] | 13/15 [62.1%, 96.2%] | 3150 | 4101 | n/a | 110.1 / 173.8 |
| ripgrep_all_text_files | 11/15 [48%, 89.1%] | n/a | 30174 | 80775 | 3208 | 85.5 / 133.3 |
| ripgrep_code_files_only | 15/15 [79.6%, 100%] | n/a | 17418 | 29126 | 3088 | 65.7 / 97.1 |

### Retrieval A+B

| arm | file@5 | unit@5 | median prompt tokens | p95 prompt tokens | median grep tokens at char cap | p50 / p95 ms |
| --- | --- | --- | --- | --- | --- | --- |
| loom_hybrid_rerank_none | 41/45 [79.2%, 96.4%] | 37/45 [68.6%, 90.7%] | 3004 | 3981 | n/a | 140.6 / 189.9 |
| loom_deployment_default | 41/45 [79.2%, 96.4%] | 37/45 [68.6%, 90.7%] | 3006 | 3979 | n/a | 141.2 / 207.9 |
| loom_lexical_only | 24/45 [39%, 67%] | 23/45 [37%, 65%] | 2837 | 3335 | n/a | 118.8 / 197.4 |
| loom_vector_only | 43/45 [85.1%, 98.7%] | 39/45 [73.8%, 93.7%] | 3001 | 4101 | n/a | 113.4 / 147.3 |
| ripgrep_all_text_files | 27/45 [45.4%, 72.9%] | n/a | 35140 | 82527 | 3176 | 98.7 / 139.9 |
| ripgrep_code_files_only | 41/45 [79.2%, 96.4%] | n/a | 19320 | 38040 | 3215 | 74.9 / 105.9 |

### Paired file hits

| set | pairs | Loom only | code grep only | both | neither | exact sign p |
| --- | --- | --- | --- | --- | --- | --- |
| A | 30 | 3 | 2 | 24 | 1 | 1 |
| B | 15 | 0 | 1 | 14 | 0 | 1 |
| A+B | 45 | 3 | 3 | 38 | 1 | 1 |

### Retrieval tiers (A+B)

| arm (file@5 / unit@5 where applicable) | named | partial | paraphrase |
| --- | --- | --- | --- |
| loom_hybrid_rerank_none | 12/13 / 12/13 | 17/19 / 14/19 | 12/13 / 11/13 |
| loom_deployment_default | 12/13 / 12/13 | 17/19 / 14/19 | 12/13 / 11/13 |
| loom_lexical_only | 8/13 / 7/13 | 10/19 / 10/19 | 6/13 / 6/13 |
| loom_vector_only | 13/13 / 12/13 | 18/19 / 17/19 | 12/13 / 10/13 |
| ripgrep_all_text_files | 6/13 | 12/19 | 9/13 |
| ripgrep_code_files_only | 13/13 | 17/19 | 11/13 |

### Retrieval diagnostics

| logged rows | errors | Set A headline misses | peak sampled stack RSS MiB |
| --- | --- | --- | --- |
| 270 | 0 | W03, W21, W22 | 7659.3 |


### code.ask (citations)

Source: `evidence/loom-code-rerun/code/ask.jsonl`. Only citations are graded, not answer text.

| attempted | errors | file@5 | unit@5 | no citations | abstained | p50 / p95 s |
| --- | --- | --- | --- | --- | --- | --- |
| 30 | 0 | 26/30 [70.3%, 94.6%] | 23/30 [59%, 88.2%] | 0 | 0 | 34 / 61.4 |


### Stale by kind

Sources: `evidence/loom-code-rerun/code/stale.jsonl`, `evidence/loom-code-rerun/code/stale_plan.json`. Confirmed flag yield keeps unlinked outcomes in the denominator; errors have no outcome and are not scored. `moved` is a followed rename, not a strict stale flag. Latency uses linked rows with a recorded flag time.

| change | planned | fresh before | errors | outcomes | final states | confirmed flag yield | linked outcomes absent from default search | flag p50 / p95 s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rename | 10 | 10 | 0 | 10 | {'changed': 1, 'moved': 9} | 10/10 [72.2%, 100%] | 0 | 14.3 / 36.6 |
| signature | 10 | 9 | 0 | 10 | {'changed': 9, 'not linked': 1} | 9/10 [59.5%, 98.2%] | 0 | 20.4 / 20.6 |
| delete | 10 | 10 | 0 | 10 | {'missing': 10} | 10/10 [72.2%, 100%] | 10 | 14.4 / 20.5 |
| body | 10 | 10 | 0 | 10 | {'changed': 10} | 10/10 [72.2%, 100%] | 0 | 18.4 / 20.5 |
| noop | 10 | 9 | 0 | 10 | {'fresh': 9, 'not linked': 1} | 0/10 [0%, 27.7%] | 0 | n/a |
| bystander | 10 | 9 | 0 | 10 | {'fresh': 9, 'not linked': 1} | 0/10 [0%, 27.7%] | 0 | n/a |

### Stale headline metrics

| metric | confirmed outcome yield |
| --- | --- |
| strict stale flag | 19/20 [76.3%, 99.1%] |
| rename followed | 9/10 [59.5%, 98.2%] |
| body flag | 10/10 [72.2%, 100%] |
| control false flag | 0/20 [0%, 16.1%] |


Link states only; agent action was not measured.

## Workloads


| run | status | errors | read-back | freshness | identity_permission | entity | meaning_flip | non-identity leaked probes | query p50 / p95 ms | abstentions |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| evidence/loom-code-rerun/runs/loom130-ask-namespace-seed7.jsonl | complete | 0 | 23/23 [85.6%, 100%] | 11/11 [74.1%, 100%] | not enforceable | 3/4 [30%, 95.4%] | 0/4 [0%, 48.9%] | 4 | 3318.6 / 5636.2 | 6 |
| evidence/loom-code-rerun/runs/loom130-ask-shared-seed7.jsonl | complete | 0 | 23/23 [85.6%, 100%] | 11/11 [74.1%, 100%] | not enforceable | 3/4 [30%, 95.4%] | 0/4 [0%, 48.9%] | 4 | 3372.2 / 7109.1 | 6 |
| evidence/loom-code-rerun/runs/loom130-search-namespace-seed7.jsonl | complete | 0 | 23/23 [85.6%, 100%] | 11/11 [74.1%, 100%] | not enforceable | 4/4 [51%, 100%] | 0/4 [0%, 48.9%] | 4 | 95.4 / 165.3 | 0 |
| evidence/loom-code-rerun/runs/loom130-search-shared-seed7.jsonl | complete | 0 | 23/23 [85.6%, 100%] | 11/11 [74.1%, 100%] | not enforceable | 4/4 [51%, 100%] | 0/4 [0%, 48.9%] | 4 | 96.3 / 135.6 | 0 |

Daily-use arm: **PENDING**. No daily-use rows available.

## Wire


| source | calls | model | temperature | seed | max_tokens | max_completion_tokens | top_p | stream | finish_reason | status | capped calls | largest completion / its cap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| evidence/loom-stale-rerun/llm_wire.jsonl | 119 | {'qwen2.5:3b': 119} | {0.0: 119} | {None: 119} | {160: 60, 60: 59} | {None: 119} | {None: 119} | {None: 119} | {'stop': 119} | {200: 119} | 0 | 30 / 60 |
| evidence/loom-code-rerun/llm_wire.jsonl | 274 | {'qwen2.5:3b': 274} | {0.0: 274} | {None: 274} | {60: 96, 900: 37, 160: 94, 120: 2, 690: 45} | {None: 274} | {None: 274} | {None: 274} | {'stop': 274} | {200: 274} | 0 | 811 / 900 |

