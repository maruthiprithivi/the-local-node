#!/usr/bin/env python3
"""Run 2: realistic daily-use workload (repeated system prompt, varying user turns, agent tool loops).
Open-loop replay: histories are scripted, so every engine sees byte-identical prompts. Failures become rows."""
import argparse, json, os, sys, time
from fu_common import Client, emit, gate, load_tokenizer, Watermark, mem_used_frac
from render import load_workload, expand_pass, control_ids, salted
from run1_stock_prefix import cached_from


def do_call(client, prompt, max_tokens, expected_n):
    before = client.vllm_counters()
    res = client.stream(prompt, max_tokens)
    after = client.vllm_counters()
    cached, src = cached_from(client, before, after, res["usage"])
    q = None
    if before and after and before.get("queries") is not None and after.get("queries") is not None:
        q = after["queries"] - before["queries"]
    res.pop("final_event", None)
    res["text"] = res["text"][:120]
    res.update({"cached_tokens": cached, "cached_source": src, "vllm_query_delta": q, "expected_prompt_tokens": expected_n,
                "counters_before": before, "counters_after": after})
    return res


def sleep_checked(seconds, stop_marker):
    end = time.time() + seconds
    while time.time() < end:
        if stop_marker and os.path.exists(stop_marker):
            raise RuntimeError("STOP marker present during idle")
        time.sleep(min(5, max(0.0, end - time.time())))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", required=True, choices=["vllm", "sglang", "ollama"])
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--model", default="prefix-local")
    ap.add_argument("--workload", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "workload.jsonl"))
    ap.add_argument("--tokenizer", default="/models")
    ap.add_argument("--passes", type=int, default=3)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stop-marker", default=None)
    ap.add_argument("--deadline-epoch", type=float, default=None, help="stop issuing requests after this time")
    ap.add_argument("--idle-seconds", type=int, default=None, help="override workload idle (self-tests only)")
    ap.add_argument("--meminfo", default="/proc/meminfo")
    ap.add_argument("--max-consecutive-errors", type=int, default=5)
    a = ap.parse_args(argv)
    meta, units = load_workload(a.workload)
    seed = a.seed if a.seed is not None else meta["seed"]
    idle_s = a.idle_seconds if a.idle_seconds is not None else meta["idle_seconds"]
    tok = load_tokenizer(a.tokenizer)
    client = Client(a.engine, a.port, a.model)
    max_tokens = meta["max_tokens"]
    rc = 0
    with open(a.out, "a") as fh:
        emit(fh, {"type": "meta", "run": "run2-daily-use", "engine": a.engine, "seed": seed, "passes": a.passes,
                  "tokenizer": tok.name, "max_tokens": max_tokens, "idle_seconds": idle_s,
                  "workload_kind": meta["kind"], "version": client.version_info()})
        passes = [(p, expand_pass(meta, units, tok, seed, p)) for p in range(1, a.passes + 1)]
        stop_all = None
        for passno, reqs in passes:
            remaining = [r["id"] for r in reqs if r["type"] == "req"]
            if stop_all:
                emit(fh, {"type": "not_run", "pass": passno, "ids": remaining, "reason": stop_all})
                continue
            consecutive = 0
            try:
                gate(a.stop_marker, a.meminfo)
                ev, ok = client.reset()
                emit(fh, {"type": "reset", "pass": passno, "ok_transport": ok, "evidence": ev,
                          "loaded_context": client.ollama_loaded_context(ev) if a.engine == "ollama" else None})
                if not ok:
                    raise RuntimeError("reset transport/body rejected at start of pass")
                if a.engine == "ollama":
                    primer = "ZEBRA " * 400 + "\nQuestion P: Reply OK."
                    emit(fh, {"type": "primer", "pass": passno, "result": do_call(client, primer, 16, None)})
            except Watermark as e:
                emit(fh, {"type": "watermark", "pass": passno, "error": str(e)})
                stop_all = "watermark: " + str(e); emit(fh, {"type": "not_run", "pass": passno, "ids": remaining, "reason": stop_all}); rc = 3
                continue
            except Exception as e:
                emit(fh, {"type": "error", "pass": passno, "where": "pass-start", "error": repr(e)})
                emit(fh, {"type": "not_run", "pass": passno, "ids": remaining, "reason": "pass-start failed: " + repr(e)})
                rc = 2
                continue
            done_ids = set()
            aborted = None
            for r in reqs:
                if aborted:
                    break
                if r["type"] == "idle":
                    try:
                        emit(fh, {"type": "idle", "pass": passno, "seconds": idle_s, "start": time.time()})
                        sleep_checked(idle_s, a.stop_marker)
                        ps = client.call("/api/ps")["body"] if a.engine == "ollama" else None
                        emit(fh, {"type": "idle_end", "pass": passno, "ollama_ps_after_idle": ps})
                    except Exception as e:
                        aborted = "idle failed: " + repr(e); emit(fh, {"type": "error", "pass": passno, "where": "idle", "error": repr(e)})
                    continue
                if a.deadline_epoch and time.time() > a.deadline_epoch:
                    aborted = "deadline reached"; stop_all = aborted; break
                try:
                    used = gate(a.stop_marker, a.meminfo)
                    res = do_call(client, r["prompt"], max_tokens, r["n_tokens"])
                    emit(fh, {"type": "req", "pass": passno, "mem_used_frac": used,
                              **{k: r[k] for k in ("id", "session", "turn", "step", "kind", "n_tokens", "oracle_tokens",
                                                   "after_idle", "first_in_pass", "prompt_sha256")}, "result": res})
                    done_ids.add(r["id"]); consecutive = 0
                except Watermark as e:
                    emit(fh, {"type": "watermark", "pass": passno, "id": r["id"], "error": str(e)})
                    aborted = stop_all = "watermark: " + str(e); rc = 3
                except Exception as e:
                    emit(fh, {"type": "error", "pass": passno, "id": r["id"], "where": "req", "error": repr(e)})
                    done_ids.add(r["id"]); consecutive += 1; rc = rc or 2
                    if "STOP marker" in repr(e):
                        aborted = stop_all = "stop marker"
                    elif consecutive >= a.max_consecutive_errors:
                        aborted = "%d consecutive errors" % consecutive
            if not aborted:
                # cold controls: same prompts with a unique salt in front, so no cache can serve them
                for cid in control_ids(reqs, meta["control_every"], seed, passno):
                    r = next(x for x in reqs if x["type"] == "req" and x["id"] == cid)
                    try:
                        gate(a.stop_marker, a.meminfo)
                        sp = salted(r["prompt"], seed, passno, cid)
                        res = do_call(client, sp, max_tokens, len(tok.encode(sp)))
                        emit(fh, {"type": "control", "pass": passno, "control_of": cid, "n_tokens": r["n_tokens"], "result": res})
                    except Watermark as e:
                        emit(fh, {"type": "watermark", "pass": passno, "id": "control-" + cid, "error": str(e)}); stop_all = "watermark"; rc = 3; break
                    except Exception as e:
                        emit(fh, {"type": "error", "pass": passno, "where": "control", "control_of": cid, "error": repr(e)}); rc = rc or 2
            left = [x for x in remaining if x not in done_ids]
            if left:
                emit(fh, {"type": "not_run", "pass": passno, "ids": left, "reason": aborted or "unknown"})
                rc = rc or 4
            emit(fh, {"type": "pass_end", "pass": passno, "aborted": aborted})
        emit(fh, {"type": "end", "engine": a.engine, "rc": rc})
    return rc


if __name__ == "__main__":
    sys.exit(main())
