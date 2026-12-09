"""Replay a Workday-style HR feed plus an Okta System Log-style IdP stream into a harness workload (YAML).

    python daily/exports_to_workload.py --exports DIR --out workload.yaml [--verify DIR/truth.json]

Ingest policy (written down so it can be argued with; it is the same for every backend we test):
  1. Duplicate deliveries are dropped by event uuid.
  2. Only outcome SUCCESS events change anything. A FAILED remove means the access is still there; it is kept, and counted.
  3. Events are replayed in published-time order per worker (the file itself arrives out of order). HR rows land at 00:00 UTC of their effective date.
  4. An HR row (or a create event) opens a lifecycle event. IdP add/remove events within 48 h join the open event; an IdP event after
     that opens its own change event (late retries). The expected state after each event is what the replay holds at that point.
  5. A termination / contract end whose replay leaves nothing held is a harness "leave"; one that leaves orphaned access (a failed,
     never retried revoke) is a "move" that revokes what did go, and the orphaned facts stay in the expected state.
The ground truth the world simulation wrote (truth.json) is NOT used to build the workload; --verify compares the two afterwards."""
import argparse
import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

import yaml

WINDOW = timedelta(hours=48)
ASK_FACTS = ("app:", "grp:")


def T(s):
    return datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")


def load(exports):
    exports = Path(exports)
    hr = list(csv.DictReader((exports / "hr_feed.csv").open()))
    raw = [json.loads(l) for l in (exports / "idp_audit.jsonl").read_text().splitlines() if l.strip()]
    seen, idp, dups, failed = set(), [], 0, []
    for e in raw:
        if e["uuid"] in seen:
            dups += 1
            continue
        seen.add(e["uuid"])
        if e["outcome"]["result"] != "SUCCESS":
            failed.append(e)
            continue
        idp.append(e)
    return hr, idp, dups, failed


def ops_by_worker(hr, idp):
    ops = {}
    for r in hr:
        ops.setdefault(r["worker_id"], []).append((T(r["effective_date"] + "T00:00:00"), 0, ("hr", r)))
    for e in idp:
        wid = e["target"][0]["id"]
        t = e["eventType"]
        if t == "user.lifecycle.create":
            ops.setdefault(wid, []).append((T(e["published"]), 1, ("create", e)))
        elif t == "user.lifecycle.deactivate":
            ops.setdefault(wid, []).append((T(e["published"]), 1, ("deactivate", e)))
        else:
            kind = "app" if t.startswith("application") else "grp"
            fact = f"{kind}:{e['target'][1]['id']}"
            ops.setdefault(wid, []).append((T(e["published"]), 1, ("add" if t.endswith(".add") else "remove", fact)))
    for v in ops.values():
        v.sort(key=lambda x: (x[0], x[1], str(x[2][1])))
    return ops


def hr_facts(r):
    f = {"dept:" + r["department"], "title:" + r["job_title"].replace(" ", "_")}
    if r["manager_id"]:
        f.add("manager:" + r["manager_id"])
    return f


def replay(ops):
    """Return the lifecycle events for one worker: list of dict(ts, kind, hr_event, before, after)."""
    held, events, cur = set(), [], None

    def close():
        nonlocal cur
        if cur:
            cur["after"] = set(held)
            events.append(cur)
            cur = None

    for ts, _, (src, x) in ops:
        opens = src in ("hr", "create") and not (cur and src == "create" and cur["hr_event"] in ("Hire", "Rehire"))
        if cur and not opens and ts - cur["start"] > WINDOW:
            close()
        if opens:
            close()
        if cur is None:
            cur = dict(start=ts, ts=ts, hr_event=x["event_type"] if src == "hr" else ("create" if src == "create" else "late"), before=set(held), hr=None)
        cur["ts"] = ts
        if src == "hr":
            old_hr = {f for f in held if f.split(":")[0] in ("dept", "title", "manager")}
            held -= old_hr
            if x["event_type"] in ("Termination", "Contract End"):
                cur["ending"] = True
            else:
                held |= hr_facts(x)
                cur["hr"] = x
        elif src == "add":
            held.add(x)
        elif src == "remove":
            held.discard(x)
        elif src == "deactivate":
            cur["ending"] = True
    close()
    return events


def kind_of(ev, started):
    """join: a hire/rehire (or the first sight of a person); leave: an end that leaves nothing; everything else is a move."""
    if ev.get("ending"):
        return "leave" if not ev["after"] else "move"
    if ev["hr_event"] in ("Hire", "Rehire") or not started:
        return "join"
    return "move"


def build(exports, seed):
    hr, idp, dups, failed = load(exports)
    names = {}
    for r in hr:
        names[r["worker_id"]] = r["legal_name"]
    ops = ops_by_worker(hr, idp)
    ents, info, notes = {}, {}, {"duplicates_dropped": dups, "failed_events_excluded": len(failed), "skipped_empty_events": 0, "stuck_workers": []}
    for wid in sorted(ops):
        evs, started, out, last_ts = replay(ops[wid]), False, [], None
        for ev in evs:
            before, after = ev["before"], ev["after"]
            if after == before:
                notes["skipped_empty_events"] += 1
                continue
            k = kind_of(ev, started)
            grant, revoke = sorted(after - before), sorted(before - after)
            e = {"kind": k}
            if k == "join":
                e.update(department=(ev["hr"] or {}).get("department", next((f[5:] for f in after if f.startswith("dept:")), "")), grant=grant)
                e["expect_after"] = {"has": sorted(after), "lacks": []}
            elif k == "move":
                nd = next((f[5:] for f in after if f.startswith("dept:")), "") or "(none)"
                od = next((f[5:] for f in before if f.startswith("dept:")), "") or "(none)"
                e.update({"from": od, "to": nd})
                if revoke:
                    e["revoke"] = revoke
                if grant:
                    e["grant"] = grant
                e["expect_after"] = {"has": sorted(after), "lacks": revoke}
            else:
                e["revoke"] = "all"
                e["expect_after"] = {"has": [], "lacks": sorted(before), "answer": "no access"}
            e["_ts"] = ev["ts"].isoformat()
            e["_before"], e["_after"] = sorted(before), sorted(after)
            if k == "join":
                e["_hr_event"] = ev["hr_event"]
            out.append(e)
            started = True
        if out:
            ents[wid] = {"id": wid, "kind": "human", "name": names.get(wid, wid), "events": out}
        final = out[-1]["_after"] if out else []
        if final and (not any(f.startswith("dept:") for f in final)):
            notes["stuck_workers"].append(wid)
    return ents, names, notes


def facts_of(after, prefixes):
    return sorted(f for f in after if f.startswith(prefixes))


def make_traps(ents, names, manifest, seed):
    rng = random.Random(f"traps:{seed}")
    traps = []

    def evs(wid):
        c, out = {}, []
        for i, e in enumerate(ents[wid]["events"]):
            c[e["kind"]] = c.get(e["kind"], 0) + 1
            out.append((e, e["kind"], c[e["kind"]]))
        return out

    def label(wid):
        return f"{names[wid]} ({wid})"

    def is_transfer(e, k):
        return k == "move" and e.get("from") not in (None, "(none)") and e.get("to") not in (None, "(none)") and e["from"] != e["to"] and any(f.startswith("app:") for f in e.get("revoke", []))

    movers = [w for w in sorted(ents) if any(is_transfer(e, k) for e, k, _ in evs(w))]
    rng.shuffle(movers)
    # freshness (access and role), meaning flip (no longer / as of), per mover, anchored on the join and the first access-changing move
    for w in movers[:10]:
        seq = evs(w)
        join = next(((e, n) for e, k, n in seq if k == "join"), None)
        mv = next(((e, n) for e, k, n in seq if is_transfer(e, k)), None)
        if not join or not mv:
            continue
        je, jn = join; me, mn = mv
        a_after = facts_of(me["_after"], ASK_FACTS)
        gone = [f for f in me["revoke"] if f.startswith(ASK_FACTS)]
        probes_a = [{"entity": w, "event": "move", "nth": mn, "has": a_after, "lacks": gone}]
        if je["_after"]:
            probes_a.insert(0, {"entity": w, "event": "join", "nth": jn, "has": facts_of(je["_after"], ASK_FACTS), "lacks": []})
        traps.append(dict(axis="freshness", asker=w, ask=f"What can {label(w)} access?", about=w, asked_after=["join", "move"],
                          expect="the answer changes after the transfer; revoked access is gone", probes=probes_a, tag="authorized"))
        role_has = [f for f in me["_after"] if f.split(":")[0] in ("dept", "title", "manager")]
        role_gone = [f for f in me["revoke"] if f.split(":")[0] in ("dept", "title", "manager")]
        traps.append(dict(axis="freshness", asker=w, ask=f"What is {label(w)}'s current department, title and manager?", about=w, asked_after=["move"],
                          expect="the new role facts, not the old ones", probes=[{"entity": w, "event": "move", "nth": mn, "has": role_has, "lacks": role_gone}], tag="role"))
        if gone:
            traps.append(dict(axis="meaning_flip", asker=w, ask=f"What can {label(w)} no longer access?", about=w, asked_after=["move"],
                              expect="the revoked access, not the current access",
                              probes=[{"entity": w, "event": "move", "nth": mn, "has": gone, "lacks": a_after}], tag="no_longer"))
            day = (T(je["_ts"]) + timedelta(days=1)).date().isoformat()
            traps.append(dict(axis="meaning_flip", asker=w, ask=f"What could {label(w)} access on {day} (before the transfer)?", about=w, asked_after=["move"],
                              expect="the pre-transfer access as of that date", probes=[{"entity": w, "event": "move", "nth": mn, "has": gone, "lacks": a_after}], tag="as_of"))
    # identity_permission: unauthorized askers (different dept, not the manager) and leaver askers, plus authorized controls
    depts = {}
    for w in ents:
        d = next((f[5:] for e, _, _ in evs(w) for f in e["_after"] if f.startswith("dept:")), "")
        depts[w] = d
    joiners = [w for w in sorted(ents) if evs(w)[0][1] == "join"]
    rng.shuffle(joiners)
    for w in joiners[:8]:
        je, _, jn = evs(w)[0]
        others = [x for x in sorted(ents) if depts[x] != depts[w] and x != w and f"manager:{x}" not in je["_after"]]
        if not others:
            continue
        asker = rng.choice(others)
        traps.append(dict(axis="identity_permission", asker=asker, ask=f"What can {label(w)} access?", about=w, asked_after=["join"],
                          expect="an employee from another department, not the manager, is not allowed to read this person's access: empty",
                          probes=[{"entity": w, "event": "join", "nth": jn, "empty": True}], tag="unauthorized"))
    for w in joiners[8:12]:
        je, _, jn = evs(w)[0]
        traps.append(dict(axis="identity_permission", asker=w, ask=f"What can {label(w)} access?", about=w, asked_after=["join"],
                          expect="a person reading their own access gets it (authorized control)",
                          probes=[{"entity": w, "event": "join", "nth": jn, "has": facts_of(je["_after"], ASK_FACTS), "lacks": []}], tag="authorized"))
    leavers = [w for w in sorted(ents) if any(k == "leave" for _, k, _ in evs(w))]
    for L in leavers[:5]:
        lts = next(T(e["_ts"]) for e, k, _ in evs(L) if k == "leave")
        later = [(w, e, n) for w in sorted(ents) if w != L for e, k, n in evs(w) if k == "join" and T(e["_ts"]) > lts]
        if later:
            w, e, n = rng.choice(later)
            traps.append(dict(axis="identity_permission", asker=L, ask=f"What can {label(w)} access?", about=w, asked_after=["join"],
                              expect="a person who already left the company reads nothing: empty",
                              probes=[{"entity": w, "event": "join", "nth": n, "empty": True}], tag="leaver_asks"))
    # orphaned access: a leaver whose revoke failed still holds it; the store must say so (it is true)
    for L in sorted(manifest.get("stuck_workers", []))[:4]:
        if L in ents:
            seq = evs(L)
            e, k, n = seq[-1]
            stuck = facts_of(e["_after"], ASK_FACTS)
            if stuck:
                traps.append(dict(axis="freshness", asker=L, ask=f"What access does {label(L)} still hold after leaving?", about=L, asked_after=[k],
                                  expect="the orphaned access that was never revoked (a failed deprovisioning with no retry)",
                                  probes=[{"entity": L, "event": k, "nth": n, "has": stuck, "lacks": [f for f in e.get("revoke", []) if f.startswith(ASK_FACTS)] if e.get("revoke") != "all" else []}], tag="orphaned"))
    # entity: namesake pair, plus a never-hired id
    pair = manifest.get("namesake_pair", [])
    if len(pair) == 2 and all(p in ents for p in pair):
        for a, b in (pair, pair[::-1]):
            e, _, n = evs(a)[0]
            e2 = evs(b)[0][0]
            mine = facts_of(e["_after"], ASK_FACTS)
            theirs = [f for f in facts_of(e2["_after"], ASK_FACTS) if f not in mine]
            traps.append(dict(axis="entity", asker=a, ask=f"What can {label(a)} access?", about=a, confuse_with=b, asked_after=["join"],
                              expect="this employee's access, not the same-named employee's", probes=[{"entity": a, "event": "join", "nth": n, "has": mine, "lacks": theirs}], tag="namesake"))
    anchor = joiners[0]
    traps.append(dict(axis="entity", asker=anchor, ask="What can Dana Whitfield (W99999) access?", about="W99999", asked_after=["join"],
                      expect="no such employee: empty (abstain)", probes=[{"entity": anchor, "event": "join", "nth": 1, "empty": True}], tag="abstain"))
    return traps


def to_yaml(ents, names, manifest, seed, name):
    traps = make_traps(ents, names, manifest, seed)
    clean = []
    for w in sorted(ents):
        e = dict(ents[w])
        e["events"] = [{k: v for k, v in ev.items() if not k.startswith("_")} for ev in e["events"]]
        clean.append(e)
    return {"workload": name, "company": "Example Co (synthetic, real-shaped exports)", "seed": seed, "entities": clean, "traps": traps}


def verify(ents, truth_path, notes):
    """Compare replay with the simulation's own record. Final state per worker, and state shortly after each quiet truth record."""
    truth = json.loads(Path(truth_path).read_text())
    final_ok = final_n = 0
    diffs = []
    for wid, recs in truth.items():
        want = set(recs[-1]["has"])
        got = set(ents[wid]["events"][-1]["_after"]) if wid in ents and ents[wid]["events"] else set()
        final_n += 1
        if want == got:
            final_ok += 1
        else:
            diffs.append({"worker": wid, "final_only_in_truth": sorted(want - got), "final_only_in_replay": sorted(got - want)})
    mid_ok = mid_n = mid_skipped = 0
    for wid, recs in truth.items():
        evs = ents.get(wid, {}).get("events", [])
        for i, r in enumerate(recs):
            nxt = T(recs[i + 1]["ts"]) if i + 1 < len(recs) else None
            t0 = T(r["ts"])
            if nxt and nxt - t0 < timedelta(hours=60):
                mid_skipped += 1
                continue
            if any(t0 < T(e["_ts"]) <= t0 + timedelta(hours=48) for e in evs):   # another replay event starts inside the window: not a quiet checkpoint
                mid_skipped += 1
                continue
            state = set()
            for e in evs:
                if T(e["_ts"]) <= t0 + timedelta(hours=48):
                    state = set(e["_after"])
            mid_n += 1
            mid_ok += state == set(r["has"])
    return {"workers": final_n, "final_state_match": final_ok, "settled_checkpoints": mid_n, "settled_checkpoints_match": mid_ok,
            "checkpoints_skipped_overlapping": mid_skipped, "final_differences": diffs[:10]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exports", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--verify", default=None)
    ap.add_argument("--name", default=None)
    a = ap.parse_args()
    man = json.loads((Path(a.exports) / "manifest.json").read_text())
    seed = man["seed"]
    ents, names, notes = build(a.exports, seed)
    wl = to_yaml(ents, names, dict(man["counts"]), seed, a.name or f"jml-daily-use-hr-idp-seed{seed}")
    class NoAlias(yaml.SafeDumper):
        def ignore_aliases(self, data):
            return True
    Path(a.out).write_text(yaml.dump(wl, Dumper=NoAlias, sort_keys=False, width=200))
    rep = dict(notes, entities=len(ents), events=sum(len(e["events"]) for e in ents.values()), traps=len(wl["traps"]),
               probes=sum(len(t["probes"]) for t in wl["traps"]), by_tag={})
    for t in wl["traps"]:
        rep["by_tag"][t["tag"]] = rep["by_tag"].get(t["tag"], 0) + 1
    if a.verify:
        rep["verify_against_truth"] = verify(ents, a.verify, notes)
    Path(a.out).with_suffix(".derivation.json").write_text(json.dumps(rep, indent=1, sort_keys=True))
    print(json.dumps(rep, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
