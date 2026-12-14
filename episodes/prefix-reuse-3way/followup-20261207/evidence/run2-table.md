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
