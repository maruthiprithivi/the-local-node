import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); KIT = os.path.dirname(HERE); sys.path.insert(0, KIT)
import stockcheck  # noqa: E402

VLLM_CMD = ("docker run -d --name x --network none img -c 'exec python3 -m vllm.entrypoints.openai.api_server --model /models "
            "--served-model-name prefix-local --host 127.0.0.1 --port 8100 --gpu-memory-utilization 0.25'")
VLLM_LOG = ("(APIServer pid=1) INFO 12-07 [api_utils.py:286] non-default args: {'host': '127.0.0.1', 'port': 8100, 'model': '/models', "
            "'served_model_name': ['prefix-local'], 'gpu_memory_utilization': 0.25}\n"
            "(EngineCore pid=2) INFO [core.py:124] Initializing a V1 LLM engine (v0.1.dev1) with config: model='/models', seed=0, "
            "enforce_eager=False, enable_prefix_caching=True, enable_chunked_prefill=True, max_seq_len=262144, "
            "compilation_config={'mode': <CompilationMode.VLLM_COMPILE: 3>, 'cudagraph_mode': <CUDAGraphMode.FULL_AND_PIECEWISE: 2>}\n")


class T(unittest.TestCase):
    def test_vllm_stock_passes(self):
        r = stockcheck.check("vllm", VLLM_CMD, ["PATH=/x", "VLLM_SERVER_DEV_MODE=1", "HF_HUB_OFFLINE=1"], VLLM_LOG)
        self.assertTrue(r["stock"], r["reasons"])
        self.assertTrue(all(v["status"] == "match" for v in r["expectations"].values()), r["expectations"])

    def test_vllm_extra_flag_is_not_stock(self):
        r = stockcheck.check("vllm", VLLM_CMD + " --enforce-eager", None, VLLM_LOG)
        self.assertFalse(r["stock"])
        self.assertIn("--enforce-eager", r["cmd_flags_not_allowed"])

    def test_named_config_allows_exactly_one_more_flag(self):
        cmd = VLLM_CMD + " --max-model-len 32768"
        self.assertFalse(stockcheck.check("vllm", cmd, None, VLLM_LOG)["stock"])
        log = VLLM_LOG.replace("'gpu_memory_utilization': 0.25}", "'gpu_memory_utilization': 0.25, 'max_model_len': 32768}")
        self.assertTrue(stockcheck.check("vllm", cmd, None, log, ["vllm-maxlen"])["stock"])

    def test_real_bl0031_vllm_log_is_correctly_not_stock(self):
        p = os.environ.get("BL0031_VLLM_LOG", "/nonexistent/vllm-server.log")
        if not os.path.exists(p):
            self.skipTest("BL-0031 logs not on this machine")
        r = stockcheck.check("vllm", VLLM_CMD, None, open(p).read())
        self.assertFalse(r["stock"])
        self.assertIn("enforce_eager", r["log_non_default_keys_not_allowed"])
        self.assertEqual(r["expectations"]["init.enforce_eager"]["status"], "MISMATCH")

    def test_real_bl0031_ollama_log_parses_default_ctx(self):
        p = os.environ.get("BL0031_OLLAMA_LOG", "/nonexistent/ollama-server.log")
        if not os.path.exists(p):
            self.skipTest("BL-0031 logs not on this machine")
        r = stockcheck.check("ollama", "docker run img ollama serve", ["OLLAMA_HOST=127.0.0.1:8100"], open(p).read())
        self.assertEqual(r["parsed"]["log"]["default_num_ctx"], 262144)
        self.assertEqual(r["expectations"]["env.OLLAMA_KEEP_ALIVE"]["status"], "match")

    def test_ollama_extra_env_is_not_stock(self):
        r = stockcheck.check("ollama", "docker run img ollama serve", ["OLLAMA_CONTEXT_LENGTH=8192", "OLLAMA_HOST=x"], "")
        self.assertFalse(r["stock"])
        r = stockcheck.check("ollama", "docker run img ollama serve", ["OLLAMA_CONTEXT_LENGTH=8192", "OLLAMA_HOST=x"], "", ["ollama-ctx"])
        self.assertTrue(r["stock"], r["reasons"])

    def test_sglang_flags(self):
        cmd = "python3 -m sglang.launch_server --model-path /models --served-model-name prefix-local --host 127.0.0.1 --port 8100 --mem-fraction-static 0.25"
        self.assertTrue(stockcheck.check("sglang", cmd, None, "")["stock"])
        self.assertFalse(stockcheck.check("sglang", cmd + " --disable-cuda-graph", None, "")["stock"])

    def test_missing_cmd_means_unverified(self):
        self.assertFalse(stockcheck.check("sglang", None, None, "")["stock"])


class OllamaDockerLine(unittest.TestCase):
    def test_docker_run_flags_are_not_ollama_server_flags(self):
        r = stockcheck.check("ollama", "docker run -d --name x --memory 28g --network none --cap-drop ALL img", ["OLLAMA_HOST=127.0.0.1:8100"], "")
        self.assertEqual(r["cmd_flags_not_allowed"], [])


if __name__ == "__main__":
    unittest.main()
