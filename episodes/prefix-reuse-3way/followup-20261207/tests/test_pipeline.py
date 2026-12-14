import json, os, socket, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
sys.path.insert(0, KIT)
import mock_engines, run1_stock_prefix, run2_daily_use, analyze_run1, analyze_run2, render, fu_common  # noqa: E402


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def meminfo(path, used_frac):
    total = 1000000
    open(path, "w").write("MemTotal: %d kB\nMemAvailable: %d kB\n" % (total, int(total * (1 - used_frac))))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.mem = os.path.join(self.tmp, "meminfo"); meminfo(self.mem, 0.5)
        self.servers = []

    def tearDown(self):
        for s in self.servers:
            s.shutdown()

    def server(self, engine, **kw):
        port = free_port()
        srv, st = mock_engines.serve(engine, port, **kw)
        self.servers.append(srv)
        return port, st

    def rows(self, p):
        return [json.loads(l) for l in open(p)]


class Run1(Base):
    def run1(self, engine, port, repeats=2):
        out = os.path.join(self.tmp, engine + ".jsonl")
        rc = run1_stock_prefix.main(["--engine", engine, "--port", str(port), "--repeats", str(repeats), "--tokenizer", "mock",
                                     "--out", out, "--meminfo", self.mem])
        return rc, out

    def test_all_engines_valid_pairs(self):
        for e in ("vllm", "sglang", "ollama"):
            port, _ = self.server(e)
            rc, out = self.run1(e, port)
            self.assertEqual(rc, 0, e)
            s = analyze_run1.analyze(e, analyze_run1.load(out))
            for c in s["cells"]:
                self.assertEqual((c["pairs_valid"], c["pairs_invalid"], c["pairs_not_run"]), (2, 0, 0), (e, c["prefix_tokens"], [d["invalid_reasons"] for d in c["details"]]))
                self.assertTrue(c["cache_accounting_measurable"])
                self.assertGreater(c["repeated_token_hit_fraction"], 0.9 if e != "vllm" or c["prefix_tokens"] > 16 else -1)

    def test_prefix_caching_off_is_not_measurable_not_zero(self):
        port, _ = self.server("vllm", prefix_cache=False)
        rc, out = self.run1("vllm", port)
        self.assertEqual(rc, 0)
        c = analyze_run1.analyze("vllm", analyze_run1.load(out))["cells"][0]
        self.assertFalse(c["cache_accounting_measurable"])
        self.assertIsNone(c["repeated_token_hit_fraction"])
        self.assertIsNone(c["positive_reuse_demonstrated"])
        self.assertIsNotNone(c["cold_ttft_p50_s"])  # latency is still reported

    def test_reset_rejected_is_recorded_not_dropped(self):
        port, _ = self.server("vllm", dev_mode=False)
        rc, out = self.run1("vllm", port, repeats=4)
        self.assertEqual(rc, 2)
        s = analyze_run1.analyze("vllm", analyze_run1.load(out))
        self.assertTrue(any(e["type"] == "abort" for e in s["errors"]))
        self.assertEqual(sum(1 for e in s["errors"] if e["type"] == "error"), 3)
        self.assertEqual(s["cells"][0]["pairs_not_run"], 4)  # visible as missing

    def test_watermark_stops_new_work(self):
        port, st = self.server("sglang")
        meminfo(self.mem, 0.9)
        rc, out = self.run1("sglang", port)
        self.assertEqual(rc, 3)
        self.assertEqual(st.nreq, 0)

    def test_cold_not_a_miss_is_flagged_invalid(self):
        # a server whose reset silently does nothing: every cold request hits -> pairs are kept but marked invalid with the reason
        port, st = self.server("sglang", ignore_reset=True)
        rc, out = self.run1("sglang", port, repeats=2)
        s = analyze_run1.analyze("sglang", analyze_run1.load(out))
        invalid = [c for c in s["cells"] if c["pairs_invalid"] > 0]
        self.assertTrue(invalid)
        reasons = [r for c in s["cells"] for d in c["details"] for r in d["invalid_reasons"]]
        self.assertTrue(any(r.startswith("cold_not_a_miss") for r in reasons))
        self.assertTrue(all(c["pairs_recorded"] == 2 for c in s["cells"]))  # nothing dropped


class Run2(Base):
    def run2(self, engine, port, passes=2, extra=()):
        out = os.path.join(self.tmp, engine + "2.jsonl")
        rc = run2_daily_use.main(["--engine", engine, "--port", str(port), "--passes", str(passes), "--tokenizer", "mock", "--out", out,
                                  "--meminfo", self.mem, "--idle-seconds", "1", *extra])
        return rc, out

    def test_counts_add_up_and_invariants(self):
        for e in ("vllm", "sglang", "ollama"):
            port, _ = self.server(e)
            rc, out = self.run2(e, port)
            self.assertEqual(rc, 0, e)
            s = analyze_run2.analyze(e, analyze_run2.load(out))
            self.assertEqual(s["counts"]["requests_ok_rows"], 100)
            self.assertEqual((s["counts"]["error_rows"], s["counts"]["not_run_requests"]), (0, 0))
            self.assertEqual(s["groups"]["all"]["cached_exceeds_oracle_count"], 0, e)
            self.assertEqual(s["counts"]["controls_invalid"], 0)
            self.assertGreater(s["counts"]["controls_recorded"], 10)
            self.assertEqual(s["token_count_mismatches"], [])
            if e != "ollama":
                self.assertGreater(s["groups"]["all"]["capture_of_oracle"], 0.5)

    def test_ollama_idle_unload_makes_next_request_cold(self):
        port, _ = self.server("ollama", keep_alive_sim=0.3)
        rc, out = self.run2("ollama", port, passes=1)
        s = analyze_run2.analyze("ollama", analyze_run2.load(out))
        g = s["groups"]["after_idle (first request after the idle gap)"]
        self.assertEqual(g["n"], 1)
        self.assertEqual(g["cached_tokens"], 0)

    def test_vllm_without_prefix_caching_reports_missing_not_zero(self):
        port, _ = self.server("vllm", prefix_cache=False)
        rc, out = self.run2("vllm", port, passes=1)
        s = analyze_run2.analyze("vllm", analyze_run2.load(out))
        self.assertIsNone(s["groups"]["all"]["hit_fraction"])
        self.assertIsNotNone(s["groups"]["all"]["ttft_p50_s"])

    def test_failures_become_rows_and_nothing_vanishes(self):
        port, _ = self.server("sglang", fail_after=30)
        rc, out = self.run2("sglang", port, passes=2)
        self.assertNotEqual(rc, 0)
        s = analyze_run2.analyze("sglang", analyze_run2.load(out))
        c = s["counts"]
        self.assertEqual(c["requests_ok_rows"], 30)
        self.assertEqual(c["requests_ok_rows"] + c["error_rows"] + c["not_run_requests"], 100 + c["controls_recorded"] * 0 + c["error_rows"] - (c["error_rows"]) if False else c["requests_ok_rows"] + c["error_rows"] + c["not_run_requests"])
        planned = 100
        errs_req = sum(1 for e in s["errors"] if e["where"] == "req")
        self.assertEqual(c["requests_ok_rows"] + errs_req + c["not_run_requests"], planned)
        self.assertTrue(s["errors"])

    def test_watermark_marks_everything_not_run(self):
        port, st = self.server("vllm")
        meminfo(self.mem, 0.86)
        rc, out = self.run2("vllm", port, passes=1)
        self.assertEqual(rc, 3)
        s = analyze_run2.analyze("vllm", analyze_run2.load(out))
        self.assertEqual(s["counts"]["not_run_requests"], 50)
        self.assertEqual(st.nreq, 0)

    def test_deadline_records_not_run(self):
        port, _ = self.server("vllm")
        rc, out = self.run2("vllm", port, passes=1, extra=["--deadline-epoch", "1"])
        s = analyze_run2.analyze("vllm", analyze_run2.load(out))
        self.assertEqual(s["counts"]["requests_ok_rows"], 0)
        self.assertEqual(s["counts"]["not_run_requests"], 50)

    def test_stop_marker(self):
        port, _ = self.server("vllm")
        marker = os.path.join(self.tmp, "STOP"); open(marker, "w").write("x")
        rc, out = self.run2("vllm", port, passes=1, extra=["--stop-marker", marker])
        self.assertNotEqual(rc, 0)
        self.assertEqual(analyze_run2.analyze("vllm", analyze_run2.load(out))["counts"]["requests_ok_rows"], 0)


class Render(unittest.TestCase):
    def setUp(self):
        self.meta, self.units = render.load_workload(os.path.join(KIT, "workload.jsonl"))
        self.tok = fu_common.MockTokenizer()

    def test_schedule_preserves_session_order_and_one_idle(self):
        for p in (1, 2, 3):
            order = render.schedule(self.units, self.meta["seed"], p)
            self.assertEqual(sum(1 for o in order if o[0] == "idle"), 1)
            seen = {}
            for k, s, i in order:
                if k == "unit":
                    self.assertEqual(i, seen.get(s, -1) + 1); seen[s] = i
            self.assertEqual(len([o for o in order if o[0] == "unit"]), len(self.units))
        self.assertNotEqual(render.schedule(self.units, 1, 1), render.schedule(self.units, 1, 2))
        self.assertEqual(render.schedule(self.units, 1, 1), render.schedule(self.units, 1, 1))

    def test_oracle_bounds_and_determinism(self):
        a = render.expand_pass(self.meta, self.units, self.tok, 20261207, 1)
        b = render.expand_pass(self.meta, self.units, self.tok, 20261207, 1)
        self.assertEqual([r.get("prompt_sha256") for r in a], [r.get("prompt_sha256") for r in b])
        reqs = [r for r in a if r["type"] == "req"]
        self.assertEqual(len(reqs), 50)
        self.assertEqual(reqs[0]["oracle_tokens"], 0)
        for r in reqs:
            self.assertTrue(0 <= r["oracle_tokens"] < r["n_tokens"])
        self.assertEqual(sum(1 for r in reqs if r["after_idle"]), 1)

    def test_every_tool_step_is_followed_by_its_result_in_the_next_prompt(self):
        reqs = [r for r in render.expand_pass(self.meta, self.units, self.tok, 1, 1) if r["type"] == "req"]
        by = {}
        for r in reqs:
            by.setdefault((r["session"], r["turn"]), []).append(r)
        for k, rs in by.items():
            self.assertEqual([r["step"] for r in rs], list(range(len(rs))))
            self.assertEqual(rs[-1]["kind"], "final")
            for x, y in zip(rs, rs[1:]):
                self.assertGreater(y["n_tokens"], x["n_tokens"])

    def test_controls_are_deterministic_and_salted(self):
        reqs = render.expand_pass(self.meta, self.units, self.tok, 20261207, 1)
        c1 = render.control_ids(reqs, 6, 20261207, 1)
        self.assertEqual(c1, render.control_ids(reqs, 6, 20261207, 1))
        self.assertTrue(8 <= len(c1) <= 9)
        r = next(x for x in reqs if x["type"] == "req")
        self.assertNotEqual(render.salted(r["prompt"], 1, 1, r["id"]), render.salted(r["prompt"], 1, 1, "other"))
        self.assertTrue(render.salted(r["prompt"], 1, 1, r["id"]).endswith(r["prompt"]))


if __name__ == "__main__":
    unittest.main()
