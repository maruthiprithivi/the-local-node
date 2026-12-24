"""BL-0214: prove the Redis we are about to write to is the throwaway instance the repro script just started.
The script starts the container with a per-run password and sets the key bl0214:identity to a per-run random value; the live run passes the value in
CTXLAYER_REDIS_IDENTITY and calls verify_identity() BEFORE its first write (FLUSHALL). Any mismatch, missing key or error refuses the run."""
import hmac

KEY = "bl0214:identity"


class IdentityError(RuntimeError):
    pass


def verify_identity(client, expected):
    if not expected or not isinstance(expected, str):
        raise IdentityError("CTXLAYER_REDIS_IDENTITY is not set: refusing to write to an unverified Redis")
    try:
        got = client.get(KEY)
    except Exception as e:  # auth failure, wrong server, connection error: all are an identity failure
        raise IdentityError(f"identity read failed ({type(e).__name__}): refusing to write")
    if isinstance(got, bytes):
        got = got.decode("utf-8", "replace")
    if not isinstance(got, str) or not hmac.compare_digest(got.encode(), expected.encode()):
        raise IdentityError("Redis identity key missing or different: this is not the instance the repro script started; refusing to write")
