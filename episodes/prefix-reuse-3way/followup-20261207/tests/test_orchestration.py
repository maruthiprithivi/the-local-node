"""Runs launch/run_engine.sh and run_all.sh end to end against shims (fake docker/nvidia-smi/systemctl) and mock engines.
Proves the control flow, the isolation flags, the refusals and the cleanup. Says nothing about real engine behaviour."""
import hashlib, json, os, shutil, socket, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); KIT_SRC = os.path.dirname(HERE)


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


class Orch(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        self.kit = os.path.join(self.t, "kit"); shutil.copytree(KIT_SRC, self.kit, ignore=shutil.ignore_patterns("__pycache__", "baseline-bl0031"))
        shutil.copytree(os.path.join(KIT_SRC, "baseline-bl0031"), os.path.join(self.kit, "baseline-bl0031"))
        # fast idle in the copied workload
        wl = os.path.join(self.kit, "workload.jsonl"); rows = [json.loads(l) for l in open(wl)]
        rows[0]["idle_seconds"] = 1
        open(wl, "w").write("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
        self.res = os.path.join(self.t, "res"); os.makedirs(self.res)
        self.model = os.path.join(self.t, "model"); os.makedirs(self.model)
        open(self.model + "/w.bin", "w").write("weights")
        open(self.model + "/MANIFEST.sha256", "w").write(hashlib.sha256(b"weights").hexdigest() + "  w.bin\n")
        self.gguf = os.path.join(self.t, "m.gguf"); open(self.gguf, "w").write("gguf")
        self.port = free_port()
        self.state = os.path.join(self.t, "state"); os.makedirs(self.state)
        self.mem = os.path.join(self.t, "meminfo"); self.set_mem(0.5)
        self.therm = os.path.join(self.t, "zone_temp"); open(self.therm, "w").write("55000\n")
        env = dict(os.environ)
        env.update(KIT=self.kit, RES=self.res, MODEL_DIR=self.model, GGUF_PATH=self.gguf, GGUF_SHA=hashlib.sha256(b"gguf").hexdigest(),
                   PORT=str(self.port), REPEATS="2", PASSES="1", FAKE_STATE=self.state, FAKE_KIT=self.kit, FAKE_PORT=str(self.port), FAKE_RES=self.res,
                   PATH=os.path.join(KIT_SRC, "tests", "fakebin") + ":" + env["PATH"], MEMINFO=self.mem, THERMAL_GLOB=self.therm,
                   NVSMI_CMD=os.path.join(KIT_SRC, "tests", "fakebin", "nvidia-smi") + " --query-gpu=clocks_throttle_reasons.active --format=csv,noheader",
                   DOCKER_CMD=os.path.join(KIT_SRC, "tests", "fakebin", "docker"), INTERVAL="0.05", QUIET_TEST_HM="1200", HOME=self.t)
        env["NVSMI_CMD"] = os.path.join(self.t, "nv"); open(env["NVSMI_CMD"], "w").write("#!/bin/bash\necho 0x0000000000000000\n"); os.chmod(env["NVSMI_CMD"], 0o755)
        self.env = env
        # pre-registered render hash for THIS copy with the mock tokenizer
        h = subprocess.run([sys.executable, "render.py", "--tokenizer", "mock", "--passes", "1"], cwd=self.kit, capture_output=True, text=True, check=True).stdout
        open(os.path.join(self.kit, "RENDER_HASH"), "w").write(json.loads(h)["rendered_hash"])
        self.resum()

    def set_mem(self, f):
        open(self.mem, "w").write("MemTotal: 127506842 kB\nMemAvailable: %d kB\n" % int(127506842 * (1 - f)))

    def resum(self):
        files = sorted(f for f in subprocess.run(["find", ".", "-type", "f", "-not", "-name", "SHA256SUMS", "-not", "-path", "*/__pycache__/*"], cwd=self.kit, capture_output=True, text=True).stdout.split())
        out = subprocess.run(["sha256sum"] + [f[2:] for f in files], cwd=self.kit, capture_output=True, text=True).stdout
        open(os.path.join(self.kit, "SHA256SUMS"), "w").write(out)

    def tearDown(self):
        subprocess.run(["pkill", "-f", "mock_engines"], capture_output=True)
        for f in os.listdir(os.path.join(self.state, "c")) if os.path.isdir(os.path.join(self.state, "c")) else []:
            if f.endswith(".pid"):
                try: os.kill(int(open(os.path.join(self.state, "c", f)).read()), 15)
                except Exception: pass

    def sh(self, *a, env=None, timeout=300):
        e = dict(self.env); e.update(env or {})
        return subprocess.run(list(a), env=e, capture_output=True, text=True, timeout=timeout)

    def calls(self):
        return open(os.path.join(self.state, "calls.log")).read().splitlines()

    def test_each_engine_end_to_end(self):
        for eng in ("vllm", "sglang", "ollama"):
            p = self.sh("bash", os.path.join(self.kit, "launch/run_engine.sh"), eng)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr + open(os.path.join(self.res, eng, "status.txt")).read())
            d = os.path.join(self.res, eng)
            for f in ("run1.jsonl", "run2.jsonl", "launch-cmd.txt", "docker-env.json", "server.log", "stockcheck.json", "ready.json", "host-before.txt", "host-after.txt"):
                self.assertTrue(os.path.getsize(os.path.join(d, f)) > 0, (eng, f))
            self.assertTrue(json.load(open(d + "/stockcheck.json"))["stock"], open(d + "/stockcheck.json").read())
            self.assertEqual(open(d + "/containers-after.txt").read().strip(), "")
            self.assertFalse(os.path.exists(os.path.join(self.res, "guard.pid")))
        runs = [c for c in self.calls() if c.startswith("docker run")]
        servers = [c for c in runs if " -d " in c]
        self.assertEqual(len(servers), 3)
        for c in runs:
            dflags = c.split(" --entrypoint ")[0]  # docker's own flags (the in-container command legitimately has `mkdir -p`)
            self.assertNotIn("--privileged", c); self.assertNotIn("docker.sock", c); self.assertNotIn(" -p ", dflags); self.assertNotIn("--publish", c)
            self.assertNotIn("resident-vllm", c); self.assertIn("--cap-drop ALL", c); self.assertIn("--read-only", c)
            self.assertIn("--cgroup-parent bench.slice", c); self.assertIn("--restart=no", c); self.assertIn("pr-fu-", c)
        for c in servers:
            self.assertIn("--network none", c); self.assertIn("--memory-swap", c)
        for c in runs:
            if " -d " not in c:
                self.assertIn("--network container:pr-fu-", c); self.assertIn("--memory 2g", c)

    def test_refuses_when_projected_memory_over_85(self):
        self.set_mem(0.62)  # 75 GiB used + 31 envelope + 2 driver = 108 GiB > 103.4 GiB
        p = self.sh("bash", os.path.join(self.kit, "launch/run_engine.sh"), "vllm")
        self.assertEqual(p.returncode, 20, p.stdout + p.stderr)
        self.assertEqual([c for c in self.calls() if c.startswith("docker run")], [])

    def test_refuses_inside_quiet_window(self):
        p = self.sh("bash", os.path.join(self.kit, "launch/run_engine.sh"), "vllm", env={"QUIET_TEST_HM": "0200"})
        self.assertEqual(p.returncode, 20)
        self.assertEqual([c for c in self.calls() if c.startswith("docker run")], [])

    def test_refuses_with_stop_marker_and_leftover_container(self):
        open(os.path.join(self.res, "STOP"), "w").write("x")
        self.assertEqual(self.sh("bash", os.path.join(self.kit, "launch/run_engine.sh"), "vllm").returncode, 20)
        os.remove(os.path.join(self.res, "STOP"))
        os.makedirs(os.path.join(self.state, "c"), exist_ok=True); open(os.path.join(self.state, "c", "pr-fu-other.name"), "w").write("pr-fu-other")
        self.assertEqual(self.sh("bash", os.path.join(self.kit, "launch/run_engine.sh"), "vllm").returncode, 20)

    def test_run_all_ladder_adds_named_row_when_prefix_caching_off_as_shipped(self):
        dl = subprocess.run(["date", "-d", "now + 3 hours", "+%H:%M"], capture_output=True, text=True).stdout.strip()
        p = self.sh("bash", os.path.join(self.kit, "run_all.sh"), "vllm", env={"DEADLINE_HHMM": dl, "FAKE_VLLM_PREFIX": "0"})
        summ = open(os.path.join(self.res, "run_all-summary.txt")).read()
        self.assertIn("vllm stock rc=0", summ, p.stdout + p.stderr + summ)
        self.assertIn("ladder -> vllm-enable-prefix-caching", summ)
        self.assertTrue(os.path.exists(os.path.join(self.res, "vllm-vllm-enable-prefix-caching", "run1.jsonl")))
        self.assertIn("FINISHED", summ)
        self.assertTrue(os.path.exists(os.path.join(self.res, "run1-summary.json")))
        self.assertTrue(os.path.exists(os.path.join(self.res, "run2-summary.json")))
        self.assertTrue(os.path.exists(os.path.join(self.res, "run1-vs-bl0031.md")))

    def test_run_all_skips_engine_without_time(self):
        dl = subprocess.run(["date", "-d", "now + 10 minutes", "+%H:%M"], capture_output=True, text=True).stdout.strip()
        self.sh("bash", os.path.join(self.kit, "run_all.sh"), "ollama", env={"DEADLINE_HHMM": dl})
        self.assertIn("ollama SKIPPED_NO_TIME", open(os.path.join(self.res, "run_all-summary.txt")).read())
        self.assertEqual([c for c in self.calls() if c.startswith("docker run") and " -d " in c], [])

    def test_run_all_refuses_when_kit_hash_differs(self):
        open(os.path.join(self.kit, "ladder.py"), "a").write("\n# tampered\n")
        p = self.sh("bash", os.path.join(self.kit, "run_all.sh"), "vllm", env={"DEADLINE_HHMM": "23:00"})
        self.assertEqual(p.returncode, 20)

    def test_guard_trip_stops_run_and_removes_containers(self):
        # temperature jumps to 86 C shortly after start: the guard must trip, STOP appears, run exits 21 or fails, no container left
        import threading, time
        def heat():
            time.sleep(2.5); open(self.therm, "w").write("86000\n")
        threading.Thread(target=heat, daemon=True).start()
        p = self.sh("bash", os.path.join(self.kit, "launch/run_engine.sh"), "sglang", env={"REPEATS": "10", "PASSES": "3"}, timeout=600)
        self.assertNotEqual(p.returncode, 0)
        self.assertTrue(os.path.exists(os.path.join(self.res, "STOP")))
        self.assertIn("ACPI", open(os.path.join(self.res, "STOP")).read())
        left = [f for f in os.listdir(os.path.join(self.state, "c")) if f.endswith(".name")] if os.path.isdir(os.path.join(self.state, "c")) else []
        self.assertEqual(left, [])


if __name__ == "__main__":
    unittest.main()
