"""The embedder switch: hash stays byte for byte what it was, a cached model's vectors can be swapped in, and a missing text is loud."""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "daily"))

from ctxlayer import adapters, embedder, pgvector_adapter, workload  # noqa: E402
from ctxlayer.adapters import Backend  # noqa: E402
from ctxlayer.runner import run as run_workload  # noqa: E402
import build_embed_inputs as bei  # noqa: E402
import embed as embed_tool  # noqa: E402


_real_stdout = sys.stdout


def setUpModule():
    sys.stdout = open(os.devnull, "w")     # the tools print a summary line; keep the test output clean


def tearDownModule():
    sys.stdout.close(); sys.stdout = _real_stdout


def legacy_embed(text, DIM=64):
    """The embed() of the 4 Dec batch, copied verbatim, as the reference."""
    v = [0.0] * DIM
    for tok in text.lower().replace("_", " ").replace(":", " ").split():
        h = int.from_bytes(hashlib.sha256(tok.encode()).digest()[:4], "big")
        v[h % DIM] += 1.0 if (h >> 8) & 1 else -1.0
    n = sum(x * x for x in v) ** 0.5 or 1.0
    return "[" + ",".join(f"{x / n:.6f}" for x in v) + "]"


def make_cache(folder, rows, dim=8):
    inp = Path(folder) / "inputs.jsonl"
    inp.write_text("".join(json.dumps({"key": embedder.text_key(r, t), "role": r, "text": t}) + "\n" for r, t in rows))
    out = Path(folder) / "cache"
    embed_tool.main(["--inputs", str(inp), "--out", str(out), "--revision", "none", "--fake-dim", str(dim)])
    return inp, out


class HashMode(unittest.TestCase):
    def test_hash_embedding_is_unchanged(self):
        for t in ["a b", "app:github", "What can W10001 access?", "grp:eng_all", ""]:
            self.assertEqual(pgvector_adapter.embed(t), legacy_embed(t))
            self.assertEqual(pgvector_adapter.embed(t, "query"), legacy_embed(t))   # role is ignored by the hash embedder

    def test_default_schema_text_is_unchanged_and_resizes(self):
        for name in ("schema.sql", "schema_hnsw.sql"):
            self.assertEqual(pgvector_adapter.schema_sql(name, 64), (pgvector_adapter.BACKEND_DIR / name).read_text())
            big = pgvector_adapter.schema_sql(name, 1024)
            self.assertIn("vector(1024)", big)
            self.assertNotIn("vector(64)", big)

    def test_schema_with_two_vector_columns_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "s.sql").write_text("a vector(64), b vector(64)")
            with mock.patch.object(pgvector_adapter, "BACKEND_DIR", Path(d)):
                with self.assertRaises(ValueError):
                    pgvector_adapter.schema_sql("s.sql", 1024)


class ColumnType(unittest.TestCase):
    def test_vector_up_to_2000_halfvec_above(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("CTXLAYER_PG_VECTOR_TYPE", None)
            self.assertEqual([embedder.column_type(d) for d in (64, 1024, 2000, 2001, 2560)], ["vector", "vector", "vector", "halfvec", "halfvec"])
            os.environ["CTXLAYER_PG_VECTOR_TYPE"] = "halfvec"
            self.assertEqual(embedder.column_type(64), "halfvec")
            os.environ["CTXLAYER_PG_VECTOR_TYPE"] = "bogus"
            with self.assertRaises(SystemExit):
                embedder.column_type(64)

    def test_halfvec_schema_switches_type_and_hnsw_operator_class(self):
        h = pgvector_adapter.schema_sql("schema_hnsw.sql", 2560, "halfvec")
        self.assertIn("halfvec(2560)", h)
        self.assertIn("halfvec_cosine_ops", h)
        self.assertNotIn(" vector_cosine_ops", h)
        self.assertIn("vector_cosine_ops", pgvector_adapter.schema_sql("schema_hnsw.sql", 1024))

    def test_adapter_casts_to_halfvec_for_a_2560_dim_cache(self):
        sent = []

        class C:
            def execute(s, q, a=()):
                sent.append(q)

                class R:
                    def fetchall(s): return []
                return R()

        with tempfile.TemporaryDirectory() as d:
            _, cache = make_cache(d, [("document", "app:github"), ("query", "q")], dim=2560)
            with mock.patch.dict(os.environ, {"CTXLAYER_EMBEDDER": "cache", "CTXLAYER_EMBED_CACHE": str(cache)}):
                os.environ.pop("CTXLAYER_PG_VECTOR_TYPE", None)
                a = pgvector_adapter.PgVector(connect=C)
                a.setup(); a.write("W1", ["app:github"]); a.ask("W1", "q", "W1")
        self.assertTrue(any("halfvec(2560)" in q for q in sent))
        self.assertTrue(any("::halfvec" in q for q in sent if q.startswith("INSERT")))
        self.assertTrue(any("::halfvec" in q for q in sent if "ORDER BY" in q))


class CacheMode(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.rows = [("document", "app:github"), ("document", "grp:eng"), ("query", "app:github"), ("query", "What can W10001 access?")]
        self.inp, self.cache = make_cache(self.tmp.name, self.rows)

    def tearDown(self):
        self.tmp.cleanup()

    def test_lookup_dim_and_role_split(self):
        c = embedder.CacheEmbedder(self.cache)
        self.assertEqual(c.dim, 8)
        self.assertEqual(len(c.vector("app:github", "document")), 8)
        self.assertNotEqual(c.vector("app:github", "document"), c.vector("app:github", "query"))   # same text, two roles, two vectors
        self.assertTrue(c.embed("grp:eng").startswith("[") and c.embed("grp:eng").count(",") == 7)

    def test_missing_text_is_loud_never_a_fallback(self):
        c = embedder.CacheEmbedder(self.cache)
        with self.assertRaises(embedder.MissingEmbedding):
            c.embed("app:never_embedded", "document")
        with self.assertRaises(embedder.MissingEmbedding):
            c.embed("grp:eng", "query")        # present as a document only

    def test_verify_passes_then_catches_tampering(self):
        self.assertEqual(embedder.verify(self.cache, self.inp, expect_dim=8), [])
        self.assertTrue(any("revision" in p for p in embedder.verify(self.cache, self.inp, revision="a" * 40)))
        self.assertTrue(any("dim" in p for p in embedder.verify(self.cache, self.inp, expect_dim=1024)))
        v = self.cache / embedder.VECTORS
        raw = bytearray(v.read_bytes()); raw[0] ^= 0xFF; v.write_bytes(bytes(raw))
        self.assertTrue(any("vectors.f32 sha256" in p for p in embedder.verify(self.cache, self.inp)))

    def test_verify_catches_a_different_inputs_file(self):
        other = Path(self.tmp.name) / "other.jsonl"
        other.write_text(self.inp.read_text() + json.dumps({"key": embedder.text_key("document", "x"), "role": "document", "text": "x"}) + "\n")
        self.assertTrue(any("inputs sha256" in p for p in embedder.verify(self.cache, other)))

    def test_inputs_key_that_does_not_match_its_text_is_refused(self):
        bad = Path(self.tmp.name) / "bad.jsonl"
        bad.write_text(json.dumps({"key": "0" * 64, "role": "document", "text": "x"}) + "\n")
        with self.assertRaises(ValueError):
            embedder.read_inputs(bad)

    def test_adapter_uses_cache_with_roles_and_resizes_schema(self):
        sent = []

        class C:
            def execute(s, q, a=()):
                sent.append((q, a))

                class R:
                    def fetchall(s): return []
                return R()

            def close(s): pass

        env = {"CTXLAYER_EMBEDDER": "cache", "CTXLAYER_EMBED_CACHE": str(self.cache)}
        with mock.patch.dict(os.environ, env):
            a = pgvector_adapter.PgVector(connect=C)
            a.setup()
            self.assertTrue(any("vector(8)" in q for q, _ in sent))
            a.write("W1", ["app:github"])
            a.ask("W1", "What can W10001 access?", "W1")
            ins = [x for x in sent if x[0].startswith("INSERT")][0][1][2]
            sel = [x for x in sent if "ORDER BY" in x[0]][0][1][1]
            c = embedder.CacheEmbedder(self.cache)
            self.assertEqual(ins, c.embed("app:github", "document"))
            self.assertEqual(sel, c.embed("What can W10001 access?", "query"))
            with self.assertRaises(embedder.MissingEmbedding):
                a.write("W1", ["app:not_in_the_cache"])

    def test_cache_mode_without_a_folder_stops(self):
        with mock.patch.dict(os.environ, {"CTXLAYER_EMBEDDER": "cache"}, clear=False):
            os.environ.pop("CTXLAYER_EMBED_CACHE", None)
            with self.assertRaises(SystemExit):
                embedder.get()


class EmbedTool(unittest.TestCase):
    def test_snapshot_folder_must_be_named_by_the_pinned_revision(self):
        with tempfile.TemporaryDirectory() as d:
            inp, _ = make_cache(d, [("document", "x")])
            wrong = Path(d) / ("b" * 40); wrong.mkdir()
            with self.assertRaises(SystemExit) as cm:
                embed_tool.main(["--inputs", str(inp), "--out", str(Path(d) / "o2"), "--model-dir", str(wrong), "--revision", "a" * 40])
            self.assertIn("STOP", str(cm.exception))
            self.assertFalse((Path(d) / "o2").exists())    # nothing written

    def test_manifest_records_what_a_reviewer_needs(self):
        with tempfile.TemporaryDirectory() as d:
            _, out = make_cache(d, [("document", "x"), ("query", "x")], dim=16)
            m = json.loads((out / embedder.MANIFEST).read_text())
            for k in ("model", "revision", "dim", "n", "inputs_sha256", "keys_sha256", "vectors_sha256", "embed_wall_s", "total_wall_s",
                      "peak_rss_bytes_process", "peak_gpu_memory", "prompts", "compute_dtype", "truncated_dim", "n_documents", "n_queries"):
                self.assertIn(k, m)
            self.assertEqual((m["n"], m["dim"], m["truncated_dim"]), (2, 16, None))


class InputsAreComplete(unittest.TestCase):
    """Every (role, text) the adapter embeds while a workload runs must be in the set tools/build_embed_inputs.py lists."""

    def run_and_record(self, path):
        seen = set()

        class Rec(embedder.HashEmbedder):
            def embed(s, text, role="document"):
                seen.add((role, text))
                return super().embed(text, role)

        class FakeDb:
            rows = set()

            def execute(s, q, a=()):
                class R:
                    def __init__(s, r): s.r = r
                    def fetchall(s): return s.r
                if q.startswith("INSERT"): s.rows.add((a[0], a[1]))
                elif "fact = ANY" in q: s.rows.difference_update({(a[0], f) for f in a[1]})
                elif q.startswith("DELETE"): s.rows.difference_update({r for r in s.rows if r[0] == a[0]})
                elif q.startswith("SELECT"): return R([(f,) for e, f in s.rows if e == a[0]])
                return R([])

            def close(s): pass

        class Fake(pgvector_adapter.PgVector):
            def measure(s): return {}
            def final_storage(s): return {}

        FakeDb.rows = set()
        be = Backend("pgvector", "search_vector", "ready", lambda: Fake(connect=FakeDb))
        with mock.patch.object(embedder, "get", lambda: Rec()), tempfile.TemporaryDirectory() as d:
            run_workload(workload.load(path) if path else workload.load(), be, None, d, "t")
        return seen

    def check(self, path):
        seen = self.run_and_record(path)
        docs, qs, _ = bei.workload_texts(path)
        want = {("document", t) for t in docs} | {("query", t) for t in qs}
        self.assertTrue(seen)
        self.assertEqual(seen, want)

    def test_synthetic_workload(self):
        self.check(None)

    def test_hr_and_fleet_fixtures(self):
        for kind in ("hr-idp", "fleet"):
            self.check(ROOT / "daily" / "fixtures" / f"{kind}-seed7" / "workload.yaml")

    def test_scale_points_use_the_shared_generator(self):
        import storage_scale as ss
        rng, people = ss.scale_people(1000, 7)
        self.assertEqual(sum(len(v) for v in people.values()), 8468)           # the 4 Dec batch's 1,000 person row count
        docs, qs, occ = bei.scale_texts(1000, 7, 100)
        self.assertEqual(docs, {f for fs in people.values() for f in fs})
        self.assertEqual(qs, {ss.scale_question(w) for w in ss.scale_sample(rng, people, 100)})
        self.assertEqual(len(qs), 100)
        self.assertEqual(bei.scale_texts(1000, 7, 100)[:2], (docs, qs))        # deterministic

    def test_inputs_file_is_sorted_unique_and_keyed(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "i.jsonl"
            bei.main(["--out", str(out), "--seeds", "7", "--scale", "1000"])
            rows = embedder.read_inputs(out)                                   # recomputes every key
            self.assertEqual(len({r["key"] for r in rows}), len(rows))
            self.assertEqual([r["role"] for r in rows], sorted(r["role"] for r in rows))
            counts = json.loads(Path(str(out) + ".counts.json").read_text())
            self.assertEqual(counts["total"], len(rows))


class CostWording(unittest.TestCase):
    def test_gpu_wording_follows_the_embedder(self):
        import report_daily
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "stock").mkdir()
            (Path(d) / "stock" / "meta.txt").write_text('embedder: {"dim": 64, "embedder": "hash"}\n')
            self.assertIn("harness makes no model", report_daily.gpu_api_text(d))
            (Path(d) / "stock" / "meta.txt").write_text('embedder: {"dim": 1024, "embedder": "cache"}\n')
            t = report_daily.gpu_api_text(d)
            self.assertIn("manifest", t)
            self.assertNotIn("harness makes no model", t)


if __name__ == "__main__":
    unittest.main()
