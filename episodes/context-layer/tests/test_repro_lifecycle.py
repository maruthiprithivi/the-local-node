"""BL-0214 repro script: container ownership, cleanup, concurrency, interruption, venv and snapshot rules (all offline, isolated sandbox)."""
import os, re, signal, unittest
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parent))
from repro_harness import Sandbox, KIT


class Base(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox(); self.addCleanup(self.sb.cleanup)

    def other(self):
        sb = Sandbox(); self.addCleanup(sb.cleanup); return sb


class Happy(Base):
    def test_clean_run_produces_evidence_and_removes_only_its_container(self):
        by = self.sb.spawn_bystander()
        rc, out = self.sb.run(); self.assertEqual(rc, 0, out)
        o = self.sb.tmp / "out"
        for f in ("tags.txt", "guard.log", "pip-freeze.txt", "redis.meta.txt", "compare.stdout", "run.log", "model-verify.txt"):
            self.assertTrue((o / f).exists(), f)
        self.assertIn("PASS", (o / "compare.stdout").read_text()); self.assertEqual(self.sb.containers(), [])
        self.assertTrue(any(re.match(r"rm -f -v cid-ctxlayer-redis-", l) for l in self.sb.docker_log()))
        self.assertEqual(os.listdir(self.sb.tmp / "tmp"), [], "private work dir (container id file) must be removed")
        self.assertFalse((o / "container.cid").exists())
        self.assertIsNone(by.poll())

    def test_default_venv_is_fresh_under_out(self):
        rc, out = self.sb.run(VENV=""); self.assertEqual(rc, 0, out); self.assertTrue((self.sb.tmp / "out/venv/bin/python").exists())


class Ownership(Base):
    def test_start_failure_removes_exactly_our_container(self):
        by = self.sb.spawn_bystander()
        rc, out = self.sb.run(FAKE_RUN_FAIL=1); self.assertEqual(rc, 6, out)
        self.assertEqual(self.sb.containers(), []); self.assertTrue(any(l.startswith("rm -f -v cid-ctxlayer-redis-") for l in self.sb.docker_log())); self.assertIsNone(by.poll())

    def test_container_that_is_not_verifiably_ours_is_not_removed(self):
        rc, out = self.sb.run(FAKE_RUN_FAIL=1, FAKE_LABEL_OVERRIDE="someone-else"); self.assertEqual(rc, 6, out)
        self.assertIn("NOT removed", out); self.assertFalse(any(l.startswith("rm ") for l in self.sb.docker_log())); self.assertEqual(len(self.sb.containers()), 1)

    def test_no_docker_call_in_cleanup_before_a_launch_was_attempted(self):
        rc, out = self.sb.run(FAKE_PIN_BAD=1); self.assertEqual(rc, 5, out)
        self.assertTrue(all(l.startswith("context ") for l in self.sb.docker_log()), self.sb.docker_log())
        self.assertFalse(any(l.startswith(("rm", "ps", "inspect")) for l in self.sb.docker_log()))


class Interruption(Base):
    def test_sigterm_mid_run_cleans_up_and_spares_bystanders(self):
        by = self.sb.spawn_bystander()
        p = self.sb.start(FAKE_WORKER="idle"); self.assertTrue(self.sb.wait_for("worker.started"))
        self.assertEqual(len(self.sb.containers()), 1)
        p.send_signal(signal.SIGTERM); out, _ = p.communicate(timeout=60)
        self.assertEqual(p.returncode, 143, out); self.assertEqual(self.sb.containers(), []); self.assertFalse(self.sb.worker_alive()); self.assertIsNone(by.poll())

    def test_sigint_and_sighup_clean_up_too(self):
        for sig, code in ((signal.SIGINT, 130), (signal.SIGHUP, 129)):
            sb = self.other()
            p = sb.start(FAKE_WORKER="idle"); self.assertTrue(sb.wait_for("worker.started"))
            p.send_signal(sig); out, _ = p.communicate(timeout=60)
            self.assertEqual(p.returncode, code, out); self.assertEqual(sb.containers(), []); self.assertFalse(sb.worker_alive())


class Concurrency(Base):
    def test_second_run_on_same_port_fails_without_touching_the_first(self):
        a = self.sb.start(FAKE_WORKER="idle"); self.assertTrue(self.sb.wait_for("worker.started"))
        first = self.sb.containers(); self.assertEqual(len(first), 1)
        rc, out = self.sb.run(OUT=self.sb.tmp / "out-b", VENV=self.sb.tmp / "venv-b", FAKE_WORKER="idle")
        self.assertEqual(rc, 6, out)
        self.assertEqual(self.sb.containers(), first, "first run's container must still exist")
        self.assertIsNone(a.poll(), "first run must still be running"); self.assertTrue(self.sb.worker_alive())
        a.send_signal(signal.SIGTERM); a.communicate(timeout=60); self.assertEqual(self.sb.containers(), [])

    def test_same_out_is_refused_atomically_and_first_run_dir_untouched(self):
        a = self.sb.start(FAKE_WORKER="idle"); self.assertTrue(self.sb.wait_for("worker.started"))
        before = sorted(p.name for p in (self.sb.tmp / "out").iterdir())
        rc, out = self.sb.run(); self.assertEqual(rc, 2, out)
        self.assertEqual(sorted(p.name for p in (self.sb.tmp / "out").iterdir()), before)
        self.assertIsNone(a.poll()); a.send_signal(signal.SIGTERM); a.communicate(timeout=60)

    def test_each_run_has_a_private_cid_file_and_unique_name(self):
        a = self.sb.start(FAKE_WORKER="idle", PORT=56001); self.assertTrue(self.sb.wait_for("worker.started"))
        b = self.sb.start(FAKE_WORKER="idle", PORT=56002, OUT=self.sb.tmp / "out2", VENV=self.sb.tmp / "venv2")
        import time; t = time.time()
        while len(self.sb.containers()) < 2 and time.time() - t < 30: time.sleep(0.2)
        names = self.sb.containers(); self.assertEqual(len(set(names)), 2, names)
        for p in (a, b): p.send_signal(signal.SIGTERM); p.communicate(timeout=60)
        self.assertEqual(self.sb.containers(), [])


class VenvRules(Base):
    def test_existing_venv_refused_without_adopt(self):
        (self.sb.tmp / "venv").mkdir()
        rc, out = self.sb.run(); self.assertEqual(rc, 2, out); self.assertIn("VENV_ADOPT=1", out); self.assertFalse(any(l.startswith("run ") for l in self.sb.docker_log()))

    def test_adopted_venv_runs_and_is_logged(self):
        (self.sb.tmp / "venv/bin").mkdir(parents=True); (self.sb.tmp / "venv/bin/python").write_text((self.sb.bin / "python3").read_text()); (self.sb.tmp / "venv/bin/python").chmod(0o755)
        rc, out = self.sb.run(VENV_ADOPT=1); self.assertEqual(rc, 0, out); self.assertIn("venv adopted", (self.sb.tmp / "out/tags.txt").read_text())

    def test_pin_mismatch_in_adopted_venv_fails(self):
        (self.sb.tmp / "venv/bin").mkdir(parents=True); (self.sb.tmp / "venv/bin/python").write_text((self.sb.bin / "python3").read_text()); (self.sb.tmp / "venv/bin/python").chmod(0o755)
        rc, out = self.sb.run(VENV_ADOPT=1, FAKE_PIN_BAD=1); self.assertEqual(rc, 5, out); self.assertFalse(any(l.startswith("run ") for l in self.sb.docker_log()))


class SnapshotRules(Base):
    def test_fetch_path_is_used_and_verified(self):
        rc, out = self.sb.run(SNAPSHOT=""); self.assertEqual(rc, 0, out)

    def test_tampered_file_fails_manifest(self):
        (self.sb.snapshot / "model.bin").write_text("tampered"); rc, out = self.sb.run(); self.assertEqual(rc, 5, out); self.assertFalse(any(l.startswith("run ") for l in self.sb.docker_log()))

    def test_missing_file_fails(self):
        (self.sb.snapshot / "config.json").unlink(); rc, out = self.sb.run(); self.assertEqual(rc, 5, out)

    def test_unlisted_file_is_rejected_even_when_every_listed_digest_matches(self):
        (self.sb.snapshot / "tokenizer_extra.json").write_text("{}"); rc, out = self.sb.run(); self.assertEqual(rc, 5, out)
        self.assertIn("unlisted", (self.sb.tmp / "out/model-verify.txt").read_text()); self.assertFalse(any(l.startswith("run ") for l in self.sb.docker_log()))

    def test_unlisted_file_in_a_subdirectory_and_unlisted_symlink_are_rejected(self):
        d = self.sb.snapshot / "1_Pooling"; d.mkdir(); (d / "config.json").write_text("{}"); rc, out = self.sb.run(); self.assertEqual(rc, 5, out)
        sb2 = Sandbox(); self.addCleanup(sb2.cleanup); (sb2.snapshot / "link.json").symlink_to(sb2.snapshot / "config.json"); rc, out = sb2.run(); self.assertEqual(rc, 5, out)

    def test_overridden_snapshot_must_be_named_by_revision(self):
        d = self.sb.tmp / "wrongname"; d.mkdir(); rc, out = self.sb.run(SNAPSHOT=d); self.assertEqual(rc, 5, out)

    def test_recorded_manifest_pins_the_embedder_weights(self):
        lines = (KIT / "tools/embedder-manifest.sha256").read_text().splitlines()
        self.assertEqual(len(lines), 12)
        self.assertIn("0437e45c94563b09e13cb7a64478fc406947a93cb34a7e05870fc8dcd48e23fd  model.safetensors", lines)
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{64}  \S+", l) for l in lines))


class CredentialsAndIdentity(Base):
    def requirepass(self, sb=None):
        sb = sb or self.sb
        lines = [l for l in sb.docker_log() if l.startswith("run ")]; self.assertEqual(len(lines), 1, lines)
        m = re.search(r"redis-server --requirepass ([0-9a-f]{32})$", lines[0]); self.assertTrue(m, lines[0]); return m.group(1)

    def test_per_run_password_reaches_redis_and_the_live_run_and_never_the_evidence(self):
        rc, out = self.sb.run(); self.assertEqual(rc, 0, out)
        pw = self.requirepass()
        w = dict(l.split("=", 1) for l in (self.sb.state / "worker.env").read_text().splitlines())
        self.assertEqual(w["URL"], f"redis://:{pw}@127.0.0.1:56379/0")
        self.assertRegex(w["IDENT"], r"^[0-9a-f]{32}$"); self.assertEqual(w["IDKEY"], w["IDENT"], "identity key must be set in OUR container before the live run starts")
        self.assertNotEqual(w["IDENT"], pw)
        self.assertNotIn(pw, out)
        for f in (self.sb.tmp / "out").rglob("*"):
            if f.is_file():
                self.assertNotIn(pw, f.read_text(errors="replace"), str(f)); self.assertNotIn(w["IDENT"], f.read_text(errors="replace"), str(f))

    def test_each_run_gets_a_different_password_and_identity(self):
        rc, out = self.sb.run(); self.assertEqual(rc, 0, out)
        sb2 = self.other(); rc, out = sb2.run(); self.assertEqual(rc, 0, out)
        self.assertNotEqual(self.requirepass(), self.requirepass(sb2))
        self.assertNotEqual((self.sb.state / "worker.env").read_text(), (sb2.state / "worker.env").read_text())

    def test_published_port_that_is_not_ours_is_refused_before_the_live_run(self):
        rc, out = self.sb.run(FAKE_PORT_WRONG=1); self.assertEqual(rc, 6, out); self.assertFalse((self.sb.state / "worker.started").exists()); self.assertEqual(self.sb.containers(), [])


class Pull(Base):
    def test_cold_cache_pull_happens_and_is_recorded(self):
        rc, out = self.sb.run(FAKE_NO_IMAGE=1); self.assertEqual(rc, 0, out)
        self.assertTrue((self.sb.state / "pulled").exists()); self.assertTrue(any(l.startswith("pull -q redis:8.4.8@sha256:") for l in self.sb.docker_log()))

    def test_warm_cache_does_not_pull(self):
        rc, out = self.sb.run(); self.assertEqual(rc, 0, out); self.assertFalse(any(l.startswith("pull") for l in self.sb.docker_log()))

    def test_pinned_manifest_hash_in_the_script_matches_the_repo_manifest(self):
        import hashlib
        want = hashlib.sha256((KIT / "tools/embedder-manifest.sha256").read_bytes()).hexdigest()
        self.assertIn('MANIFEST_SHA256="' + want + '"', (KIT / "tools/repro_redis_cache.sh").read_text())


if __name__ == "__main__":
    unittest.main()
