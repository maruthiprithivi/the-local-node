"""BL-0211 code-eval helpers: change harness, ripgrep baseline, question file. Offline, stdlib + rg + git."""
import ast
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backends" / "loom" / "code_eval"))
import change_harness as ch  # noqa: E402
import rg_baseline as rb  # noqa: E402
from tools import report_loom_code as report, verify_loom_numbers as verify  # noqa: E402
from backends.loom import llm_tap  # noqa: E402

SRC_A = '''"""mod a"""


def compute_total(items, tax=0):
    """sum with tax"""
    total = sum(items)
    return total + tax


def format_report(rows):
    return "\\n".join(str(r) for r in rows)


def helper_function_one():
    return compute_total([1], 0)
'''
SRC_B = '''from a import compute_total


def run_everything(xs):
    return compute_total(xs, 1)
'''


def make_repo():
    d = Path(tempfile.mkdtemp())
    (d / "a.py").write_text(SRC_A)
    (d / "b.py").write_text(SRC_B)
    (d / "notes.md").write_text("The report formatter joins rows with newlines.\n")
    ch.git(d, "init", "-q")
    ch.git(d, "add", "-A")
    ch.git(d, "commit", "-q", "-m", "base")
    return d


def fn_src(path, name):
    t = Path(path).read_text()
    tree = ast.parse(t)
    n = [x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == name][0]
    return ast.get_source_segment(t, n)


class ChangeHarness(unittest.TestCase):
    def setUp(self):
        self.repo = make_repo()
        self.addCleanup(shutil.rmtree, self.repo, True)

    def test_candidates_and_pick_are_deterministic(self):
        c = ch.candidates(self.repo, min_len=6)
        names = {x["name"] for x in c}
        self.assertIn("compute_total", names)
        self.assertEqual(ch.pick(c, 2, "s", per_path=2), ch.pick(c, 2, "s", per_path=2))
        self.assertEqual(len({x["path"] for x in ch.pick(c, 3, "s")}), len(ch.pick(c, 3, "s")))
        self.assertTrue(all(x["n_refs"] >= 0 for x in c))
        c2 = ch.candidates(self.repo, exclude={("a.py", "compute_total")}, min_len=6)
        self.assertNotIn("compute_total", {x["name"] for x in c2})

    def test_rename_updates_call_sites_and_parses(self):
        t = [x for x in ch.candidates(self.repo, min_len=6) if x["name"] == "compute_total"][0]
        r = ch.rename(self.repo, t)
        self.assertEqual(sorted(r["files"]), ["a.py", "b.py"])
        self.assertIn("compute_total_v2", (self.repo / "b.py").read_text())
        self.assertNotIn("compute_total(", (self.repo / "a.py").read_text())

    def test_signature_adds_parameter(self):
        t = {"path": "a.py", "name": "compute_total"}
        self.assertTrue(ch.supports_signature(self.repo, t))
        ch.signature(self.repo, t)
        self.assertIn("def compute_total(items, tax=0, strict_mode=False):", (self.repo / "a.py").read_text())
        ch.signature(self.repo, {"path": "a.py", "name": "helper_function_one"})
        self.assertIn("def helper_function_one(strict_mode=False):", (self.repo / "a.py").read_text())

    def test_delete_removes_only_that_function(self):
        ch.delete(self.repo, {"path": "a.py", "name": "format_report"})
        txt = (self.repo / "a.py").read_text()
        self.assertNotIn("format_report", txt)
        self.assertIn("compute_total", txt)
        self.assertIn("helper_function_one", txt)

    def test_noop_keeps_tokens_of_the_function(self):
        before = ast.dump(ast.parse(fn_src(self.repo / "a.py", "compute_total")))
        ch.noop(self.repo, {"path": "a.py", "name": "compute_total"})
        self.assertIn("# reviewed", (self.repo / "a.py").read_text())
        self.assertEqual(before, ast.dump(ast.parse(fn_src(self.repo / "a.py", "compute_total"))))

    def test_bystander_edits_another_function_and_respects_avoid(self):
        r = ch.bystander(self.repo, {"path": "a.py", "name": "compute_total"}, avoid=frozenset({"format_report"}))
        self.assertIn("helper_function_one", r["detail"])
        self.assertIn("_touched = 1", fn_src(self.repo / "a.py", "helper_function_one"))
        self.assertNotIn("_touched", fn_src(self.repo / "a.py", "compute_total"))

    def test_bystander_skips_functions_whose_name_is_not_unique_in_the_repo(self):
        (self.repo / "c.py").write_text("def format_report(x):\n    return x\n")        # format_report now exists twice
        r = ch.bystander(self.repo, {"path": "a.py", "name": "compute_total"})
        self.assertEqual(r["edited_name"], "helper_function_one")

    def test_one_line_defs_are_not_candidates(self):
        (self.repo / "d.py").write_text("def one_liner_function(x): return x\n\n\ndef multi_line_function(x):\n    y = x\n    return y\n")
        names = {c["name"] for c in ch.candidates(self.repo, min_len=6)}
        self.assertNotIn("one_liner_function", names)
        self.assertIn("multi_line_function", names)

    def test_edits_relocate_after_earlier_edit_in_same_file(self):
        t = {"path": "a.py", "name": "helper_function_one", "lineno": 1, "end_lineno": 2}  # stale numbers on purpose
        ch.delete(self.repo, {"path": "a.py", "name": "format_report"})
        ch.delete(self.repo, t)
        self.assertNotIn("helper_function_one", (self.repo / "a.py").read_text())

    def test_body_edit_changes_tokens_of_the_target_only(self):
        before = ast.dump(ast.parse(fn_src(self.repo / "a.py", "compute_total")))
        ch.body(self.repo, {"path": "a.py", "name": "compute_total"})
        after = fn_src(self.repo / "a.py", "compute_total")
        self.assertIn("_bl0211_marker = 0", after)
        self.assertNotEqual(before, ast.dump(ast.parse(after)))
        self.assertTrue(after.splitlines()[1].strip().startswith('"""'))  # docstring stays first
        self.assertNotIn("_bl0211_marker", fn_src(self.repo / "a.py", "format_report"))

    def test_commit_change_returns_new_sha(self):
        ch.noop(self.repo, {"path": "a.py", "name": "compute_total"})
        a = ch.commit_change(self.repo, "c1")
        self.assertEqual(len(a), 40)
        ch.noop(self.repo, {"path": "a.py", "name": "format_report"})
        self.assertNotEqual(a, ch.commit_change(self.repo, "c2"))

    def test_unparsable_file_is_skipped_not_fatal(self):
        (self.repo / "old.py").write_text("print 'py2'\n")
        self.assertTrue(ch.candidates(self.repo, min_len=6))


class RgBaseline(unittest.TestCase):
    def setUp(self):
        self.repo = make_repo()
        self.addCleanup(shutil.rmtree, self.repo, True)

    def test_terms_drop_function_words_and_dups(self):
        self.assertEqual(rb.terms("Where is the report formatter, the REPORT rows?"), ["report", "formatter", "rows"])

    @unittest.skipUnless(shutil.which("rg"), "rg executable not on PATH")
    def test_rank_orders_by_distinct_terms_then_hits(self):
        top = rb.rank_files(self.repo, "report formatter rows")
        self.assertEqual(top[0]["path"], "notes.md")
        self.assertEqual(top[0]["n_terms"], 3)
        code = rb.rank_files(self.repo, "report formatter rows", code_only=True)
        self.assertTrue(all(d["path"].endswith(".py") for d in code))

    @unittest.skipUnless(shutil.which("rg"), "rg executable not on PATH")
    def test_context_and_tokens(self):
        r = rb.answer(self.repo, "compute total with tax", k=2, code_only=True)
        self.assertIn("### a.py", r["context"])
        self.assertEqual(r["tokens_uncapped"], len(r["context"]) // 4)
        self.assertLessEqual(r["tokens_capped"], r["tokens_uncapped"])

    @unittest.skipUnless(shutil.which("rg"), "rg executable not on PATH")
    def test_paths_have_no_dot_slash_prefix(self):
        self.assertTrue(all(not d["path"].startswith("./") for d in rb.rank_files(self.repo, "compute total")))


class QuestionFile(unittest.TestCase):
    def rows(self):
        return [json.loads(l) for l in (Path(__file__).resolve().parent.parent / "backends/loom/code_eval/questions.jsonl").read_text().splitlines()]

    def test_set_a_is_the_thirty_preregistered_questions_and_b_is_folded_in(self):
        rows = self.rows()
        self.assertEqual(sum(r["set"] == "A" for r in rows), 30)
        self.assertEqual([r["id"] for r in rows if r["set"] == "A"], [f"W{i:02d}" for i in range(1, 31)])
        self.assertTrue(all(r["set"] == "B" and "from_pull_run" in r for r in rows if r["set"] != "A"))
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        self.assertEqual(len({r["question"] for r in rows}), len(rows))
        self.assertEqual(len({(r["gold_path"], r["gold_symbol"]) for r in rows}), len(rows))
        self.assertTrue(all(r["gold_path"].endswith(".py") and r["gold_end"] >= r["gold_start"] for r in rows))
        self.assertEqual({r["tier"] for r in rows}, {"named", "partial", "paraphrase"})

    def test_every_drop_has_a_reason(self):
        d = json.loads((Path(__file__).resolve().parent.parent / "backends/loom/code_eval/questions_dropped.json").read_text())
        self.assertTrue(d and all(x["reason"] for x in d))


class EvidenceReport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.code = self.directory / "code"
        self.code.mkdir()

    def write_rows(self, path, rows):
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))

    def test_stale_yield_keeps_unlinked_outcome_without_imputing_error(self):
        plan = [{"kind": "rename", "name": name, "path": "target.py"} for name in ("followed", "unlinked", "timeout")]
        (self.code / "stale_plan.json").write_text(json.dumps({"plan": plan}))
        self.write_rows(self.code / "stale.jsonl", [
            dict(plan[0], linked_fresh_before=True, state_after="moved", in_default_search_after=True, flag_s=2.1),
            dict(plan[1], linked_fresh_before=False, state_after="none", flag_s=None),
            dict(plan[2], linked_fresh_before=True, error="index timeout"),
        ])
        out = []
        report.stale(self.directory, out)
        self.assertIn("| rename followed | 1/2 [9.4%, 90.5%] |", out)
        self.assertIn("- Error (rename, timeout): index timeout", out)
        rendered = "\n".join(out)
        corrupted = rendered.replace("| rename followed | 1/2", "| rename followed | 1/1")
        for text, mismatch in ((rendered, False), (corrupted, True)):
            tables = verify.markdown_tables(text)
            compare = lambda title, expected: verify.check_table(tables, None, title, expected)
            if mismatch:
                with self.assertRaisesRegex(ValueError, "Stale headline metrics"):
                    verify.stale(compare, self.code / "stale.jsonl")
            else:
                verify.stale(compare, self.code / "stale.jsonl")

    def test_all_ask_errors_have_no_latency_or_hit_rate(self):
        self.write_rows(self.code / "ask.jsonl", [{"id": "test-item", "error": "server timeout"}])
        out = []
        report.ask(self.directory, out)
        self.assertIn("| 1 | 1 | n/a | n/a | n/a | n/a | n/a |", out)
        self.assertIn("- Error (test-item): server timeout", out)

    def test_workload_without_teardown_is_incomplete_even_without_ask_latency(self):
        runs = self.directory / "runs"
        runs.mkdir()
        path = runs / "incomplete.jsonl"
        self.write_rows(path, [{"action": "setup"}])
        out = []
        report.jml([self.directory], out)
        tables = verify.markdown_tables("\n".join(out))
        verify.check_table(tables, "Workloads", None, verify.workloads([path]))
        self.assertIn(f"| {path} | INCOMPLETE | 0 | n/a | n/a | not enforceable", "\n".join(out))

    def test_wire_call_is_logged_even_if_downstream_disconnects(self):
        body = b'{"model":"test-model","max_tokens":20}'
        response = b'{"usage":{"completion_tokens":12},"choices":[{"finish_reason":"stop"}]}'

        def disconnected(_data):
            raise BrokenPipeError

        handler = SimpleNamespace(
            headers={"Content-Length": str(len(body))}, path="/v1/chat/completions",
            rfile=SimpleNamespace(read=lambda n: body[:n]), wfile=SimpleNamespace(write=disconnected),
            send_response=lambda *_: None, send_header=lambda *_: None, end_headers=lambda: None,
        )
        upstream = SimpleNamespace(read=lambda: response, status=200, headers={})

        path = self.directory / "wire.jsonl"
        with patch.object(llm_tap, "LOG", path), patch.object(llm_tap.urllib.request, "urlopen", return_value=nullcontext(upstream)):
            with self.assertRaises(BrokenPipeError):
                llm_tap.H._fwd(handler, "POST")
        observed = json.loads(path.read_text())
        self.assertEqual((observed["status"], observed["completion_tokens"], observed["finish_reason"]), (200, 12, "stop"))


if __name__ == "__main__":
    unittest.main()
