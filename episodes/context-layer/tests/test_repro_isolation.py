"""BL-0214: the repro-script tests must be unable to touch the real Docker, the real PATH or the user's HOME/config; plus clean-checkout entry points."""
import re, unittest
from pathlib import Path
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parent))
from repro_harness import Sandbox, KIT, TOOLS, BASE_KEYS


class Isolation(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox(); self.addCleanup(self.sb.cleanup)

    def test_path_is_only_the_fake_bin_and_docker_is_the_fake(self):
        e = self.sb.env(); self.assertEqual(e["PATH"], str(self.sb.bin))
        out = self.sb.probe("command -v docker; command -v python3; command -v free; command -v nproc; command -v pkill || echo no-pkill; echo $HOME")
        docker, py, free, nproc, pkill, home = out.split("\n")[:6]
        for p in (docker, py, free, nproc):
            self.assertEqual(Path(p).parent, self.sb.bin); self.assertFalse(Path(p).is_symlink(), p)
        self.assertIn("fake docker", Path(docker).read_text()); self.assertEqual(pkill, "no-pkill"); self.assertTrue(home.startswith(str(self.sb.tmp)))

    def test_only_whitelisted_tools_are_linked(self):
        linked = {p.name for p in self.sb.bin.iterdir() if p.is_symlink()}
        self.assertTrue(linked <= set(TOOLS), linked - set(TOOLS)); self.assertNotIn("docker", linked)

    def test_home_and_config_dirs_are_temporary_and_no_real_env_leaks(self):
        e = self.sb.env()
        for k in ("HOME", "XDG_CONFIG_HOME", "DOCKER_CONFIG", "TMPDIR", "HF_HOME"):
            self.assertTrue(e[k].startswith(str(self.sb.tmp)), k)
        for k in ("DOCKER_HOST", "DOCKER_CONTEXT", "PYTHONPATH", "SSH_AUTH_SOCK", "HF_TOKEN"):
            self.assertNotIn(k, e)
        self.assertTrue(set(e) <= BASE_KEYS, "env is built from scratch")

    def test_script_run_in_sandbox_touches_only_the_fake_docker_and_temp_home(self):
        rc, out = self.sb.run(); self.assertEqual(rc, 0, out)
        self.assertTrue(self.sb.docker_log())
        self.assertEqual([l.split()[0] for l in self.sb.docker_log()[:2]], ["context", "context"])
        self.assertEqual(set((self.sb.state / "hosts.log").read_text().split()), {"unix://" + str(self.sb.state) + "/fake-docker.sock"})
        self.assertFalse((self.sb.home / ".docker").exists(), "fake docker never reads or writes a real docker config")


class EntryPoints(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox(); self.addCleanup(self.sb.cleanup)

    def test_tools_import_from_a_clean_checkout_without_pythonpath(self):
        for tool in ("tools/rcache_live.py", "tools/rcache_compare.py"):
            rc, out, err = self.sb.run_py([tool, "--help"]); self.assertEqual(rc, 0, err); self.assertIn("usage", out)

    def test_live_run_refuses_an_existing_output_file(self):
        f = self.sb.tmp / "existing.jsonl"; f.write_text("recorded\n")
        rc, out, err = self.sb.run_py(["tools/rcache_live.py", "--warm", "w", "--snapshot", "s", "--out", f], CTXLAYER_REDIS_IDENTITY="abc")
        self.assertNotEqual(rc, 0); self.assertIn("FileExistsError", err); self.assertEqual(f.read_text(), "recorded\n")


class Round5Isolation(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox(); self.addCleanup(self.sb.cleanup)

    def test_harness_has_a_single_spawn_point_and_refuses_a_leaky_env(self):
        src = (KIT / "tests/repro_harness.py").read_text()
        self.assertEqual(src.count("subprocess.Popen("), 1); self.assertNotRegex(src, r"pgrep|pkill|os\.environ|subprocess\.run|check_output|os\.system"); self.assertIn("hashlib.sha256", src)
        with self.assertRaises(AssertionError):
            self.sb.assert_isolated({**self.sb.env(), "PATH": "/usr/bin"})
        with self.assertRaises(AssertionError):
            self.sb.assert_isolated({**self.sb.env(), "HOME": "/root"})
        with self.assertRaises(AssertionError):
            self.sb.assert_isolated({**self.sb.env(), "SSH_AUTH_SOCK": "/x"})
        with self.assertRaises(AssertionError):
            self.sb._spawn(["true"], {"PATH": "/usr/bin"})

    def test_no_repro_test_module_imports_subprocess_or_reads_the_real_environment(self):
        for f in sorted((KIT / "tests").glob("test_repro_*.py")):
            src = f.read_text()
            self.assertNotRegex(src, r"(?m)^\s*(import|from)\s+subprocess", f.name)
            if f.name != Path(__file__).name:
                self.assertNotRegex(src, r"os\.environ|os\.system|os\.popen|Popen", f.name)

    def test_script_runs_the_unit_tests_from_an_empty_env_and_never_signals_a_bare_pid(self):
        s = (KIT / "tools/repro_redis_cache.sh").read_text()
        self.assertIn("env -i PATH=", s)
        self.assertNotRegex(s, r'kill -(TERM|KILL|9)[^\n|;]*"\$WORKER"'); self.assertNotRegex(s, r"kill [^\n]*-- *\"-")
        self.assertNotIn("setsid", s.replace("process group", ""))

    def test_nothing_in_the_sandbox_run_touches_a_real_docker_config(self):
        rc, out = self.sb.run(); self.assertEqual(rc, 0, out)
        self.assertEqual(set((self.sb.state / "hosts.log").read_text().split()), {"unix://" + str(self.sb.state) + "/fake-docker.sock"})
        self.assertEqual(self.sb.probe("command -v docker pkill pgrep sha256sum; echo $PATH").split("\n")[0], str(self.sb.bin / "docker"))


if __name__ == "__main__":
    unittest.main()
