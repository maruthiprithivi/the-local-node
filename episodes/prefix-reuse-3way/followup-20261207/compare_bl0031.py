#!/usr/bin/env python3
"""Side-by-side: BL-0031 (tuned, n=3, 14 Nov 2026) vs this follow-up's stock arms. Prints the comparability breaks first."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "baseline-bl0031")
BREAKS = [
    "Repeats: BL-0031 n=3 (nearest-rank p95 = max); this run n=10.",
    "Config: BL-0031 was tuned (vLLM --enforce-eager, --enable-prefix-caching, --max-model-len 8192, --max-num-seqs 1, --max-num-batched-tokens 2048, "
    "--dtype bfloat16, --generation-config vllm; SGLang --disable-cuda-graph, --context-length 8192, --chunked-prefill-size 2048, --max-running-requests 1, "
    "--max-mamba-cache-size 5; Ollama num_ctx 8192, num_batch 2048, flash attention on, parallel 1). This run is stock except one memory-envelope flag per engine.",
    "Host load: same benchmark host and same images/weights, but BL-0031 ran on 14 Nov; background load on the host differs. "
    "Hit fractions are comparable as ratios of tokens; absolute TTFTs are only indicative across dates.",
    "Ollama: BL-0031 loaded with num_ctx 8192 and primed after reload; stock loads the VRAM-tiered default context (see stockcheck.json for the actual value).",
]


def load_base():
    out = {}
    for e in ("vllm", "sglang", "ollama"):
        out[e] = {r["prefix_tokens"]: r for r in json.load(open(os.path.join(BASE, e + "-summary.json")))}
    return out


def f(x, d=4):
    return "n/a" if x is None else "%.*f" % (d, x)


def main(argv):
    cur = json.load(open(argv[1]))
    base = load_base()
    L = ["Comparability breaks (read first):"] + ["- " + b for b in BREAKS] + [""]
    L += ["| arm | prefix | hit fraction: BL-0031 tuned | stock | cold TTFT p50 (s): tuned | stock | repeated TTFT p50 (s): tuned | stock | cold/repeated: tuned | stock |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for s in cur:
        e = s["engine"].split("-")[0]
        for c in s["cells"]:
            b = base[e][c["prefix_tokens"]]
            r1 = "%.2fx" % b["ratio_of_median_cold_to_repeated"]
            r2 = "n/a" if c["ratio_of_median_cold_to_repeated"] is None else "%.2fx" % c["ratio_of_median_cold_to_repeated"]
            L.append("| %s | %d | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                s["engine"], c["prefix_tokens"], f(b["repeated_token_hit_fraction"]), f(c["repeated_token_hit_fraction"]),
                f(b["cold_ttft_p50_s"]), f(c["cold_ttft_p50_s"]), f(b["repeated_ttft_p50_s"]), f(c["repeated_ttft_p50_s"]), r1, r2))
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv)
