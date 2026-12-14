import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import ladder  # noqa: E402


def mk(status, log, sc=None):
    d = tempfile.mkdtemp()
    open(d + "/status.txt", "w").write(status); open(d + "/server.log", "w").write(log)
    if sc is not None:
        json.dump(sc, open(d + "/stockcheck.json", "w"))
    return d


class T(unittest.TestCase):
    def test_vllm_kv_trigger(self):
        d = mk("SERVER_NOT_READY", "ValueError: To serve at least one request with the models's max seq len (262144), 8.6 GiB KV cache is needed, which is larger than the available KV cache memory (6.2 GiB). The estimated maximum model length is 180000.")
        self.assertEqual(ladder.decide("vllm", d)[0], "vllm-maxlen")

    def test_named_never_climbs(self):
        d = mk("SERVER_NOT_READY", "larger than the available KV cache")
        self.assertEqual(ladder.decide("vllm", d, True)[0], "none")

    def test_sglang_mamba_trigger(self):
        d = mk("SERVER_NOT_READY", "RuntimeError: Not enough GPU memory for hybrid (mamba/linear-attention) state cache. Computed max_mamba_cache_size=-28")
        self.assertEqual(ladder.decide("sglang", d)[0], "sglang-mamba")

    def test_ollama_trigger_needs_log_proof(self):
        self.assertEqual(ladder.decide("ollama", mk("OLLAMA_MODEL_NOT_LISTED", "time=... level=INFO nothing relevant"))[0], "none")
        self.assertEqual(ladder.decide("ollama", mk("OLLAMA_MODEL_NOT_LISTED", "level=ERROR msg=\"cudaMalloc failed: out of memory\""))[0], "ollama-ctx")

    def test_vllm_prefix_caching_off_as_shipped_adds_named_row(self):
        d = mk("OK", "", {"expectations": {"init.enable_prefix_caching": {"actual": False}}})
        self.assertEqual(ladder.decide("vllm", d)[0], "vllm-enable-prefix-caching")
        d = mk("OK", "", {"expectations": {"init.enable_prefix_caching": {"actual": True}}})
        self.assertEqual(ladder.decide("vllm", d)[0], "none")

    def test_unknown_failure_is_not_auto_fixed(self):
        self.assertEqual(ladder.decide("vllm", mk("SERVER_NOT_READY", "Segmentation fault"))[0], "none")


if __name__ == "__main__":
    unittest.main()
