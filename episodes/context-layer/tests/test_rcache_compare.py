import contextlib, io, json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import rcache_compare as rc


def thr(arm, t, hits, correct, false):
    return {"kind": "threshold", "arm": arm, "threshold": t, "probes": 260, "hits": hits, "correct_hits": correct, "false_hits": false}


def write(rows, raw=None):
    f = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False)
    for r in rows: f.write(json.dumps(r) + "\n")
    if raw: f.write(raw + "\n")
    f.close(); return f.name


def run(args):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return rc.main(args)


class CompareTests(unittest.TestCase):
    def test_match_passes(self):
        a = write([thr("ft", 0.8, 71, 54, 17)]); b = write([thr("ft", 0.8, 71, 54, 17)])
        self.assertEqual(run([a, b]), 0)

    def test_difference_fails_at_tol0_passes_with_tol(self):
        a = write([thr("ft", 0.8, 71, 54, 17)]); b = write([thr("ft", 0.8, 72, 54, 18)])
        self.assertEqual(run([a, b]), 1)
        self.assertEqual(run([a, b, "--tol", "1"]), 0)

    def test_missing_row_fails(self):
        a = write([thr("ft", 0.8, 71, 54, 17), thr("ft", 0.85, 35, 29, 6)]); b = write([thr("ft", 0.8, 71, 54, 17)])
        self.assertEqual(run([a, b]), 1)

    def test_extra_row_fails(self):
        a = write([thr("ft", 0.8, 71, 54, 17)]); b = write([thr("ft", 0.8, 71, 54, 17), thr("ft", 0.9, 4, 3, 1)])
        self.assertEqual(run([a, b]), 1)

    def test_bad_recorded_is_exit_2(self):
        a = write([{"kind": "batch"}]); b = write([thr("ft", 0.8, 1, 1, 0)])
        self.assertEqual(run([a, b]), 2)

    def test_same_file_exit_2(self):
        a = write([thr("ft", 0.8, 71, 54, 17)])
        self.assertEqual(run([a, a]), 2)

    def test_non_object_row_exit_2(self):
        a = write([thr("ft", 0.8, 71, 54, 17)]); b = write([], raw="[1,2]")
        self.assertEqual(run([a, b]), 2)

    def test_missing_or_bad_counts_exit_2(self):
        a = write([thr("ft", 0.8, 71, 54, 17)])
        bad = thr("ft", 0.8, 71, 54, 17); del bad["hits"]
        self.assertEqual(run([a, write([bad])]), 2)
        for v in (True, 1.5, -1, "3"):
            r = thr("ft", 0.8, 71, 54, 17); r["hits"] = v
            self.assertEqual(run([a, write([r])]), 2, v)

    def test_nan_exit_2(self):
        a = write([thr("ft", 0.8, 71, 54, 17)])
        self.assertEqual(run([a, write([], raw='{"kind":"threshold","arm":"ft","threshold":NaN,"probes":1,"hits":1,"correct_hits":1,"false_hits":0}')]), 2)

    def test_duplicate_threshold_exit_2(self):
        a = write([thr("ft", 0.8, 71, 54, 17)]); b = write([thr("ft", 0.8, 71, 54, 17), thr("ft", 0.8, 70, 54, 16)])
        self.assertEqual(run([a, b]), 2)

    def test_two_batches_exit_2(self):
        a = write([thr("ft", 0.8, 71, 54, 17)]); b = write([{"kind": "batch"}, thr("ft", 0.8, 71, 54, 17), {"kind": "batch"}])
        self.assertEqual(run([a, b]), 2)

    def test_out_aliases_exit_2_and_preserve_inputs(self):
        import os
        a = write([thr("ft", 0.8, 71, 54, 17)]); b = write([thr("ft", 0.8, 71, 54, 17)])
        before = (Path(a).read_bytes(), Path(b).read_bytes())
        link = a + ".lnk"; os.symlink(a, link)
        hard = b + ".hard"; os.link(b, hard)
        for out in (a, b, link, hard):
            self.assertEqual(run([a, b, "--out", out]), 2, out)
        self.assertEqual((Path(a).read_bytes(), Path(b).read_bytes()), before)

    def test_out_existing_file_refused_new_file_ok(self):
        a = write([thr("ft", 0.8, 71, 54, 17)]); b = write([thr("ft", 0.8, 71, 54, 17)])
        existing = write([])
        self.assertEqual(run([a, b, "--out", existing]), 2)
        fresh = existing + ".new"
        self.assertEqual(run([a, b, "--out", fresh]), 0)
        self.assertIn("PASS", Path(fresh).read_text())

    def test_negative_tol_exit_2(self):
        a = write([thr("ft", 0.8, 71, 54, 17)]); b = write([thr("ft", 0.8, 71, 54, 17)])
        self.assertEqual(run([a, b, "--tol", "-1"]), 2)



class RoundFourEdgeTests(unittest.TestCase):
    def test_invalid_utf8_is_exit_2_not_a_traceback(self):
        a = write([thr("ft", 0.8, 1, 1, 0)]); f = tempfile.NamedTemporaryFile("wb", suffix=".jsonl", delete=False); f.write(b'{"kind":"batch","x":"\xff\xfe"}\n'); f.close()
        self.assertEqual(run([a, f.name]), 2); self.assertEqual(run([f.name, a]), 2)

    def test_huge_or_non_finite_threshold_is_exit_2(self):
        a = write([thr("ft", 0.8, 1, 1, 0)])
        for raw in ('{"kind":"threshold","arm":"ft","threshold":1e999,"probes":1,"hits":1,"correct_hits":1,"false_hits":0}',
                    '{"kind":"threshold","arm":"ft","threshold":' + "9" * 500 + ',"probes":1,"hits":1,"correct_hits":1,"false_hits":0}',
                    '{"kind":"threshold","arm":"ft","threshold":NaN,"probes":1,"hits":1,"correct_hits":1,"false_hits":0}'):
            with self.subTest(raw=raw[:60]):
                b = write([], raw); self.assertEqual(run([a, b]), 2); self.assertEqual(run([b, a]), 2)

    def test_report_is_written_before_pass_is_printed(self):
        a = write([thr("ft", 0.8, 1, 1, 0)]); b = write([thr("ft", 0.8, 1, 1, 0)])
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = rc.main([a, b, "--out", str(Path(tempfile.mkdtemp()) / "no-such-dir" / "r.md")])
        self.assertEqual(code, 2); self.assertNotIn("PASS", out.getvalue()); self.assertEqual(out.getvalue(), "")

    def test_report_exists_whenever_pass_was_printed(self):
        a = write([thr("ft", 0.8, 1, 1, 0)]); b = write([thr("ft", 0.8, 1, 1, 0)]); o = Path(tempfile.mkdtemp()) / "r.md"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = rc.main([a, b, "--out", str(o)])
        self.assertEqual(code, 0); self.assertIn("PASS", out.getvalue()); self.assertIn("PASS", o.read_text())

    def test_existing_report_and_dangling_symlink_out_refused(self):
        a = write([thr("ft", 0.8, 1, 1, 0)]); b = write([thr("ft", 0.8, 1, 1, 0)]); d = Path(tempfile.mkdtemp())
        (d / "r.md").write_text("keep"); self.assertEqual(run([a, b, "--out", str(d / "r.md")]), 2); self.assertEqual((d / "r.md").read_text(), "keep")
        (d / "dangling.md").symlink_to(d / "nowhere"); self.assertEqual(run([a, b, "--out", str(d / "dangling.md")]), 2); self.assertFalse((d / "nowhere").exists())


class SurrogateTests(unittest.TestCase):
    ROW = '{"kind":"threshold","arm":"ft\\ud800","threshold":0.8,"probes":1,"hits":1,"correct_hits":1,"false_hits":0}'

    def test_unpaired_surrogate_is_exit_2_and_creates_no_report(self):
        a = write([], self.ROW); b = write([], self.ROW); o = Path(tempfile.mkdtemp()) / "r.md"
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = rc.main([a, b, "--out", str(o)])
        self.assertEqual(code, 2); self.assertEqual(out.getvalue(), ""); self.assertFalse(o.exists(), "no (empty) report may be left behind"); self.assertIn("UTF-8", err.getvalue())

    def test_unpaired_surrogate_without_out_is_exit_2_and_prints_no_verdict(self):
        a = write([], self.ROW); b = write([], self.ROW); out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = rc.main([a, b])
        self.assertEqual(code, 2); self.assertEqual(out.getvalue(), "")

if __name__ == "__main__":
    unittest.main()
