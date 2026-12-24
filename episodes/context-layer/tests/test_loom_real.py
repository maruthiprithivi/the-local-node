"""G19: construct the REAL pinned Loom library in the run image (v1.3.0 inside the sandbox), and confirm the LLM path on the wire.
Skipped on a bare checkout (no /app/server); run it with backends/loom/sandbox.sh sh /harness/backends/loom/real_inner.sh."""
import json
import os
import unittest
import urllib.request

HAVE = os.path.isdir("/app/server")


@unittest.skipUnless(HAVE, "needs the pinned Loom image (runs in the sandbox)")
class RealLoom(unittest.TestCase):
    def test_pinned_build_and_local_provider_resolve(self):
        self.assertEqual(os.environ.get("LOOM_BUILD_COMMIT"), "47b479dcdae4c089aef2690428fa4c9a8f54554c")
        from server.core.llm_provider import DEFAULT_MODEL_BY_PROVIDER, resolve_llm_provider
        self.assertIn("local", DEFAULT_MODEL_BY_PROVIDER)                    # v1.2.0 had no local provider
        r = resolve_llm_provider("local", "qwen2.5:3b", {})
        self.assertEqual((r.provider, r.model, r.inferred), ("local", "qwen2.5:3b", False))

    def test_settings_object_reads_our_env(self):
        from server.settings import Settings      # the real pydantic Settings, built from the sandbox env
        s = Settings()
        self.assertEqual(s.llm_provider, "local")
        self.assertEqual(s.llm_model, "qwen2.5:3b")
        self.assertEqual(s.local_llm_base_url, "http://127.0.0.1:11435/v1")   # the wire tap in front of llama-server

    def test_health_reports_local_llm_and_real_embedder(self):
        h = json.load(urllib.request.urlopen("http://127.0.0.1:7777/v1/health", timeout=30))
        self.assertEqual(h.get("llm_provider"), "local")
        self.assertFalse(h.get("fake_embedding"))
        self.assertFalse(h.get("fake_llm"))

    def test_llm_call_on_the_wire_names_pinned_model(self):
        """memory.ask must produce one chat completion at llama-server, seen by the tap with its model and sampling fields."""
        wire = "/state/logs/llm_wire.jsonl"
        n0 = sum(1 for _ in open(wire)) if os.path.exists(wire) else 0
        post = lambda op, b: json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:7777/v1/{op}", json.dumps(b).encode(),
                                                                                     {"Content-Type": "application/json"}), timeout=600))
        post("memory.set", {"org": "bench", "namespace": "real-lib-test", "agent": "t", "user_id": "-", "memory_key": "k",
                            "value": "The test fact is blue.", "memory_type": "semantic", "sensitivity": "low"})
        r = post("memory.ask", {"org": "bench", "namespace": "real-lib-test", "agent": "*", "query": "What colour is the test fact?",
                                "llm_cache": False, "precedents": False, "reinforce": False})
        self.assertIn("answer", r)
        rows = [json.loads(l) for l in open(wire)][n0:]
        self.assertTrue(rows, "memory.ask made no chat completion call through the tap to the local llama-server")
        self.assertEqual(rows[0]["model"], "qwen2.5:3b")
        self.assertEqual(rows[0]["status"], 200)
        with open("/out/wire-sampling.json", "w") as f:        # evidence: what the library actually sent (may leave fields unset: reported, not hidden)
            json.dump({k: rows[0].get(k) for k in ("model", "temperature", "seed", "max_tokens", "max_completion_tokens", "top_p", "stream")}, f)


if __name__ == "__main__":
    unittest.main()
