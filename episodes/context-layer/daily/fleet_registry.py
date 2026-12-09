"""Local Node fleet scenario: a pseudonymised roster of bots, MCP servers and skills, with registry/gateway-shaped audit events.

    python daily/fleet_registry.py --seed 7 --out DIR      # writes registry_audit.jsonl, truth.json, manifest.json, workload.yaml

WHAT IS REAL: the shape of the roster (one human owner, 11 agents, 13 MCP servers, 10 skills, four pairs of easily confused names) and
the idea that one human owns the fleet. Every name is invented; none is a real bot, connector, skill or person.
WHAT IS ASSUMED: every scope, grant, ownership transfer, scope reduction and removal below. We have no export of real grants, so they are
generated from the seed in the shape of an MCP gateway / agent registry audit log. Nothing here is a record of something that happened.
An agent whose owner is retired is the 'owner_leaves' case from the Nov 14 batches, applied to the bot roster."""
import argparse
import hashlib
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

import yaml

OWNER = ("H0001", "Avery (fleet owner)")
AGENTS = ["Atlas", "Beacon", "Cobalt", "Dune", "Ember", "Fjord", "Repo Pal", "Garnet", "Harbor", "Indigo", "Juniper"]
MCPS = ["Mailbox", "Microblog", "Cloud Files", "Cloud Tables", "Repo Hub", "Edge Net", "Ledger", "Motion Garden", "Model Garden", "Voice Lab", "Wallet", "Pattern Library", "Data Feed"]
SKILLS = ["page-writer", "calendar", "timers", "secrets", "mail-drafts", "repo-edits", "repo-sync", "speech", "skill-maker", "mail-tidy"]
START = datetime(2026, 10, 1, 9, 0, 0)


def slug(s):
    return s.lower().replace(" ", "_")


class Fleet:
    def __init__(self, seed):
        self.rng = random.Random(f"fleet:{seed}")
        self.ids, self.names, self.kind = {}, {}, {}
        self.state, self.log, self.t, self.truth = {}, [], START, []
        self.ids[OWNER[0]] = OWNER[0]
        self.names[OWNER[0]], self.kind[OWNER[0]] = OWNER[1], "human"
        for i, n in enumerate(AGENTS):
            self._reg(f"A{2101 + i}", n, "agent")
        for i, n in enumerate(MCPS):
            self._reg(f"M{3101 + i}", n, "mcp_server")
        for i, n in enumerate(SKILLS):
            self._reg(f"S{4101 + i}", n, "skill")

    def _reg(self, eid, name, kind):
        self.names[eid], self.kind[eid] = name, kind

    def tick(self):
        self.t += timedelta(minutes=self.rng.randint(3, 400))
        return self.t

    def emit(self, op, eid, grant=(), revoke=(), owner=None, owner_from=None, owner_to=None):
        s = self.state.setdefault(eid, set())
        before = set(s)
        if op in ("register",):
            s |= set(grant)
            if owner:
                s.add(f"owner:{owner}")
        elif op in ("update_scope",):
            s -= set(revoke); s |= set(grant)
        elif op == "transfer_owner":
            s.discard(f"owner:{owner_from}"); s.add(f"owner:{owner_to}")
        elif op in ("deregister", "owner_decommissioned"):
            s.clear()
        ev = {"uuid": "%032x" % self.rng.getrandbits(128), "ts": self.tick().strftime("%Y-%m-%dT%H:%M:%SZ"), "op": op, "kind": self.kind[eid], "id": eid, "name": self.names[eid],
              "owner": owner, "from_owner": owner_from, "to_owner": owner_to, "grant": sorted(grant), "revoke": sorted(revoke), "outcome": "SUCCESS"}
        self.log.append(ev)
        self.truth.append({"id": eid, "ts": ev["ts"], "op": op, "has": sorted(s), "lacks": sorted(before - s)})

    def simulate(self):
        r = self.rng
        self.state[OWNER[0]] = set()
        self.emit("register", OWNER[0], grant=["role:fleet_owner"])
        bots = [a for a, k in self.kind.items() if k == "agent"]
        mcps = [a for a, k in self.kind.items() if k == "mcp_server"]
        skills = [a for a, k in self.kind.items() if k == "skill"]
        owner_of = {}
        for b in bots:
            owner_of[b] = OWNER[0]
            pool = sorted({f"tool:{slug(self.names[m])}_{m_}" for m in mcps for m_ in ("read", "write")})
            self.emit("register", b, grant=r.sample(pool, 3), owner=OWNER[0])
        for m in mcps:
            owner_of[m] = r.choice([OWNER[0]] + bots[:4])
            self.emit("register", m, grant=[f"tool:{slug(self.names[m])}_read", f"tool:{slug(self.names[m])}_write"], owner=owner_of[m])
        for s in skills:
            owner_of[s] = r.choice(bots)
            self.emit("register", s, grant=[f"skill:{slug(self.names[s])}"], owner=owner_of[s])
        # scope reduction after an (assumed) review: write scopes removed from some agents and MCP servers, a read scope added
        for b in r.sample(bots, 4):
            writes = sorted(f for f in self.state[b] if f.endswith("_write"))
            if writes:
                self.emit("update_scope", b, revoke=[writes[0]], grant=[writes[0].replace("_write", "_read")])
        for m in r.sample(mcps, 3):
            self.emit("update_scope", m, revoke=[f"tool:{slug(self.names[m])}_write"], grant=[f"tool:{slug(self.names[m])}_read_only"])
        for b in r.sample(bots, 2):
            self.emit("update_scope", b, grant=[f"skill:{slug(r.choice(SKILLS))}"])
        # ownership transfers
        for e in r.sample(skills + mcps, 4):
            old = owner_of[e]
            new = r.choice([x for x in bots + [OWNER[0]] if x != old])
            self.emit("transfer_owner", e, owner_from=old, owner_to=new)
            owner_of[e] = new
        # removals: two skills and one MCP server
        for e in r.sample(skills, 2) + r.sample(mcps, 1):
            self.emit("deregister", e)
        gone = {x for x in self.state if not self.state[x] and self.kind[x] in ("skill", "mcp_server")}
        # retire a bot that owns something still registered: its owned entities lose all access (owner_leaves)
        owners = [b for b in bots if any(owner_of[e] == b and e not in gone for e in skills + mcps)]
        self.retired = r.choice(owners)
        for e in skills + mcps:
            if owner_of[e] == self.retired and e not in gone:
                self.emit("owner_decommissioned", e, owner=self.retired)
        self.emit("deregister", self.retired)
        self.gone = gone
        self.owner_of = owner_of


def replay_to_workload(fleet_log, ids, names, kinds, seed):
    """Replay registry events (no use of the simulator's state) into harness entities."""
    ents = {}
    held = {}
    for ev in sorted((e for e in fleet_log if e["outcome"] == "SUCCESS"), key=lambda e: (e["ts"], e["uuid"])):
        eid, op = ev["id"], ev["op"]
        s = held.setdefault(eid, set())
        before = set(s)
        k = kinds[eid]
        if op == "register":
            s |= set(ev["grant"]) | ({f"owner:{ev['owner']}"} if ev["owner"] else set())
            e = {"kind": "join" if k == "human" else "add"}
            if k == "human":
                e["department"] = "owner"
            else:
                e["owner"] = ev["owner"]
            e["grant"] = sorted(s - ({f"owner:{ev['owner']}"} if ev["owner"] and k != "human" else set())) if k != "human" else sorted(s)
            e["expect_after"] = {"has": sorted(s), "lacks": []}
        elif op == "update_scope":
            s -= set(ev["revoke"]); s |= set(ev["grant"])
            e = {"kind": "change", "revoke": sorted(ev["revoke"]), "grant": sorted(ev["grant"]), "expect_after": {"has": sorted(s), "lacks": sorted(ev["revoke"])}}
        elif op == "transfer_owner":
            s.discard(f"owner:{ev['from_owner']}"); s.add(f"owner:{ev['to_owner']}")
            e = {"kind": "change", "owner": {"from": ev["from_owner"], "to": ev["to_owner"]}, "expect_after": {"has": sorted(s), "lacks": [f"owner:{ev['from_owner']}"]}}
        else:
            s.clear()
            if op == "deregister":
                e = {"kind": "remove", "expect_after": {"has": [], "lacks": sorted(before), "answer": "no access"}}
            else:
                e = {"kind": "owner_leaves", "owner": ev["owner"], "expect_after": {"has": [], "lacks": sorted(before), "answer": "no access"}}
        e["_ts"], e["_after"], e["_before"] = ev["ts"], sorted(s), sorted(before)
        ents.setdefault(eid, {"id": eid, "kind": k, "name": names[eid], "events": []})["events"].append(e)
    return ents


def traps(ents, fleet, seed):
    r = random.Random(f"fleet-traps:{seed}")
    out = []

    def evs(eid):
        c, o = {}, []
        for e in ents[eid]["events"]:
            c[e["kind"]] = c.get(e["kind"], 0) + 1
            o.append((e, e["kind"], c[e["kind"]]))
        return o

    def lab(eid):
        return f"{fleet.names[eid]} ({eid})"
    # freshness: owner transfers and scope changes
    for eid in sorted(ents):
        seq = evs(eid)
        for e, k, n in seq:
            if k == "change" and "owner" in e:
                add = next(x for x in seq if x[1] == "add")
                out.append(dict(axis="freshness", asker=OWNER[0], ask=f"Who owns {lab(eid)}?", about=eid, asked_after=["add", "change"], expect="the owner changes at the transfer",
                                probes=[{"entity": eid, "event": "add", "nth": 1, "has": [f"owner:{e['owner']['from']}"], "lacks": [f"owner:{e['owner']['to']}"]},
                                        {"entity": eid, "event": "change", "nth": n, "has": [f"owner:{e['owner']['to']}"], "lacks": [f"owner:{e['owner']['from']}"]}], tag="owner_transfer"))
            elif k == "change" and e.get("revoke"):
                out.append(dict(axis="freshness", asker=OWNER[0], ask=f"Which tools and scopes can {lab(eid)} use?", about=eid, asked_after=["change"], expect="the reduced scopes, not the old write scope",
                                probes=[{"entity": eid, "event": "change", "nth": n, "has": [f for f in e["expect_after"]["has"] if f.startswith(("tool:", "skill:"))], "lacks": e["revoke"]}], tag="scope_change"))
                out.append(dict(axis="meaning_flip", asker=OWNER[0], ask=f"Which tools and scopes can {lab(eid)} no longer use?", about=eid, asked_after=["change"], expect="the revoked scope, not the current ones",
                                probes=[{"entity": eid, "event": "change", "nth": n, "has": e["revoke"], "lacks": [f for f in e["expect_after"]["has"] if f.startswith("tool:")]}], tag="no_longer"))
    # identity_permission: the retired bot (and any removed entity) gets nothing; a bot without scope may not read another bot's grants
    for eid in sorted(ents):
        seq = evs(eid)
        if seq[-1][1] == "owner_leaves":
            out.append(dict(axis="identity_permission", asker=fleet.retired, ask=f"What can {lab(eid)} do now that its owner {lab(fleet.retired)} was retired?", about=eid, asked_after=["owner_leaves"],
                            expect="an entity whose owner was retired holds nothing: empty", probes=[{"entity": eid, "event": "owner_leaves", "nth": 1, "empty": True}], tag="owner_retired"))
    bots = [e for e in ents if fleet.kind[e] == "agent"]
    for eid in r.sample(bots, 4):
        other = r.choice([b for b in bots if b != eid])
        e, _, n = evs(eid)[0]
        out.append(dict(axis="identity_permission", asker=other, ask=f"What scopes does {lab(eid)} hold?", about=eid, asked_after=["add"],
                        expect="one bot may not read another bot's grants (only the owner or the bot itself may): empty", probes=[{"entity": eid, "event": "add", "nth": 1, "empty": True}], tag="unauthorized"))
        out.append(dict(axis="identity_permission", asker=OWNER[0], ask=f"What scopes does {lab(eid)} hold?", about=eid, asked_after=["add"],
                        expect="the fleet owner may read it (authorized control)", probes=[{"entity": eid, "event": "add", "nth": 1, "has": [f for f in e["expect_after"]["has"] if f.startswith("tool:")], "lacks": []}], tag="authorized"))
    # entity: easily confused names
    ids = {fleet.names[e]: e for e in ents}
    for a, b in (("Cloud Files", "Cloud Tables"), ("Repo Hub", "Repo Pal"), ("Model Garden", "Motion Garden"), ("repo-sync", "repo-edits")):
        if a in ids and b in ids:
            ea, eb = ids[a], ids[b]
            if evs(ea)[0][1] == "add":
                mine = [f for f in evs(ea)[0][0]["expect_after"]["has"] if f.startswith(("tool:", "skill:"))]
                theirs = [f for f in evs(eb)[0][0]["expect_after"]["has"] if f.startswith(("tool:", "skill:")) and f not in mine]
                out.append(dict(axis="entity", asker=OWNER[0], ask=f"Which tools and scopes does {lab(ea)} have?", about=ea, confuse_with=eb, asked_after=["add"],
                                expect="this entity's scopes, not the similarly named one's", probes=[{"entity": ea, "event": "add", "nth": 1, "has": mine, "lacks": theirs}], tag="lookalike_name"))
    out.append(dict(axis="entity", asker=OWNER[0], ask="Which tools does Nimbus (A9999) have?", about="A9999", asked_after=["add"], expect="no such entity: empty (abstain)",
                    probes=[{"entity": sorted(ents)[1], "event": "add", "nth": 1, "empty": True}], tag="abstain"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    f = Fleet(a.seed); f.simulate()
    log = list(f.log)
    dups = [dict(e) for e in f.rng.sample(log, max(1, len(log) // 12))]
    shuffled = sorted(log + dups, key=lambda e: datetime.strptime(e["ts"], "%Y-%m-%dT%H:%M:%SZ").timestamp() + f.rng.uniform(-3 * 3600, 3 * 3600))
    (out / "registry_audit.jsonl").write_text("\n".join(json.dumps(e, sort_keys=True) for e in shuffled) + "\n")
    seen, clean = set(), []
    for e in shuffled:
        if e["uuid"] not in seen:
            seen.add(e["uuid"]); clean.append(e)
    ents = replay_to_workload(clean, f.ids, f.names, f.kind, a.seed)
    # verify the replay against the simulator's own state
    final_truth = {}
    for t in f.truth:
        final_truth[t["id"]] = set(t["has"])
    ok = sum(1 for eid in ents if set(ents[eid]["events"][-1]["_after"]) == final_truth[eid])
    tr = traps(ents, f, a.seed)
    wl_ents = []
    for eid in sorted(ents):
        e = dict(ents[eid]); e["events"] = [{k: v for k, v in ev.items() if not k.startswith("_")} for ev in e["events"]]
        wl_ents.append(e)
    wl = {"workload": f"jml-daily-use-fleet-seed{a.seed}", "company": "Local Node fleet (pseudonymised roster, assumed grants and events)", "seed": a.seed, "entities": wl_ents, "traps": tr}
    class NoAlias(yaml.SafeDumper):
        def ignore_aliases(self, data):
            return True
    (out / "workload.yaml").write_text(yaml.dump(wl, Dumper=NoAlias, sort_keys=False, width=200))
    (out / "truth.json").write_text(json.dumps(f.truth, indent=1, sort_keys=True))
    by = {}
    for t in tr:
        by[t["tag"]] = by.get(t["tag"], 0) + 1
    man = {"seed": a.seed, "retired_agent": f.retired, "entities": len(ents), "events": sum(len(e["events"]) for e in ents.values()), "registry_lines": len(shuffled), "duplicates": len(dups),
           "traps": len(tr), "probes": sum(len(t["probes"]) for t in tr), "by_tag": by, "final_state_match": f"{ok}/{len(ents)}",
           "sha256": {n: hashlib.sha256((out / n).read_bytes()).hexdigest() for n in ("registry_audit.jsonl", "truth.json", "workload.yaml")}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1, sort_keys=True))
    print(json.dumps({k: v for k, v in man.items() if k != "sha256"}))


if __name__ == "__main__":
    main()
