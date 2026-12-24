"""Loom code-index arm (BL-0211): the ONE stdlib-only Loom client, plus scoring helpers (tokens, stats, link states, RAM).
Origin: written by the 09:09-10:23 SGT Backlog pull run; merged 30 Nov with code_eval/ (ripgrep baseline, change harness and
question set live there; their duplicates were removed from this file).

Runs against a Loom v1.3.0 server that only ever lives in the bwrap sandbox (see backends/loom/). Nothing here reads a key.
Two questions:
  1. memory-linked-to-code: if an agent saves "`fn()` we chose X because Y" and `fn` is then renamed, re-signed or deleted,
     is the memory flagged (state changed / moved / unresolved / missing) instead of staying `fresh`?
  2. retrieval: does code.search put the right file in its top 5 for a where-is question, with fewer prompt tokens than
     the ripgrep-and-paste baseline?
Everything that is a judgement about link states (what counts as flagged) is a constant in this file."""
import json
import math
import os
import statistics
import time
import urllib.error
import urllib.request

FLAGGED = {"changed", "moved", "unresolved", "missing"}   # pre-registered before the run: any link state other than fresh = Loom raised a flag
STRICT = {"changed", "unresolved", "missing"}              # reported beside it: `moved` means Loom FOLLOWED the code (memory still anchored)


class LoomCodeError(RuntimeError):
    pass


# ---------------------------------------------------------------- transport
class Client:
    """POST /v1/<op>. `post` (op, body) -> dict lets tests inject a fake; otherwise stdlib urllib on loopback."""

    def __init__(self, url="http://127.0.0.1:7777", org="dev", namespace="code-tln", post=None, timeout=300):
        self.url, self.org, self.ns, self._post, self.timeout = url.rstrip("/"), org, namespace, post, timeout
        self.log = []   # (op, seconds) for every call, so latency is read from what happened, not re-measured

    def call(self, op, body=None, namespace=None, retries=2):
        body = {"org": self.org, "namespace": namespace or self.ns, **(body or {})}
        t0 = time.perf_counter()
        try:
            if self._post:
                out = self._post(op, body)
            else:
                req = urllib.request.Request(f"{self.url}/v1/{op}", data=json.dumps(body).encode(),
                                             headers={"Content-Type": "application/json"}, method="POST")
                for attempt in range(retries + 1):
                    try:
                        with urllib.request.urlopen(req, timeout=self.timeout) as r:
                            out = json.load(r)
                        break
                    except urllib.error.HTTPError as e:
                        detail = e.read().decode("utf8", "replace")[:400]
                        if e.code in (429, 503) and attempt < retries:
                            time.sleep(1 + attempt); continue
                        raise LoomCodeError(f"{op} -> HTTP {e.code}: {detail}") from None
                    except urllib.error.URLError as e:
                        raise LoomCodeError(f"{op} unreachable: {e.reason}") from None
        finally:
            self.log.append((op, time.perf_counter() - t0))
        return out

    def timed(self, op, body=None, namespace=None):
        t0 = time.perf_counter()
        out = self.call(op, body, namespace)
        return out, time.perf_counter() - t0


# ---------------------------------------------------------------- tokens
class Tokenizer:
    """Token count with the llama-server the stack already runs (Qwen2.5 tokenizer); chars/4 only if it is unreachable,
    and then `kind` says so in the evidence."""

    def __init__(self, url="http://127.0.0.1:11434", fetch=None):
        self.url, self._fetch, self.kind = url.rstrip("/"), fetch, "qwen2.5-llama.cpp"

    def count(self, text):
        if not text:
            return 0
        try:
            if self._fetch:
                return len(self._fetch(text))
            req = urllib.request.Request(f"{self.url}/tokenize", data=json.dumps({"content": text}).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=30) as r:
                return len(json.load(r)["tokens"])
        except Exception:
            self.kind = "approx-chars/4"
            return math.ceil(len(text) / 4)


# ---------------------------------------------------------------- stats
def pct(xs, p):
    """Nearest-rank percentile (no interpolation, so p95 of 30 is a real observation)."""
    if not xs:
        return None
    s = sorted(xs)
    return s[max(0, math.ceil(p / 100 * len(s)) - 1)]


def latency_summary(xs):
    return {"n": len(xs), "p50_s": round(statistics.median(xs), 4) if xs else None, "p95_s": round(pct(xs, 95), 4) if xs else None,
            "max_s": round(max(xs), 4) if xs else None}


def wilson(k, n, z=1.96):
    if n == 0:
        return None
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 3), round(min(1, c + h), 3)]


# ---------------------------------------------------------------- retrieval arm
def search_paths(resp, k=5):
    """Distinct file paths of a code.search response in rank order. Tolerant of the units/results/hits spellings."""
    units = resp.get("results") or resp.get("units") or resp.get("hits") or []
    out = []
    for u in units:
        p = u.get("path") or u.get("file") or (u.get("unit") or {}).get("path")
        if p and p not in out:
            out.append(p)
    return out[:k]


def search_text(resp):
    """What goes into the agent prompt for a Loom answer: the response body an agent would receive, serialised compactly
    (paths, line spans, code, lessons - everything Loom returns, not just the code)."""
    return json.dumps(resp, separators=(",", ":"), ensure_ascii=False)


def hit_at_k(paths, gold, k=5):
    g = {x.lower() for x in gold}
    return any(p.lower() in g for p in paths[:k])


# ---------------------------------------------------------------- change plan (stale-memory arm)
KINDS = ("rename", "signature", "delete", "body", "noop", "bystander")   # body: positive control; noop and bystander: negative controls (code_eval/change_harness.py makes the edits)


def expected_flag(kind):
    """Pre-registered expectation (written before the run): which kinds Loom should flag."""
    return kind in ("rename", "signature", "delete", "body")


def memory_text(name, why):
    return f"We chose to keep `{name}()` as it is because {why}."


WHY = ("callers depend on its exact behaviour", "the output order is relied on by the report step",
       "it is the single place this rule lives", "replacing it earlier broke a nightly job",
       "its error handling matches what the docs promise", "it is cheap and called on every run")


def link_state(mem_resp):
    """Pull the worst code-link state out of a memory.get response. Returns (state, raw links) - 'none' if no link exists yet."""
    m = mem_resp.get("memory") or mem_resp.get("entry") or mem_resp
    links = m.get("code") or m.get("code_links") or mem_resp.get("code") or mem_resp.get("code_links") or []
    if isinstance(links, dict):
        links = links.get("links") or [links]
    states = [(l.get("state") or l.get("code_state") or "") for l in links if isinstance(l, dict)]
    if not states:
        return "none", links
    for s in ("missing", "unresolved", "changed", "moved"):
        if s in states:
            return s, links
    return states[0], links


def classify(rows):
    """rows: [{kind, state_after}] -> confusion by kind and the stale-flag rate on the change kinds."""
    by = {}
    for r in rows:
        d = by.setdefault(r["kind"], {"n": 0, "flagged": 0, "states": {}})
        d["n"] += 1
        flagged = r["state_after"] in FLAGGED
        d["flagged"] += flagged
        d["states"][r["state_after"]] = d["states"].get(r["state_after"], 0) + 1
    for k, d in by.items():
        d["flag_rate"] = round(d["flagged"] / d["n"], 3) if d["n"] else None
        d["wilson95"] = wilson(d["flagged"], d["n"])
    strict_pos = [r for r in rows if r["kind"] in ("rename", "signature", "delete")]
    pos = strict_pos
    ctl = [r for r in rows if r["kind"] in ("noop", "bystander")]
    return {"by_kind": by,
            "stale_flag_rate_rename_signature_delete": (round(sum(r["state_after"] in FLAGGED for r in pos) / len(pos), 3) if pos else None),
            "stale_flag_rate_strict_excluding_moved": (round(sum(r["state_after"] in STRICT for r in strict_pos) / len(strict_pos), 3) if strict_pos else None),
            "n_scripted_changes": len(pos),
            "positive_control_body_flag_rate": (lambda b: round(sum(r["state_after"] in FLAGGED for r in b) / len(b), 3) if b else None)(
                [r for r in rows if r["kind"] == "body"]),
            "false_flag_rate_controls": (round(sum(r["state_after"] in FLAGGED for r in ctl) / len(ctl), 3) if ctl else None)}


# ---------------------------------------------------------------- RAM
def rss_by_process(proc="/proc"):
    """Sum VmRSS (MiB) by process name for every process visible in this PID namespace (the sandbox sees only its own stack)."""
    tot, names = 0.0, {}
    for d in os.listdir(proc):
        if not d.isdigit():
            continue
        try:
            with open(f"{proc}/{d}/status") as f:
                st = dict(l.split(":", 1) for l in f.read().splitlines() if ":" in l)
            kb = int(st.get("VmRSS", "0 kB").split()[0])
            n = st.get("Name", "?").strip()
        except (OSError, ValueError):
            continue
        names[n] = names.get(n, 0) + kb / 1024
        tot += kb / 1024
    return {"total_mib": round(tot, 1), "by_name_mib": {k: round(v, 1) for k, v in sorted(names.items(), key=lambda kv: -kv[1])[:8]}}
