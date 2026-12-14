Comparability breaks (read first):
- Repeats: BL-0031 n=3 (nearest-rank p95 = max); this run n=10.
- Config: BL-0031 was tuned (vLLM --enforce-eager, --enable-prefix-caching, --max-model-len 8192, --max-num-seqs 1, --max-num-batched-tokens 2048, --dtype bfloat16, --generation-config vllm; SGLang --disable-cuda-graph, --context-length 8192, --chunked-prefill-size 2048, --max-running-requests 1, --max-mamba-cache-size 5; Ollama num_ctx 8192, num_batch 2048, flash attention on, parallel 1). This run is stock except one memory-envelope flag per engine.
- Host load: same benchmark host and same images/weights, but BL-0031 ran on 14 Nov; background load on the host differs. Hit fractions are comparable as ratios of tokens; absolute TTFTs are only indicative across dates.
- Ollama: BL-0031 loaded with num_ctx 8192 and primed after reload; stock loads the VRAM-tiered default context (see stockcheck.json for the actual value).

| arm | prefix | hit fraction: BL-0031 tuned | stock | cold TTFT p50 (s): tuned | stock | repeated TTFT p50 (s): tuned | stock | cold/repeated: tuned | stock |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| vllm | 256 | 0.0000 | 0.0000 | 0.0846 | 0.0682 | 0.0789 | 0.0677 | 1.07x | 1.01x |
| vllm | 1024 | 0.5121 | 0.5121 | 0.1963 | 0.1678 | 0.1059 | 0.0884 | 1.85x | 1.90x |
| vllm | 4096 | 0.9008 | 0.9008 | 0.6911 | 0.5744 | 0.1069 | 0.0885 | 6.46x | 6.49x |
| sglang | 256 | 0.9734 | 0.9734 | 0.0809 | 0.0719 | 0.0616 | 0.0530 | 1.31x | 1.36x |
| sglang | 1024 | 0.9932 | 0.9932 | 0.2087 | 0.1754 | 0.0669 | 0.0541 | 3.12x | 3.24x |
| sglang | 4096 | 0.9983 | 0.9983 | 0.6245 | 0.6496 | 0.0639 | 0.0581 | 9.78x | 11.18x |
| ollama | 256 | 0.0000 | 0.0000 | 0.1384 | 0.1361 | 0.1186 | 0.1140 | 1.17x | 1.19x |
| ollama | 1024 | 0.0000 | 0.5034 | 0.2781 | 0.3182 | 0.2541 | 0.1604 | 1.09x | 1.98x |
| ollama | 4096 | 0.5009 | 0.8752 | 0.9649 | 0.9037 | 0.4832 | 0.1698 | 2.00x | 5.32x |
