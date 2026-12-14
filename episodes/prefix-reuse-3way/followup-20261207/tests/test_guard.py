import os, subprocess, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); KIT = os.path.dirname(HERE)


class Guard(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        self.w("zone0_temp", "55000\n"); self.w("zone1_temp", "60000\n")
        self.w("meminfo", "MemTotal: 1000 kB\nMemAvailable: 500 kB\n")
        self.w("docker", "#!/bin/bash\necho \"$@\" >> %s/docker.calls\n[ \"$1\" = ps ] && echo abc123\nexit 0\n" % self.t)
        os.chmod(os.path.join(self.t, "docker"), 0o755)

    def w(self, name, text):
        with open(os.path.join(self.t, name), "w") as f:
            f.write(text)

    def run_guard(self, thr="0x0000000000000000", loops=3, **env):
        self.w("nv", "#!/bin/bash\necho %s\n" % thr); os.chmod(os.path.join(self.t, "nv"), 0o755)
        e = dict(os.environ, STOP_MARKER=self.t + "/STOP", GUARD_LOG=self.t + "/guard.log", THERMAL_GLOB=self.t + "/zone*_temp",
                 NVSMI_CMD=self.t + "/nv", MEMINFO=self.t + "/meminfo", DOCKER_CMD=self.t + "/docker", INTERVAL="0.01", MAX_LOOPS=str(loops))
        e.update(env)
        r = subprocess.run(["bash", os.path.join(KIT, "guard.sh")], env=e, capture_output=True, text=True, timeout=30)
        return r.returncode, os.path.exists(self.t + "/STOP"), open(self.t + "/guard.log").read()

    def test_quiet_run_does_not_trip(self):
        rc, stop, log = self.run_guard()
        self.assertEqual((rc, stop), (0, False), log)

    def test_benign_throttle_bit_0x4(self):
        self.assertEqual(self.run_guard(thr="0x0000000000000004")[:2], (0, False))

    def test_temperature_trip_removes_only_labelled_containers(self):
        self.w("zone1_temp", "85000\n")
        rc, stop, log = self.run_guard()
        self.assertEqual((rc, stop), (3, True), log)
        calls = open(self.t + "/docker.calls").read()
        self.assertIn("ps -aq --filter label=pr-fu=1", calls)
        self.assertIn("rm -f abc123", calls)
        self.assertNotIn("stop", calls)

    def test_just_under_limit_is_fine(self):
        self.w("zone1_temp", "84999\n")
        self.assertEqual(self.run_guard()[:2], (0, False))

    def test_throttle_trip(self):
        rc, stop, log = self.run_guard(thr="0x0000000000000020")
        self.assertEqual((rc, stop), (3, True)); self.assertIn("throttle", log)

    def test_memory_95_trip(self):
        self.w("meminfo", "MemTotal: 1000 kB\nMemAvailable: 40 kB\n")
        rc, stop, log = self.run_guard()
        self.assertEqual((rc, stop), (3, True)); self.assertIn("95%", log)

    def test_memory_85_is_only_a_note(self):
        self.w("meminfo", "MemTotal: 1000 kB\nMemAvailable: 100 kB\n")
        rc, stop, log = self.run_guard()
        self.assertEqual((rc, stop), (0, False)); self.assertIn("85%", log)

    def test_blind_sampler_trips(self):
        rc, stop, log = self.run_guard(THERMAL_GLOB=self.t + "/nothing*", BLIND_MAX="3", loops=10)
        self.assertEqual((rc, stop), (3, True)); self.assertIn("blind", log)


if __name__ == "__main__":
    unittest.main()
