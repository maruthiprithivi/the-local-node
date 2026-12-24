"""Offline checks for the BL-0211 code-index arm: scoring, the client against a fake Loom, the driver's scoring and plan. No server, no network.
(The edit/ripgrep/question-file checks live in test_loom_code_eval.py.)
Real-library construction (G19) is in test_loom_real.py and runs inside the sandbox."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from ctxlayer import loom_code as lc
from ctxlayer import loom_code_run as run

class Scoring(unittest.TestCase):
    def test_percentile_is_nearest_rank(self):
        xs = list(range(1, 11))
        self.assertEqual(lc.pct(xs, 50), 5)
        self.assertEqual(lc.pct(xs, 95), 10)

    def test_wilson(self):
        lo, hi = lc.wilson(9, 10)
        self.assertTrue(0.55 < lo < 0.6 and 0.97 < hi <= 1.0)

    def test_link_state_worst_wins(self):
        r = {"code": [{"state": "fresh"}, {"state": "changed"}]}
        self.assertEqual(lc.link_state(r)[0], "changed")
        self.assertEqual(lc.link_state({"code": []})[0], "none")

    def test_classify_by_kind(self):
        rows = [{"kind": "rename", "state_after": "missing"}, {"kind": "rename", "state_after": "fresh"},
                {"kind": "delete", "state_after": "missing"}, {"kind": "signature", "state_after": "changed"},
                {"kind": "noop", "state_after": "fresh"}, {"kind": "bystander", "state_after": "changed"},
                {"kind": "body", "state_after": "changed"}]
        c = lc.classify(rows)
        self.assertEqual(c["by_kind"]["rename"]["flagged"], 1)
        self.assertEqual(c["stale_flag_rate_rename_signature_delete"], 0.75)
        self.assertEqual(c["false_flag_rate_controls"], 0.5)
        self.assertEqual(c["positive_control_body_flag_rate"], 1.0)

    def test_search_paths_distinct_in_order(self):
        resp = {"results": [{"path": "a.py"}, {"path": "b.py"}, {"path": "a.py"}, {"path": "c.py"}]}
        self.assertEqual(lc.search_paths(resp, 5), ["a.py", "b.py", "c.py"])
        self.assertTrue(lc.hit_at_k(["x", "A.py"], ["a.py"]))
        self.assertFalse(lc.hit_at_k(["x", "y", "z", "w", "v", "a.py"], ["a.py"]))


class FakeClient(unittest.TestCase):
    def test_client_adds_identity_and_logs_latency(self):
        seen = []
        c = lc.Client(post=lambda op, body: seen.append((op, body)) or {"ok": True}, org="dev", namespace="code-x")
        self.assertEqual(c.call("code.search", {"query": "q"}), {"ok": True})
        self.assertEqual(seen[0][1]["org"], "dev")
        self.assertEqual(seen[0][1]["namespace"], "code-x")
        self.assertEqual(c.log[0][0], "code.search")

    def test_tokenizer_uses_server_then_falls_back_and_says_so(self):
        t = lc.Tokenizer(fetch=lambda s: s.split())
        self.assertEqual(t.count("a b c"), 3)

        def unavailable(_text):
            raise OSError("tokenizer unavailable")

        bad = lc.Tokenizer(fetch=unavailable)
        self.assertEqual(bad.count("x" * 40), 10)
        self.assertEqual(bad.kind, "approx-chars/4")


class DriverScoring(unittest.TestCase):
    Q = {"gold_path": "a.py", "gold_start": 10, "gold_end": 20}

    def test_unit_hit_needs_same_file_and_overlapping_lines(self):
        self.assertTrue(run.unit_hit([("a.py", 18, 30)], self.Q))
        self.assertFalse(run.unit_hit([("a.py", 21, 30)], self.Q))          # next function in the same file: file hit, not unit hit
        self.assertFalse(run.unit_hit([("b.py", 10, 20)], self.Q))
        self.assertFalse(run.unit_hit([("x", 1, 2)] * 5 + [("a.py", 10, 20)], self.Q))   # rank 6 does not count
        self.assertTrue(run.file_hit(["x", "a.py"], self.Q))

    def test_units_reads_results_and_citations(self):
        self.assertEqual(run.units({"results": [{"path": "a", "start_line": 1, "end_line": 2}]}), [("a", 1, 2)])
        self.assertEqual(run.units({"citations": [{"path": "b", "start_line": 3, "end_line": 4}]}, "citations"), [("b", 3, 4)])
        self.assertEqual(run.units({}), [])

    def test_probe_caught_up_per_kind(self):
        def post(op, body):
            defs = {"foo_bar_v2": [{"body": ""}], "gone": [], "sig": [{"signature": "def sig(a, strict_mode=False)"}],
                    "byname": [{"path": "other.py", "body": "x"}, {"path": "p.py", "body": "x\n_touched = 1"}], "nopath": [{"path": "other.py", "body": "_touched = 1"}], "nn": [{"body": "# reviewed"}]}
            return {"definitions": defs.get(body["name"], [])}
        c = lc.Client(post=post)
        self.assertTrue(run.probe_caught_up(c, {"kind": "rename", "name": "foo_bar"}, None))
        self.assertTrue(run.probe_caught_up(c, {"kind": "delete", "name": "gone"}, None))
        self.assertTrue(run.probe_caught_up(c, {"kind": "signature", "name": "sig"}, None))
        self.assertTrue(run.probe_caught_up(c, {"kind": "bystander", "name": "t", "path": "p.py", "edited_name": "byname"}, None))
        self.assertFalse(run.probe_caught_up(c, {"kind": "bystander", "name": "t", "path": "p.py", "edited_name": "nopath"}, None))   # same name, other file
        self.assertTrue(run.probe_caught_up(c, {"kind": "noop", "name": "nn"}, None))
        self.assertFalse(run.probe_caught_up(c, {"kind": "delete", "name": "sig"}, None))   # still defined: index has not caught up


class IsolationSmoke(unittest.TestCase):
    def test_own_query_must_not_return_the_other_namespace_key(self):
        hits = iter([["alpha", "beta"], ["alpha"], ["beta"], ["beta"]])

        def post(op, body):
            if op == "memory.search":
                return {"results": [{"memory_key": key} for key in next(hits)]}
            return {}

        client = lc.Client
        with tempfile.TemporaryDirectory() as d, patch.object(run.time, "sleep"), \
                patch.object(run.lc, "Client", side_effect=lambda **kw: client(post=post, **kw)):
            with self.assertRaisesRegex(SystemExit, "isolation smoke FAILED"):
                run.isolation(SimpleNamespace(out=d))
            self.assertFalse(json.loads((Path(d) / "g17_isolation.json").read_text())["pass"])


class StalePlan(unittest.TestCase):
    def test_plan_has_every_kind_each_edit_applies_and_exclusions_hold(self):
        d = Path(tempfile.mkdtemp())
        try:
            for f in range(8):
                body = "".join(f"def function_number_{f}_{i}(a, b):\n    '''doc'''\n    return a + b + {i}\n\n\n" for i in range(4))
                (d / f"mod_{f}.py").write_text(body)
            plan, replaced = run.sp.build_plan(d, per_kind=2, exclude={("mod_0.py", "function_number_0_0")}, per_path=2, min_len=6)
            self.assertEqual({k: sum(p["kind"] == k for p in plan) for k in run.sp.KINDS}, {k: 2 for k in run.sp.KINDS})
            self.assertEqual(len({p["name"] for p in plan}), 12)
            self.assertNotIn("function_number_0_0", {p["name"] for p in plan})
            self.assertTrue(all(sum(p["path"] == f"mod_{f}.py" for p in plan) <= 2 for f in range(8)))
            self.assertIsInstance(replaced, list)
            plan2, _ = run.sp.build_plan(d, per_kind=2, exclude=set(), per_path=3, min_len=6, accept=lambda c: not c["path"].startswith("mod_0"))
            self.assertFalse(any(p["path"].startswith("mod_0") for p in plan2))     # accept() keeps unindexed files out of the plan
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
