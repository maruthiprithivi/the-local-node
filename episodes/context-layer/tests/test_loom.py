"""Offline checks for the loom adapter: an in-memory fake of the Loom HTTP operations the adapter uses.
No server, no network. It checks the mapping and the read back rule, not Loom itself (that is the sandbox smoke run)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from ctxlayer import adapters, runner, workload
from ctxlayer.loom_adapter import Loom, LoomError


class FakeLoom:
    """Just enough of memory.set / delete / clear / list / search, keyed like the real one."""
    def __init__(self):
        self.rows = {}   # (user_id, key) -> value
        self.ops = []
        self.namespaces = set()

    def __call__(self, op, body):
        self.ops.append(op)
        u = body.get("user_id")
        self.namespaces.add(body["namespace"])
        if op == "memory.set":
            self.rows[(u, body["memory_key"])] = body["value"]; return {"ok": True}
        if op == "memory.delete":
            found = self.rows.pop((u, body["memory_key"]), None) is not None; return {"found": found, "tombstoned": found}
        if op == "memory.clear":
            if body["confirm_subject"] != u:
                raise LoomError("400 confirm_subject")
            for k in [k for k in self.rows if k[0] == u]:
                del self.rows[k]
            return {"total": 1}
        if op == "memory.list":
            es = [{"memory_key": k[1], "value": v, "user_id": u} for k, v in sorted(self.rows.items()) if k[0] == u]
            return {"entries": es, "truncated": False}
        if op == "memory.search":
            assert body["read_scope"] == "own_user" and body["user_id"]
            hits = [{"memory_key": k[1], "content_excerpt": f'"{v}" (#{k[1]})'} for k, v in sorted(self.rows.items()) if k[0] == u]
            return {"results": hits[:body["limit"]]}
        raise AssertionError(op)


class LoomAdapterOffline(unittest.TestCase):
    def test_registered_ready(self):
        b = adapters.get("loom")
        self.assertEqual((b.status, b.group), (adapters.READY, "memory_layer"))
        self.assertIsInstance(b.make(), Loom)

    def test_read_back_after_delete_and_forget(self):
        f = FakeLoom(); a = Loom(post=f); a.setup()
        a.write("E1", ["access:a", "access:b"]); self.assertEqual(a.read_back("E1"), {"access:a", "access:b"})
        a.revoke("E1", ["access:a"]); self.assertEqual(a.read_back("E1"), {"access:b"})
        a.forget("E1"); self.assertEqual(a.read_back("E1"), set())
        self.assertIn("memory.clear", f.ops)

    def test_namespace_per_entity_by_default_and_shared_on_request(self):
        f = FakeLoom(); a = Loom(post=f); a.setup(); a.write("E1", ["x"]); a.write("E2", ["x"])
        self.assertEqual(len(f.namespaces), 2)
        f2 = FakeLoom(); b = Loom(post=f2); b.setup(); b.mode = "shared"; b.write("E1", ["x"]); b.write("E2", ["x"])
        self.assertEqual(len(f2.namespaces), 1)

    def test_ask_is_scoped_to_the_named_entity_and_capped(self):
        f = FakeLoom(); a = Loom(post=f); a.setup()
        a.write("E1", [f"access:{i}" for i in range(8)]); a.write("E2", ["access:other"])
        got = a.ask("E2", "what can E1 do?", "E1")
        self.assertEqual(len(got), 5)
        self.assertTrue(all(x.startswith("access:") and x != "access:other" for x in got))

    def test_full_workload_read_backs_pass(self):
        f = FakeLoom()
        be = adapters.Backend("loom", "memory_layer", adapters.READY, lambda: Loom(post=f))
        with tempfile.TemporaryDirectory() as d:
            with contextlib.redirect_stdout(io.StringIO()):
                path = runner.run(workload.load(), be, out=d, run_id="loom-t1")
            recs = [json.loads(x) for x in Path(path).read_text().splitlines()]
        rb = [r for r in recs if r["action"] == "read_back"]
        self.assertTrue(all(r["pass"] for r in rb))
        self.assertEqual(len(rb), 23)


if __name__ == "__main__":
    unittest.main()
