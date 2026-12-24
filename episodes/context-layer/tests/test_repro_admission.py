"""BL-0214 repro script: every admission refusal must happen with ZERO docker calls (the sandbox puts only a fake docker on PATH and records every call)."""
import unittest
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parent))
from repro_harness import Sandbox


class Base(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox(); self.addCleanup(self.sb.cleanup)

    def refused(self, rc_expected, **env):
        rc, out = self.sb.run(**env)
        self.assertEqual(rc, rc_expected, out)
        return out


class AdmissionInputs(Base):
    def test_bad_numbers_refused_without_docker(self):
        for k, v in (("PORT", "x"), ("TOL", "-1"), ("TOL", "1.5"), ("GUARD_INTERVAL", "0"), ("GUARD_INTERVAL", "abc")):
            with self.subTest(k=k, v=v):
                self.refused(2, **{k: v, "OUT": str(self.sb.tmp / ("o" + k + v))})
                self.assertEqual(self.sb.docker_log(), [])

    def test_existing_out_refused_and_untouched(self):
        d = self.sb.tmp / "taken"; d.mkdir(); (d / "keep.txt").write_text("evidence")
        self.refused(2, OUT=d)
        self.assertEqual((d / "keep.txt").read_text(), "evidence"); self.assertEqual(sorted(p.name for p in d.iterdir()), ["keep.txt"])
        e = self.sb.tmp / "empty"; e.mkdir()
        self.refused(2, OUT=e)                                   # even an empty existing dir: OUT is claimed atomically, so it must be new
        self.assertEqual(self.sb.docker_log(), [])

    def test_out_inside_recorded_evidence_refused(self):
        from repro_harness import KIT
        self.refused(2, OUT=KIT / "evidence/redis-cache/live-20261207/sub")
        self.assertFalse((KIT / "evidence/redis-cache/live-20261207/sub").exists()); self.assertEqual(self.sb.docker_log(), [])


class AdmissionLoad(Base):
    def test_load_boundary_85_start(self):
        self.sb.set_load(85); self.refused(3); self.assertEqual(self.sb.docker_log(), [])
        self.sb.cleanup(); self.sb = Sandbox(); self.addCleanup(self.sb.cleanup)
        self.sb.set_load(84); self.refused(0)

    def test_memory_boundary_85_start(self):
        self.refused(3, FAKE_MEM_PCT=85); self.assertEqual(self.sb.docker_log(), [])
        sb2 = Sandbox(); self.addCleanup(sb2.cleanup)
        rc, out = sb2.run(FAKE_MEM_PCT=84); self.assertEqual(rc, 0, out)

    def test_unreadable_load_fails_closed(self):
        self.sb.loadavg.write_text("garbage\n"); self.refused(5); self.assertEqual(self.sb.docker_log(), [])
        self.sb.loadavg.unlink(); self.refused(5, OUT=self.sb.tmp / "o2"); self.assertEqual(self.sb.docker_log(), [])


class AdmissionThermal(Base):
    def test_thermal_boundary_85c(self):
        self.sb.zone("thermal_zone0", 85000); self.refused(4); self.assertEqual(self.sb.docker_log(), [])
        sb2 = Sandbox(); self.addCleanup(sb2.cleanup); sb2.zone("thermal_zone0", 84999)
        rc, out = sb2.run(); self.assertEqual(rc, 0, out)

    def test_zone_without_temp_file_fails_closed(self):
        self.sb.zone("thermal_zone1")                              # exists, no readable temp: the other zone being cool must not hide it
        self.refused(5); self.assertEqual(self.sb.docker_log(), [])

    def test_non_numeric_temp_fails_closed(self):
        self.sb.zone("thermal_zone1", None); (self.sb.thermal / "thermal_zone1" / "temp").write_text("n/a")
        self.refused(5); self.assertEqual(self.sb.docker_log(), [])

    def test_hottest_zone_counts(self):
        self.sb.zone("thermal_zone1", 90000); self.refused(4)

    def test_no_zones_fail_closed_unless_allowed(self):
        import shutil
        shutil.rmtree(self.sb.thermal); self.sb.thermal.mkdir()
        self.refused(5); self.assertEqual(self.sb.docker_log(), [])
        self.refused(0, ALLOW_NO_THERMAL=1, OUT=self.sb.tmp / "o2")


class AdmissionDocker(Base):
    def only_context_calls(self):
        self.assertTrue(all(l.startswith("context ") for l in self.sb.docker_log()), self.sb.docker_log())

    def test_docker_host_env_refused_without_any_docker_call(self):
        self.refused(2, DOCKER_HOST="tcp://10.0.0.5:2375"); self.assertEqual(self.sb.docker_log(), [])

    def test_docker_context_env_refused_without_any_docker_call(self):
        self.refused(2, DOCKER_CONTEXT="remote"); self.assertEqual(self.sb.docker_log(), [])

    def test_non_default_context_refused(self):
        self.refused(2, FAKE_CONTEXT="remote"); self.only_context_calls()

    def test_non_unix_endpoint_refused(self):
        self.refused(2, FAKE_ENDPOINT="tcp://10.0.0.5:2375"); self.only_context_calls()

    def test_every_docker_call_after_the_probe_is_pinned_to_the_local_socket(self):
        rc, out = self.sb.run(); self.assertEqual(rc, 0, out)
        hosts = (self.sb.state / "hosts.log").read_text().split()
        self.assertTrue(hosts and set(hosts) == {"unix://" + str(self.sb.state) + "/fake-docker.sock"}, hosts)


class AdmissionRound5(Base):
    def test_test_hooks_need_the_explicit_switch(self):
        for i, h in enumerate(("LOADAVG_FILE", "THERMAL_ROOT", "MANIFEST", "UNIT_ENV_PASS")):
            with self.subTest(hook=h):
                rc, out = self.sb.run(BL0214_TEST_HOOKS=0, OUT=self.sb.tmp / f"o{i}"); self.assertEqual(rc, 2, out); self.assertIn("test hook", out); self.assertEqual(self.sb.docker_log(), [])

    def test_bad_deadlines_refused(self):
        for k in ("LAUNCH_DEADLINE", "READY_DEADLINE", "PULL_DEADLINE", "DOCKER_CALL_TIMEOUT"):
            with self.subTest(k=k):
                rc, out = self.sb.run(OUT=self.sb.tmp / ("o" + k), **{k: "0"}); self.assertEqual(rc, 2, out); self.assertEqual(self.sb.docker_log(), [])

    def test_malformed_memory_fields_fail_closed_before_any_docker_call(self):
        bad = ("Mem: 12x 0 0 0 0 500", "Mem: 1000 500 400 0 100 2000", "Mem: 0 0 0 0 0 0", "Mem: 1000 500 400 0 100", "Mem: 1000 500 400 0 100 15abc", "Swap: 1 1 1", "nothing here")
        for i, raw in enumerate(bad):
            with self.subTest(raw=raw):
                rc, out = self.sb.run(FAKE_FREE_RAW=raw, OUT=self.sb.tmp / f"m{i}"); self.assertEqual(rc, 5, out); self.assertEqual(self.sb.docker_log(), [])

    def test_memory_boundary_through_the_free_fields(self):
        rc, out = self.sb.run(FAKE_FREE_RAW="Mem: 1000 500 400 0 100 150", OUT=self.sb.tmp / "a"); self.assertEqual(rc, 3, out)      # 85% used
        rc, out = self.sb.run(FAKE_FREE_RAW="Mem: 1000 500 400 0 100 160", OUT=self.sb.tmp / "b"); self.assertEqual(rc, 0, out)      # 84% used

    def test_invalid_cpu_count_fails_closed(self):
        for i, v in enumerate(("0", "abc", "-4", "1.5")):
            with self.subTest(v=v):
                rc, out = self.sb.run(FAKE_NPROC_OUT=v, OUT=self.sb.tmp / f"n{i}"); self.assertEqual(rc, 5, out); self.assertEqual(self.sb.docker_log(), [])

    def test_stalled_docker_admission_call_is_bounded(self):
        import time; t = time.time()
        rc, out = self.sb.run(FAKE_STALL="context", DOCKER_CALL_TIMEOUT=2); self.assertEqual(rc, 2, out)
        self.assertLess(time.time() - t, 20); self.assertTrue(all(l.startswith("context ") for l in self.sb.docker_log())); self.assertFalse(self.sb.worker_alive())


if __name__ == "__main__":
    unittest.main()
