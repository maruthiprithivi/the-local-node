"""Daily-use fixtures: the generators are deterministic and messy on purpose, the replay agrees with the simulation's own truth,
every probe points at a real event, and the plan keeps the read-back rule. Offline only; no database."""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ctxlayer import adapters, plan, workload  # noqa: E402


def load_mod(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "daily" / f"{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def load_mod_tools(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


gen = load_mod("gen_jml_exports")
conv = load_mod("exports_to_workload")
fleet = load_mod("fleet_registry")
FIX = ROOT / "daily" / "fixtures"
SEEDS = (7, 11, 13, 17, 19)


class Generator(unittest.TestCase):
    def test_same_seed_same_bytes(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            for d in (a, b):
                subprocess.run([sys.executable, str(ROOT / "daily" / "gen_jml_exports.py"), "--seed", "7", "--out", d], check=True, capture_output=True)
            for n in ("hr_feed.csv", "idp_audit.jsonl", "truth.json"):
                self.assertEqual((Path(a) / n).read_bytes(), (Path(b) / n).read_bytes())

    def test_committed_fixtures_match_a_rebuild(self):
        for s in SEEDS:
            man = json.loads((FIX / f"hr-idp-seed{s}" / "manifest.json").read_text())
            with tempfile.TemporaryDirectory() as d:
                subprocess.run([sys.executable, str(ROOT / "daily" / "gen_jml_exports.py"), "--seed", str(s), "--out", d], check=True, capture_output=True)
                for n, h in man["sha256"].items():
                    import hashlib
                    self.assertEqual(hashlib.sha256((Path(d) / n).read_bytes()).hexdigest(), h, f"seed {s} {n}")

    def test_the_mess_is_really_there(self):
        for s in SEEDS:
            d = FIX / f"hr-idp-seed{s}"
            man = json.loads((d / "manifest.json").read_text())["counts"]
            ev = [json.loads(l) for l in (d / "idp_audit.jsonl").read_text().splitlines()]
            uuids = [e["uuid"] for e in ev]
            self.assertGreater(len(uuids) - len(set(uuids)), 0, "duplicate deliveries")
            self.assertTrue(any(e["outcome"]["result"] == "FAILURE" for e in ev), "failed deprovisioning")
            pub = [e["published"] for e in ev]
            self.assertNotEqual(pub, sorted(pub), "out of order delivery")
            self.assertGreaterEqual(man["transfer"], 6); self.assertGreaterEqual(man["termination"], 4)
            self.assertGreaterEqual(man["contract_end"], 2); self.assertGreaterEqual(man["rehire"], 1)
            self.assertGreaterEqual(man["stuck"], 1); self.assertGreaterEqual(man["retried"], 1)
            self.assertEqual(len(set(man["namesake_pair"])), 2)


class Replay(unittest.TestCase):
    def test_replay_matches_the_simulation_truth(self):
        for s in SEEDS:
            d = FIX / f"hr-idp-seed{s}"
            ents, names, notes = conv.build(d, s)
            v = conv.verify(ents, d / "truth.json", notes)
            self.assertEqual(v["final_state_match"], v["workers"], f"seed {s}: {v['final_differences']}")
            self.assertEqual(v["settled_checkpoints_match"], v["settled_checkpoints"], f"seed {s}")
            self.assertGreater(v["settled_checkpoints"], 50)

    def test_failed_revoke_is_not_applied(self):
        d = FIX / "hr-idp-seed7"
        hr, idp, dups, failed = conv.load(d)
        self.assertTrue(failed and all(e["outcome"]["result"] == "FAILURE" for e in failed))
        self.assertGreater(dups, 0)
        self.assertFalse(any(e["outcome"]["result"] != "SUCCESS" for e in idp))

    def test_orphaned_access_stays_in_the_expected_state(self):
        d = FIX / "hr-idp-seed7"
        wl = workload.load(d / "workload.yaml")
        stuck = json.loads((d / "manifest.json").read_text())["counts"]["stuck_workers"]
        ent = wl.entity(stuck[0])
        last = ent.events[-1]
        self.assertTrue(any(f.startswith(("app:", "grp:")) for f in last.expect_has), "orphaned access must remain expected")


class Workloads(unittest.TestCase):
    def all_paths(self):
        return [FIX / f"hr-idp-seed{s}" / "workload.yaml" for s in SEEDS] + [FIX / f"fleet-seed{s}" / "workload.yaml" for s in SEEDS]

    def test_load_plan_and_read_back_rule(self):
        be = adapters.get("pgvector")
        for p in self.all_paths():
            wl = workload.load(p)
            steps = plan.build(wl, be)
            self.assertTrue(plan.check_read_back_rule(steps), p)

    def test_every_probe_points_at_a_real_event(self):
        for p in self.all_paths():
            wl = workload.load(p)
            for t in wl.traps:
                self.assertTrue(t.tag, f"{p}: trap without a tag")
                for pr in t.probes:
                    kinds = [e.kind for e in wl.entity(pr["entity"]).events]
                    self.assertGreaterEqual(kinds.count(pr["event"]), pr.get("nth", 1), f"{p}: {pr}")

    def test_nth_probe_attaches_to_that_event_only(self):
        wl = workload.load(FIX / "hr-idp-seed7" / "workload.yaml")
        steps = plan.build(wl, adapters.get("pgvector"))
        traps = [s for s in steps if s.action == "trap"]
        probes = sum(len(t.probes) for t in wl.traps)
        self.assertEqual(len(traps), probes, "each probe runs exactly once (no fan-out over repeated events)")

    def test_fleet_replay_equals_simulation(self):
        for s in SEEDS:
            man = json.loads((FIX / f"fleet-seed{s}" / "manifest.json").read_text())
            n = man["entities"]
            self.assertEqual(man["final_state_match"], f"{n}/{n}")

    def test_fleet_names_are_the_pseudonymised_roster(self):
        wl = workload.load(FIX / "fleet-seed7" / "workload.yaml")
        names = {e.name for e in wl.entities}
        self.assertTrue({"Atlas", "Repo Pal", "Repo Hub", "Mailbox", "page-writer"} <= names)


class Adapter(unittest.TestCase):
    def test_named_configs_and_topk(self):
        import os
        from ctxlayer import pgvector_adapter as pg
        old = os.environ.get("CTXLAYER_PG_CONFIG")
        try:
            os.environ["CTXLAYER_PG_CONFIG"] = "topk20"
            self.assertEqual(pg.PgVector().topk, 20)
            os.environ["CTXLAYER_PG_CONFIG"] = "stock"
            self.assertEqual(pg.PgVector().topk, 5)
            os.environ["CTXLAYER_PG_CONFIG"] = "hnsw"
            a = pg.PgVector()
            self.assertIn("hnsw", (pg.BACKEND_DIR / pg.CONFIGS[a.config][0]).read_text().lower())
            os.environ["CTXLAYER_PG_CONFIG"] = "nope"
            with self.assertRaises(SystemExit):
                pg.PgVector()
        finally:
            if old is None:
                os.environ.pop("CTXLAYER_PG_CONFIG", None)
            else:
                os.environ["CTXLAYER_PG_CONFIG"] = old


class ExtraReport(unittest.TestCase):
    def load_report(self):
        return load_mod_tools("report_daily_extra")

    def test_step_latency_heading_follows_meta_mode(self):
        r = self.load_report()
        dsn = r.step_latency_heading("dsn")
        docker = r.step_latency_heading("docker")
        unknown = r.step_latency_heading("unknown")
        self.assertTrue(dsn.startswith("## Step latency in ms"))
        self.assertIn("no container", dsn)
        self.assertIn("local Postgres", dsn)
        self.assertNotIn("container", dsn.replace("no container", ""))
        self.assertIn("client container and database container on the same host network", docker)
        self.assertNotIn("no container", docker)
        self.assertNotIn("container", unknown)
        self.assertNotIn("host network", unknown)

    def test_detect_mode_from_meta_txt(self):
        r = self.load_report()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "stock").mkdir()
            (root / "stock" / "meta.txt").write_text(
                "config: stock\nmode: dsn (your own Postgres; not the pinned container)\npostgres: 17.12\n"
            )
            self.assertEqual(r.detect_mode(root), "dsn")
            (root / "stock" / "meta.txt").write_text(
                "config: stock\ndb image: pgvector/pgvector:0.8.0-pg17\n"
                "db caps: memory 2g cpus 2; no published ports (private docker network)\n"
            )
            self.assertEqual(r.detect_mode(root), "docker")
            (root / "hnsw").mkdir()
            (root / "hnsw" / "meta.txt").write_text("config: hnsw\nmode: dsn (your own Postgres; not the pinned container)\n")
            self.assertEqual(r.detect_mode(root), "unknown")
            self.assertEqual(r.detect_mode(root / "missing"), "unknown")

    def test_committed_batch_heading_matches_dsn_mode(self):
        r = self.load_report()
        batch = ROOT / "evidence" / "pgvector" / "pgvector-20261203T161144Z"
        self.assertEqual(r.detect_mode(batch), "dsn")
        heading = (batch / "extra.md").read_text().splitlines()[2]
        self.assertEqual(heading, r.step_latency_heading("dsn"))




class CostLabels(unittest.TestCase):
    BATCH_RESULTS = ROOT / "evidence" / "pgvector" / "pgvector-20261203T161144Z" / "results.md"

    def test_results_md_uses_whole_host_cpu_labels(self):
        text = self.BATCH_RESULTS.read_text()
        self.assertIn("| host CPU usec (whole host) |", text)
        self.assertIn("host CPU (whole host)", text)
        self.assertIn("client host CPU (whole host)", text)
        self.assertNotIn("container cpu usec", text)
        self.assertNotIn("container CPU", text)
        self.assertNotIn("client container CPU", text)

    def test_report_daily_source_uses_whole_host_cpu_labels(self):
        src = (ROOT / "tools" / "report_daily.py").read_text()
        self.assertIn("host CPU usec (whole host)", src)
        self.assertIn("host CPU (whole host)", src)
        self.assertIn("client host CPU (whole host)", src)
        self.assertNotIn("container cpu usec", src)
        self.assertNotIn("container CPU", src)
        self.assertNotIn("client container CPU", src)




if __name__ == "__main__":
    unittest.main()
