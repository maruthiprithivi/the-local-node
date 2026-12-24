"""BL-0214 repro script: the guard must cut a stage partway (pip, model fetch, unit tests, image pull, the run), at the exact 95% / 85 C boundaries."""
import time, unittest
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parent))
from repro_harness import Sandbox


class Base(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox(); self.addCleanup(self.sb.cleanup)


class RunBoundaries(Base):
    def test_load_94_continues_95_cuts(self):
        rc, out = self.sb.run(FAKE_WORKER="set_load", FAKE_NEWLOAD="9.4"); self.assertEqual(rc, 0, out)
        sb2 = Sandbox(); self.addCleanup(sb2.cleanup)
        rc, out = sb2.run(FAKE_WORKER="set_load", FAKE_NEWLOAD="9.5"); self.assertEqual(rc, 3, out)
        self.assertIn("GUARD TRIP", out); self.assertFalse(sb2.worker_alive()); self.assertEqual(sb2.containers(), [])

    def test_memory_94_continues_95_cuts(self):
        rc, out = self.sb.run(FAKE_WORKER="set_mem", FAKE_NEWMEM="94"); self.assertEqual(rc, 0, out)
        sb2 = Sandbox(); self.addCleanup(sb2.cleanup)
        rc, out = sb2.run(FAKE_WORKER="set_mem", FAKE_NEWMEM="95"); self.assertEqual(rc, 3, out); self.assertEqual(sb2.containers(), [])

    def test_temperature_84_continues_85_cuts(self):
        rc, out = self.sb.run(FAKE_WORKER="set_temp", FAKE_NEWTEMP="84999"); self.assertEqual(rc, 0, out)
        sb2 = Sandbox(); self.addCleanup(sb2.cleanup)
        rc, out = sb2.run(FAKE_WORKER="set_temp", FAKE_NEWTEMP="85000"); self.assertEqual(rc, 4, out); self.assertEqual(sb2.containers(), [])

    def test_unreadable_measurement_mid_run_fails_closed(self):
        p = self.sb.start(FAKE_WORKER="idle"); self.assertTrue(self.sb.wait_for("worker.started"))
        self.sb.loadavg.write_text("garbage\n")
        out, _ = p.communicate(timeout=60); self.assertEqual(p.returncode, 5, out); self.assertFalse(self.sb.worker_alive()); self.assertEqual(self.sb.containers(), [])

    def test_thermal_zone_losing_its_reading_mid_run_fails_closed(self):
        p = self.sb.start(FAKE_WORKER="idle"); self.assertTrue(self.sb.wait_for("worker.started"))
        (self.sb.thermal / "thermal_zone0" / "temp").unlink()
        out, _ = p.communicate(timeout=60); self.assertEqual(p.returncode, 5, out); self.assertFalse(self.sb.worker_alive())

    def test_cut_is_prompt_and_only_our_group(self):
        by = self.sb.spawn_bystander()
        p = self.sb.start(FAKE_WORKER="idle"); self.assertTrue(self.sb.wait_for("worker.started")); self.sb.set_load(99)
        t = time.time(); out, _ = p.communicate(timeout=60)
        self.assertEqual(p.returncode, 3, out); self.assertLess(time.time() - t, 15); self.assertIsNone(by.poll(), "bystander with a matching command line must survive")

    def test_cut_takes_the_whole_process_group_not_just_the_leader(self):
        p = self.sb.start(FAKE_WORKER="child"); self.assertTrue(self.sb.wait_for("worker.started")); self.sb.set_load(99)
        out, _ = p.communicate(timeout=60); self.assertEqual(p.returncode, 3, out); self.assertFalse(self.sb.worker_alive(), "grandchild must be cut with the group")

    def test_term_ignoring_worker_is_escalated_to_kill(self):
        p = self.sb.start(FAKE_WORKER="ignore_term"); self.assertTrue(self.sb.wait_for("worker.started")); self.sb.set_load(99)
        out, _ = p.communicate(timeout=60)
        self.assertEqual(p.returncode, 3, out); self.assertFalse(self.sb.worker_alive()); self.assertEqual(self.sb.containers(), [])

    def test_run_failure_exit_7_and_container_removed(self):
        rc, out = self.sb.run(FAKE_WORKER="fail"); self.assertEqual(rc, 7, out); self.assertEqual(self.sb.containers(), [])


class StageCuts(Base):
    """The load guard is checked DURING pip, the model fetch, the unit tests and the image pull, not only at stage start."""
    def check(self, rc_expected=3, **env):
        rc, out = self.sb.run(**env)
        self.assertEqual(rc, rc_expected, out); self.assertIn("GUARD TRIP", out); self.assertFalse(self.sb.worker_alive(), "stage process must be gone")
        self.assertFalse(any(l.startswith("run ") for l in self.sb.docker_log()), "no container may be launched after a stage cut")
        self.assertEqual(self.sb.containers(), [])

    def test_pip_cut(self):
        self.check(FAKE_SLOW="pip")

    def test_model_fetch_cut(self):
        self.check(FAKE_SLOW="fetch", SNAPSHOT="")

    def test_unit_tests_cut(self):
        self.check(FAKE_SLOW="unit", RUN_UNIT="1")

    def test_image_pull_cut(self):
        self.check(FAKE_SLOW="pull", FAKE_NO_IMAGE="1")

    def test_stage_failures_have_their_own_exit_codes(self):
        rc, out = self.sb.run(FAKE_PIP_RC=1); self.assertEqual(rc, 5, out)
        sb2 = Sandbox(); self.addCleanup(sb2.cleanup)
        rc, out = sb2.run(FAKE_UNIT_RC=1, RUN_UNIT="1"); self.assertEqual(rc, 8, out)


class StragglersAndDeadlines(Base):
    def test_members_left_behind_by_an_exited_leader_are_killed(self):
        p = self.sb.start(FAKE_WORKER="leader_exits"); self.assertTrue(self.sb.wait_for("worker.started")); self.sb.set_load(99)
        out, _ = p.communicate(timeout=60); self.assertEqual(p.returncode, 3, out); self.assertFalse(self.sb.worker_alive(), "TERM-ignoring member of an exited leader must still be killed")

    def check_deadline(self, **env):
        import time; t = time.time()
        rc, out = self.sb.run(LAUNCH_DEADLINE=3, READY_DEADLINE=3, **env)
        self.assertEqual(rc, 9, out); self.assertIn("DEADLINE", out); self.assertLess(time.time() - t, 30)
        self.assertFalse(self.sb.worker_alive(), "stalled docker client must be gone"); self.assertEqual(self.sb.containers(), [], "own container removed")
        self.assertFalse((self.sb.state / "worker.started").exists(), "the live run must never start")
        return out

    def test_stalled_docker_run_hits_the_deadline_and_container_is_removed_via_cidfile(self):
        self.check_deadline(FAKE_STALL="run")
        self.assertTrue(any(l.startswith("rm -f -v cid-") for l in self.sb.docker_log()))

    def test_stalled_docker_run_before_cidfile_is_cleaned_up_by_name_and_label(self):
        self.check_deadline(FAKE_STALL="run_nocid")
        self.assertTrue(any(l.startswith("ps -aq") for l in self.sb.docker_log())); self.assertTrue(any(l.startswith("rm -f -v cid-") for l in self.sb.docker_log()))

    def test_stalled_readiness_probe_hits_the_deadline(self):
        self.check_deadline(FAKE_STALL="exec")

    def test_guard_trip_during_readiness_is_cut_not_waited_out(self):
        p = self.sb.start(FAKE_STALL="exec", READY_DEADLINE=60); self.assertTrue(self.sb.wait_for("docker.log"))
        import time; time.sleep(2); self.sb.set_load(99)
        out, _ = p.communicate(timeout=60); self.assertEqual(p.returncode, 3, out); self.assertFalse(self.sb.worker_alive()); self.assertEqual(self.sb.containers(), [])


class NestedUnitRunner(Base):
    def test_unit_runner_starts_from_an_empty_environment(self):
        dump = self.sb.tmp / "unit.env"
        rc, out = self.sb.run(RUN_UNIT=1, FAKE_DUMP_UNIT_ENV=dump, SECRET_PROBE="leak", HF_TOKEN="x", GIT_ASKPASS="y"); self.assertEqual(rc, 0, out)
        env = dict(l.split("=", 1) for l in dump.read_text().splitlines() if "=" in l)
        for k in ("SECRET_PROBE", "HF_TOKEN", "GIT_ASKPASS", "DOCKER_HOST", "DOCKER_CONTEXT", "VENV", "OUT"):
            self.assertNotIn(k, env, k)
        self.assertEqual(env["PATH"], "/usr/local/bin:/usr/bin:/bin")
        for k in ("HOME", "XDG_CONFIG_HOME", "DOCKER_CONFIG", "TMPDIR"):
            self.assertNotIn(str(self.sb.home), env[k], k); self.assertIn("bl0214-repro.", env[k], k)
        self.assertIn("BL0214_STAGE_TAG", env)


if __name__ == "__main__":
    unittest.main()
