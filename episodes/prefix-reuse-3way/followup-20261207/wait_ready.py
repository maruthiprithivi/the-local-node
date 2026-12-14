#!/usr/bin/env python3
"""Poll an engine until it serves the model. Writes the seconds-to-ready as data (start-up time is a result, too)."""
import argparse, json, sys, time, urllib.request


def get(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, r.read().decode()
    except Exception as e:
        return None, repr(e)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", required=True); ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--model", default="prefix-local"); ap.add_argument("--timeout", type=int, default=1500)
    ap.add_argument("--server-only", action="store_true", help="ollama: only wait for the server, the model is imported afterwards")
    ap.add_argument("--out"); a = ap.parse_args(argv)
    base = "http://127.0.0.1:%d" % a.port
    t0 = time.time(); last = None
    while time.time() - t0 < a.timeout:
        if a.engine == "vllm":
            st, body = get(base + "/v1/models"); ok = st == 200 and a.model in (body or "")
        elif a.engine == "sglang":
            st, body = get(base + "/get_model_info"); ok = st == 200
        elif a.server_only:
            st, body = get(base + "/api/version"); ok = st == 200
        else:
            st, body = get(base + "/api/tags"); ok = st == 200 and a.model in (body or "")
        last = (st, (body or "")[:200])
        if ok:
            res = {"engine": a.engine, "ready": True, "seconds_to_ready_from_driver_start": round(time.time() - t0, 1)}
            if a.out:
                json.dump(res, open(a.out, "w"))
            print(json.dumps(res)); return 0
        time.sleep(3)
    res = {"engine": a.engine, "ready": False, "timeout_s": a.timeout, "last": last}
    if a.out:
        json.dump(res, open(a.out, "w"))
    print(json.dumps(res)); return 1


if __name__ == "__main__":
    sys.exit(main())
