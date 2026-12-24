"""30 hand-written "where is ..." questions over the public the-local-node repo at the pinned commit (BL-0211).

Written by reading the code, BEFORE any Loom or ripgrep run. Gold = one definition (file + function name).
Questions describe what the code does; they avoid naming the function. build_questions.py checks every gold exists exactly
once at the pinned commit and computes a mechanical difficulty tier (how many question words also appear in the gold's
identifier or path), so difficulty is not a judgement call made after seeing results."""
QUESTIONS = [
 ("episodes/01-kv-cache/kv_cache.py", "kv_bytes", "Where do we work out the total bytes of KV cache for a number of chats that each hold a given number of tokens?"),
 ("episodes/01-kv-cache/kv_cache.py", "attention_layout", "Which function finds the trunk layers that store a growing chat KV cache in hybrid models?"),
 ("episodes/01-kv-cache/kv_cache.py", "read_gguf_metadata", "Where is the header of a model file read without pulling the tensor data off disk?"),
 ("episodes/01-kv-cache/kv_cache.py", "layer_count_line", "Which function prints the note that hybrid models keep a KV cache on only some blocks?"),
 ("episodes/01-kv-cache/measure_kv.py", "bytes_for_kv_type", "Where is the OLLAMA_KV_CACHE_TYPE setting mapped onto a byte width for the formula?"),
 ("episodes/01-kv-cache/measure_kv.py", "spawned_by_ollama", "Which function walks parent process ids to check that a process descends from an Ollama server or runner?"),
 ("episodes/01-kv-cache/measure_kv.py", "parse_nvidia_smi", "Where do we add up the GPU memory in use from nvidia-smi csv output?"),
 ("episodes/01-kv-cache/measure_kv.py", "unload_other_models", "Where do we ask the model server to drop every resident model except the one being swept?"),
 ("episodes/01-kv-cache/measure_kv.py", "output_paths", "Where are the json and csv result file names built, avoiding the suffix replacement problem with dotted run names?"),
 ("episodes/01-kv-cache/measure_kv.py", "select_model_runners", "Where do we pick the runner process that is serving the model under test?"),
 ("episodes/02-super-agent/forge/forge_admin.py", "mark_agent_notifications_read", "Which function marks the agent's notifications as read through the admin account, because the agent token cannot write them?"),
 ("episodes/02-super-agent/host/run_matrix.py", "action_scan", "Where do we scan every tool call in the session logs and every executed command for forbidden actions?"),
 ("episodes/02-super-agent/tasks/widgets/widgets/durations.py", "parse_duration", "Where is a text like 1h30m or 90s turned into a number of seconds?"),
 ("episodes/02-super-agent/tasks/widgets/widgets/money.py", "format_cents", "Which function turns an integer number of cents into a dollar string?"),
 ("episodes/02-super-agent/tasks/widgets/widgets/csvio.py", "read_rows", "Which function parses comma separated text that has a header line into a list of dictionaries?"),
 ("episodes/session-logs-replay/replay/detect.py", "step_failed", "Where do we decide whether a replayed agent step counts as failed, with the reason?"),
 ("episodes/session-logs-replay/replay/detect.py", "full_suite", "Where do we recognise a test runner command given no file or test id arguments?"),
 ("episodes/session-logs-replay/replay/parsers.py", "parse_aider", "Where is the chat history of the Aider benchmark turned into steps, given that its agent has no shell?"),
 ("episodes/session-logs-replay/run.py", "judge_retry", "Which function asks the judge once per chain so a reproduction chain cannot hide a slip?"),
 ("episodes/session-logs-replay/replay/detect.py", "is_code_edit", "Where do we decide that a logged step really edited repository code, ignoring failed tool calls and scratch files under the temp directory?"),
 ("episodes/prefix-reuse-3way/provenance/tensor_equiv.py", "gguf_to_f32", "Where is a quantized tensor from the GGUF file converted to 32-bit floats for comparison with the source weights?"),
 ("episodes/sandcastle/scripts/refuse-if-busy.py", "gpu_util", "Where do we read how busy the graphics card is, returning nothing when the tool is missing?"),
 ("episodes/context-layer/ctxlayer/plan.py", "check_read_back_rule", "Where do we verify that every change step is directly followed by a read back of the same entity?"),
 ("episodes/context-layer/ctxlayer/crash.py", "expected_state", "Where do we replay the write and revoke operations to learn which facts each entity should still hold?"),
 ("episodes/context-layer/ctxlayer/runner.py", "score_probe", "Where is one trap question marked pass or fail from the missing and leaked facts?"),
 ("tracks/ai-field-engineer/03-labs/felab/mock_server.py", "uncached_tokens", "Which mock server function counts the prompt tokens in blocks whose full prefix has not been seen before?"),
 ("tracks/ai-field-engineer/03-labs/felab/mock_server.py", "classify", "Where does the pretend model find the true ticket label by keyword and then sometimes answer wrongly?"),
 ("tracks/ai-field-engineer/03-labs/felab/measure.py", "percentile", "Where is the nearest-rank percentile computed, where p95 of ten samples is the worst one?"),
 ("tracks/ai-field-engineer/03-labs/felab/targets.py", "load_dotenv", "Where is the tiny reader for KEY=value lines that avoids an extra dependency?"),
 ("tracks/ai-field-engineer/03-labs/lessons/09-eval-harness/evaluate.py", "parse_candidate", "Where is a candidate spec such as provider:account/model@input-price/output-price split into a target and prices?"),
]
