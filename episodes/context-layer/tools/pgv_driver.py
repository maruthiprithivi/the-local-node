"""Runs one pgvector config's whole job list inside a throwaway client container, next to its database container.

    python tools/pgv_driver.py --config stock|topk20|hnsw --batch <id> --out /out [--seeds 7,11,13,17,19] [--syn-runs 5] [--scale 1000,5000,15000]

Jobs, in order: syn-1..N (the Nov 14 synthetic workload), hr-<seed> (HR feed + IdP log daily-use people), fleet-<seed> (Local Node fleet registry),
then storage-at-scale points. Every job writes its raw jsonl / json; cost.csv gets one row per job with wall time and the DATABASE container's own
cgroup counters, read through SQL (pg_read_file on /sys/fs/cgroup, which inside that container is the container's cgroup). A counter that cannot be
read is written as MISSING:<reason>. A job that raises is written to jobs.csv as FAILED with the error and the driver goes on; nothing is dropped or scored 0.
The host load comes from /proc (shared with the host); a job is not started at >= 95%."""
import argparse
import csv
import os
import sys
import threading
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tools"))

import psycopg  # noqa: E402

from ctxlayer import adapters, workload  # noqa: E402
from ctxlayer.runner import run as run_workload  # noqa: E402


def host_load_pct():
    cores = os.cpu_count() or 1
    l1 = float(open("/proc/loadavg").read().split()[0])
    mem = {k: int(v.split()[0]) for k, v in (l.split(":") for l in open("/proc/meminfo"))}
    used = 100 * (mem["MemTotal"] - mem["MemAvailable"]) / mem["MemTotal"]
    return int(max(100 * l1 / cores, used))


def cg(dsn, name):
    """Read a cgroup file of the database container (this connection is a superuser inside that container)."""
    try:
        with psycopg.connect(dsn, autocommit=True, connect_timeout=10) as c:
            return c.execute("SELECT pg_read_file(%s)", (f"/sys/fs/cgroup/{name}",)).fetchone()[0]
    except Exception as e:  # noqa: BLE001 - recorded as MISSING with the reason, never guessed
        return f"MISSING:{type(e).__name__} reading /sys/fs/cgroup/{name}"


def cpu_usec(dsn):
    v = cg(dsn, "cpu.stat")
    return v if v.startswith("MISSING") else int(next(l.split()[1] for l in v.splitlines() if l.startswith("usage_usec")))


def io_wbytes(dsn):
    v = cg(dsn, "io.stat")
    if v.startswith("MISSING"):
        return v
    return sum(int(p.split("=")[1]) for l in v.splitlines() for p in l.split()[1:] if p.startswith("wbytes="))


def mem_peak(dsn):
    v = cg(dsn, "memory.peak")
    return v if v.startswith("MISSING") else int(v.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--batch", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", default="7,11,13,17,19")
    ap.add_argument("--syn-runs", type=int, default=5)
    ap.add_argument("--scale", default="1000,5000,15000")
    ap.add_argument("--only", default="", help="comma list of job labels to run (for a re-run of a failed job)")
    a = ap.parse_args()
    dsn = os.environ["CTXLAYER_PG_DSN"]
    os.environ["CTXLAYER_PG_CONFIG"] = a.config
    out = Path(a.out); (out / "runs").mkdir(parents=True, exist_ok=True)
    seeds = [int(s) for s in a.seeds.split(",")]
    jobs = [("run", f"syn-{i}", None) for i in range(1, a.syn_runs + 1)]
    jobs += [("run", f"hr-{s}", HERE / "daily" / "fixtures" / f"hr-idp-seed{s}" / "workload.yaml") for s in seeds]
    jobs += [("run", f"fleet-{s}", HERE / "daily" / "fixtures" / f"fleet-seed{s}" / "workload.yaml") for s in seeds]
    jobs += [("scale", f"scale-{n}", int(n)) for n in a.scale.split(",") if n]
    only = {x for x in a.only.split(",") if x}
    cost_path, jobs_path = out / "cost.csv", out / "jobs.csv"
    new_cost = not cost_path.exists()
    with cost_path.open("a", newline="") as cf, jobs_path.open("a", newline="") as jf:
        cw, jw = csv.writer(cf), csv.writer(jf)
        if new_cost:
            cw.writerow(["run", "config", "workload", "wall_s", "container_cpu_usec", "container_mem_peak_bytes_cumulative", "container_io_write_bytes", "load_before_pct", "load_after_pct"])
            jw.writerow(["run", "status", "error"])
        for kind, label, arg in jobs:
            if only and label not in only:
                continue
            rid = f"{a.batch}-{a.config}-{label}"
            load0 = host_load_pct()
            waited = 0
            while load0 >= 85 and waited < 900:      # pause above 85%, resume when it drops
                print(f"paused: host load {load0}% >= 85%", flush=True)
                time.sleep(20); waited += 20; load0 = host_load_pct()
            if load0 >= 85:
                jw.writerow([rid, "SKIPPED_LOAD", f"host load {load0}% >= 85% for 15 min"]); jf.flush()
                continue
            current = {"rid": rid, "done": False}

            def watchdog(rid=rid, cur=current):
                while not cur["done"]:
                    time.sleep(10)
                    p = host_load_pct()
                    if p >= 95 and not cur["done"]:     # cut our own work at 95%
                        jw.writerow([rid, "ABORTED_LOAD", f"host load {p}% >= 95%, driver exited"]); jf.flush()
                        print(f"ABORT: host load {p}%", flush=True)
                        os._exit(5)
            threading.Thread(target=watchdog, daemon=True).start()
            c0, i0, t0 = cpu_usec(dsn), io_wbytes(dsn), time.perf_counter()
            status, err = "ok", ""
            try:
                if kind == "run":
                    wl = workload.load(arg) if arg else workload.load()
                    run_workload(wl, adapters.get("pgvector"), None, str(out / "runs"), rid)
                else:
                    from storage_scale import measure_scale
                    import json
                    (out / f"{rid}.json").write_text(json.dumps(measure_scale(arg), indent=1, sort_keys=True))
            except Exception:  # noqa: BLE001
                status, err = "FAILED", traceback.format_exc().strip().splitlines()[-1]
                (out / f"{rid}.error.txt").write_text(traceback.format_exc())
            current["done"] = True
            wall = time.perf_counter() - t0
            c1, i1 = cpu_usec(dsn), io_wbytes(dsn)
            cpu = (c0 if isinstance(c0, str) else c1) if isinstance(c0, str) or isinstance(c1, str) else c1 - c0
            io = (i0 if isinstance(i0, str) else i1) if isinstance(i0, str) or isinstance(i1, str) else i1 - i0
            wlname = "workload/jml.yaml (synthetic, Nov 14 workload)" if kind == "run" and arg is None else (str(Path(*Path(arg).parts[-3:])) if kind == "run" else f"scale {arg} people")
            cw.writerow([rid, a.config, wlname, f"{wall:.3f}", cpu, mem_peak(dsn), io, load0, host_load_pct()]); cf.flush()
            jw.writerow([rid, status, err]); jf.flush()
            print(f"{label}: {status} {wall:.1f}s", flush=True)


if __name__ == "__main__":
    main()
