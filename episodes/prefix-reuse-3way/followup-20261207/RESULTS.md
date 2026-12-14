# Follow-up: stock defaults and a day of coding-assistant turns (run 11 Dec 2026)

> **Use at your own risk.** This kit is provided "as is", with no warranty of any kind. Run it only on your own hardware, at your own risk and discretion. The results come from one setup (one host, one model, one seed) and may not transfer to yours.

This folder holds the **kit as it was run** and the **raw results** of the follow-up to the 14 Nov 2026 three-way prefix-reuse run in the parent folder. Same model (Qwen3.5-4B, BF16; vLLM and SGLang load the same Hugging Face tree, Ollama a BF16 GGUF converted from it), same single NVIDIA GB10 (Linux ARM64) workstation, seed 20261207. The pre-registration is in `PREREG.md`; the amendment that was applied before the run is in `AMENDMENT-20261211.md`.

- **Run 1** is the November prefix probe on stock settings, 10 repeats per prefix length (256 / 1024 / 4096 tokens) instead of 3.
- **Run 2** is a scripted replay of a coding assistant in this public repo: 150 requests per engine, 3 passes, a 330-second idle gap in each pass, plus 27 unique-prefix cold controls per engine.
- Run window: 11 Dec 2026, 10:28 to 12:16 (UTC+8). All three engines finished with exit code 0, all 9 passes ended without abort, 0 error rows, 27 of 27 cold controls valid per engine.

## Where the numbers are

| file | what it is |
|---|---|
| `evidence/run1-table.md`, `evidence/run2-table.md` | the headline tables, unchanged from the run |
| `evidence/run1-vs-bl0031.md` | run 1 next to the November tuned run ("BL-0031" is the 14 Nov 2026 run in the parent folder, summaries in `baseline-bl0031/`) |
| `evidence/{vllm,sglang,ollama}/run1.jsonl`, `run2.jsonl` | raw per-request rows |
| `evidence/{vllm,sglang,ollama}/stockcheck.json`, `status.txt` | the stock-configuration check and the per-engine run status |
| `evidence/run1-summary.json`, `evidence/run2-summary.json` | analyzer output |
| `evidence/run_all-summary.txt` | exit codes of the three arms |
| `evidence/kit-SHA256SUMS` | the kit checksum file **as it was when the run started** (see SCRUB-NOTES.md) |

The folder is called `evidence/` because the repository-wide ignore rules skip any `results/` directory. The per-sample temperature and memory guard log is not included (752 samples; maximum host memory 85%, maximum 83 C, no throttling and no guard trip). Server logs are not included: they are large, nothing here cites them, and they carry host details.

## Run 1 (p50 time to first token; hit = cached share of prompt tokens on the repeated request)

| engine | prefix | valid/recorded/planned pairs | cold TTFT p50 (s) | repeated TTFT p50 (s) | repeated hit fraction | cold/repeated | reuse shown |
|---|---:|---|---:|---:|---:|---:|---|
| vllm | 256 | 10/10/10 | 0.0682 | 0.0677 | 0.0000 | 1.01x | no |
| vllm | 1024 | 10/10/10 | 0.1678 | 0.0884 | 0.5121 | 1.90x | yes |
| vllm | 4096 | 10/10/10 | 0.5744 | 0.0885 | 0.9008 | 6.49x | yes |
| sglang | 256 | 10/10/10 | 0.0719 | 0.0530 | 0.9734 | 1.36x | yes |
| sglang | 1024 | 10/10/10 | 0.1754 | 0.0541 | 0.9932 | 3.24x | yes |
| sglang | 4096 | 10/10/10 | 0.6496 | 0.0581 | 0.9983 | 11.18x | yes |
| ollama | 256 | 10/10/10 | 0.1361 | 0.1140 | 0.0000 | 1.19x | no |
| ollama | 1024 | 10/10/10 | 0.3182 | 0.1604 | 0.5034 | 1.98x | yes |
| ollama | 4096 | 10/10/10 | 0.9037 | 0.1698 | 0.8752 | 5.32x | yes |

## Run 2

| engine | group | n | TTFT p50 (s) | TTFT p95 (s, nearest rank) | cached/prompt tokens | capture of oracle | cached > oracle |
|---|---|---:|---:|---:|---:|---:|---:|
| vllm | all | 150 | 0.176 | 0.359 | 0.811 | 0.931 | 0 |
| vllm | first_in_pass (cold system prompt) | 3 | 0.359 | 0.362 | 0.000 | n/a | 0 |
| vllm | after_idle (first request after the idle gap) | 3 | 0.162 | 0.222 | 0.736 | 0.914 | 0 |
| vllm | turn_start (step 0, not first/after idle) | 60 | 0.189 | 0.321 | 0.792 | 0.930 | 0 |
| vllm | within_turn (step>0, final or tool step) | 84 | 0.162 | 0.312 | 0.841 | 0.933 | 0 |
| sglang | all | 150 | 0.179 | 0.671 | 0.733 | 0.841 | 0 |
| sglang | first_in_pass (cold system prompt) | 3 | 0.374 | 0.383 | 0.000 | n/a | 0 |
| sglang | after_idle (first request after the idle gap) | 3 | 0.144 | 0.254 | 0.714 | 0.886 | 0 |
| sglang | turn_start (step 0, not first/after idle) | 60 | 0.253 | 0.773 | 0.597 | 0.701 | 0 |
| sglang | within_turn (step>0, final or tool step) | 84 | 0.130 | 0.410 | 0.840 | 0.931 | 0 |
| ollama | all | 150 | 0.227 | 2.281 | 0.742 | 0.852 | 0 |
| ollama | first_in_pass (cold system prompt) | 3 | 0.559 | 0.563 | 0.000 | n/a | 0 |
| ollama | after_idle (first request after the idle gap) | 3 | 34.519 | 34.584 | 0.000 | 0.000 | 0 |
| ollama | turn_start (step 0, not first/after idle) | 60 | 0.341 | 1.556 | 0.561 | 0.658 | 0 |
| ollama | within_turn (step>0, final or tool step) | 84 | 0.130 | 0.445 | 0.902 | 0.999 | 0 |

| engine | ok rows | error rows | not run | cold controls valid/recorded | median TTFT saved by reuse (s) | median control/real TTFT |
|---|---:|---:|---:|---|---:|---:|
| vllm | 150 | 0 | 0 | 27/27 | 0.466 | 3.44 |
| sglang | 150 | 0 | 0 | 27/27 | 0.371 | 3.64 |
| ollama | 150 | 0 | 0 | 27/27 | 0.647 | 3.84 |

## Validity notes (read these with the numbers)

1. **Invalid first attempts are not results.** The first pass on 11 Dec (08:18 to 08:26) failed on all three engines: the driver container could not write `ready.json` into the results directory (a permissions problem), so every arm ended as SERVER_NOT_READY. A vLLM-only retry (08:28 to 08:33) then stopped at the kit's 85% host-memory watermark. Neither attempt produced usable measurements and neither is published or scored. The numbers here are from the complete rerun that followed.
2. **Deviation: the memory cap.** The rerun used `MEM_CAP=0.95`. The amended `launch/common.sh` forwards `MEM_CAP` into the driver container when it is set on the host (unset: nothing forwarded, default 0.85 unchanged). vLLM ran at 85.4 to 85.5% host memory, above the old 85% gate, so the old gate would have refused it again. The cap is a safety rail on the host, not an engine setting, and it does not change what the engines were asked to do.
3. **"Stock" means stock except one memory-envelope flag.** vLLM and SGLang each got one memory flag (vLLM `--gpu-memory-utilization 0.25`, SGLang a memory-fraction flag); Ollama ran fully stock. See `PREREG.md` for the pre-registered deviations.
4. **stockcheck.json says stock=false for vLLM and SGLang because of a checker bug, not a configuration change.** The checker's allowlist did not include environment variables baked into the images (vLLM: `VLLM_BASE_DIR`, `VLLM_WSL2_ENABLE_PIN_MEMORY`; SGLang: `SGLANG_BUILD_*`, `SGLANG_IMAGE_TAG`, `SGLANG_RUST_BUILD_MODE`). They are in the images' own `Config.Env`, none was passed on the command line, and no disallowed flag was found. Ollama's check says stock=true.
5. **Comparability with the November run.** Stock versus tuned settings, 10 repeats versus 3, Ollama default context 262144 versus 8192, a scripted replay workload (real tool outputs from this repo, authored user turns, not a recording of a person), one host, one seed, one model. Hit fractions compare as token ratios; absolute times across dates are only indicative.
6. **Ollama after an idle gap.** The first request after the 330-second pause took 34.5, 34.6 and 33.3 s with 0 cached tokens (stock keep-alive is 5 minutes, so the model was reloaded); vLLM and SGLang answered after the gap in 0.12 to 0.25 s.

## Checking the files

```
cd followup-20261207
sha256sum -c SHA256SUMS            # the kit as published (see SCRUB-NOTES.md)
python3 -m unittest tests.test_pipeline tests.test_stockcheck tests.test_guard tests.test_ladder tests.test_orchestration   # offline, 47 tests (2 skipped), no GPU
```
