"""BL-0214: compare a repro run of tools/rcache_live.py against the recorded 7 Dec 2026 live run.
usage: python tools/rcache_compare.py RECORDED.jsonl NEW.jsonl [--tol N] [--out report.md]
Compares, per arm and threshold, probes/hits/correct_hits/false_hits (integers). Exit 0 if every |difference| <= tol (default 0), 1 otherwise,
2 on bad input or an unwritable report (unreadable file, invalid UTF-8, non-object rows, missing/non-integer counts, non-finite or absurdly large thresholds,
duplicate threshold rows, more than one batch row, aliased files incl. symlinks and hard links, existing --out, negative tol).
The report is written (exclusively) before the verdict is printed, so PASS on stdout always means the report exists.
Latency, RAM and run IDs are reported side by side but never gate the exit code (they depend on the host)."""
import argparse, json, math, os, sys

COUNTS = ("probes", "hits", "correct_hits", "false_hits")
MAX_THRESHOLD = 1e6


class BadInput(Exception):
    pass


def _num(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return False
    try:
        return math.isfinite(x) and abs(x) <= MAX_THRESHOLD
    except OverflowError:
        return False


def _const(name):
    raise BadInput(f"non-finite JSON constant {name}")


def load(path):
    out, batches = {}, 0
    try:
        f = open(path, encoding="utf-8", errors="strict")
    except OSError as e:
        raise BadInput(f"{path}: {e}")
    with f:
        try:
            for n, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line, parse_constant=_const)
                except (ValueError, RecursionError) as e:
                    raise BadInput(f"{path}:{n}: {e}")
                if not isinstance(r, dict):
                    raise BadInput(f"{path}:{n}: row is not an object")
                kind = r.get("kind")
                if kind == "threshold":
                    if not isinstance(r.get("arm"), str) or not _num(r.get("threshold")):
                        raise BadInput(f"{path}:{n}: threshold row needs a string arm and a finite, reasonable threshold")
                    for c in COUNTS:
                        v = r.get(c)
                        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                            raise BadInput(f"{path}:{n}: {c} must be a non-negative integer")
                    key = (r["arm"], r["threshold"])
                    if key in out:
                        raise BadInput(f"{path}:{n}: duplicate threshold row {key}")
                    out[key] = r
                elif kind == "fill10k_probe":
                    if isinstance(r.get("arm"), str):
                        out[(r["arm"], "fill10k")] = r
                elif kind == "batch":
                    batches += 1
                    if batches > 1:
                        raise BadInput(f"{path}:{n}: more than one batch row (mixed runs in one file)")
                    out[("batch", None)] = r
        except UnicodeDecodeError as e:
            raise BadInput(f"{path}: invalid UTF-8 ({e.reason})")
    return out


def compare(rec, new, tol=0):
    rows, ok = [], True
    for key in sorted((k for k in rec if k[1] not in (None, "fill10k")), key=lambda k: (k[0], k[1])):
        a, b = rec[key], new.get(key)
        if b is None:
            rows.append((key, None, None, "MISSING in new run")); ok = False; continue
        bad = any(abs(b[c] - a[c]) > tol for c in COUNTS)
        ok = ok and not bad
        rows.append((key, {c: a[c] for c in COUNTS}, {c: b[c] for c in COUNTS}, "DIFF" if bad else "match"))
    extra = [k for k in new if k[1] not in (None, "fill10k") and k not in rec]
    if extra:
        ok = False
    return ok, rows, extra


def report(rec, new, tol):
    ok, rows, extra = compare(rec, new, tol)
    lines = ["| arm | threshold | probes | hits | correct | false | status |", "|---|---:|---:|---:|---:|---:|---|"]
    for key, a, b, st in rows:
        if a is None:
            lines.append(f"| {key[0]} | {key[1]} | - | - | - | - | {st} |"); continue
        cell = lambda c: f"{a[c]} -> {b[c]}"
        lines.append(f"| {key[0]} | {key[1]} | {cell('probes')} | {cell('hits')} | {cell('correct_hits')} | {cell('false_hits')} | {st} |")
    for key in sorted((k for k in rec if k[1] == "fill10k"), key=lambda k: k[0]):
        a, b = rec[key], new.get(key)
        if b:
            lines.append(f"\n10k fill RAM ({key[0]}): recorded {a.get('ram_per_10k_measured_delta')} B, repro {b.get('ram_per_10k_measured_delta')} B (host-dependent, not gated)")
    bm, nb = rec.get(("batch", None), {}), new.get(("batch", None), {})
    lines.append(f"\nrecorded: redis {bm.get('redis_version')} embedder {bm.get('embedder')} device {bm.get('device', 'cuda (7 Dec run)')} dtype {bm.get('dtype', 'bfloat16')}")
    lines.append(f"repro:    redis {nb.get('redis_version')} embedder {nb.get('embedder')} device {nb.get('device')} dtype {nb.get('dtype')} machine {nb.get('machine')}")
    lines.append(f"\nverdict (tolerance {tol} per count): {'PASS' if ok else 'FAIL'}" + (f"; unexpected extra rows: {extra}" if extra else ""))
    return ok, "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("recorded"); ap.add_argument("new"); ap.add_argument("--tol", type=int, default=0); ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        if a.tol < 0:
            raise BadInput("tol must be >= 0")
        for x, y in ((a.recorded, a.new), (a.recorded, a.out), (a.new, a.out)):
            if y and os.path.exists(x) and os.path.exists(y) and os.path.samefile(x, y):
                raise BadInput(f"{x} and {y} are the same file (alias, symlink or hard link)")
        if a.out and os.path.lexists(a.out):
            raise BadInput(f"--out {a.out} already exists; refusing to overwrite")
        rec, new = load(a.recorded), load(a.new)
        if not any(k[1] not in (None, "fill10k") for k in rec):
            raise BadInput("no threshold rows in recorded file")
        ok, text = report(rec, new, a.tol)
        try:
            payload = (text + "\n").encode("utf-8")      # an unpaired surrogate (valid JSON escape) cannot be encoded: refuse before creating any report file
        except UnicodeEncodeError as e:
            raise BadInput(f"report text is not UTF-8 encodable ({e.reason})")
        if a.out:
            with open(a.out, "xb") as f:
                f.write(payload)
    except (OSError, BadInput) as e:
        print(f"bad input: {e}", file=sys.stderr); return 2
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
