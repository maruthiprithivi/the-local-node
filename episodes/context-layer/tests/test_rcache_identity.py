"""BL-0214: the live run must prove it talks to the instance the repro script started, before its first write."""
import unittest
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from ctxlayer.rcache.identity import KEY, IdentityError, verify_identity


class Client:
    def __init__(self, value=None, exc=None): self.value, self.exc, self.calls = value, exc, []
    def get(self, k):
        self.calls.append(("get", k))
        if self.exc: raise self.exc
        return self.value
    def flushall(self): self.calls.append(("flushall",))


class IdentityTests(unittest.TestCase):
    def test_match_passes_str_and_bytes(self):
        verify_identity(Client("abc123"), "abc123"); verify_identity(Client(b"abc123"), "abc123")

    def test_missing_key_refused(self):
        with self.assertRaises(IdentityError): verify_identity(Client(None), "abc123")

    def test_different_value_refused(self):
        with self.assertRaises(IdentityError): verify_identity(Client("other"), "abc123")
        with self.assertRaises(IdentityError): verify_identity(Client(b"abc1234"), "abc123")

    def test_unset_expected_refused_without_touching_redis(self):
        for exp in ("", None):
            c = Client("x")
            with self.assertRaises(IdentityError): verify_identity(c, exp)
            self.assertEqual(c.calls, [])

    def test_auth_or_connection_errors_are_identity_failures_and_do_not_leak_the_message(self):
        class AuthenticationError(Exception): pass
        c = Client(exc=AuthenticationError("WRONGPASS secret-password-123"))
        with self.assertRaises(IdentityError) as cm: verify_identity(c, "abc")
        self.assertNotIn("secret-password-123", str(cm.exception)); self.assertIn("AuthenticationError", str(cm.exception))

    def test_only_a_read_is_ever_issued(self):
        c = Client("abc"); verify_identity(c, "abc"); self.assertEqual(c.calls, [("get", KEY)])

    def test_failed_identity_blocks_the_flush_in_the_live_runner(self):
        """the live runner calls verify_identity before client.flushall(): same order asserted on its source"""
        src = (_p.Path(__file__).resolve().parents[1] / "tools" / "rcache_live.py").read_text()
        self.assertLess(src.index("verify_identity(client, IDENT)"), src.index("client.flushall()"))
        self.assertLess(src.index("verify_identity(client, IDENT)"), src.index('client.info("server")'))


if __name__ == "__main__":
    unittest.main()
