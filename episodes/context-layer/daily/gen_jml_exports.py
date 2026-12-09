"""Synthetic joiner/mover/leaver history shaped like real exports: a Workday-style HR feed (hr_feed.csv) and an
Okta System Log-style identity-provider audit stream (idp_audit.jsonl), plus the ground truth (truth.json) the world
simulation knows. No real people, systems or records: every name, id and event here is generated from the seed.

    python daily/gen_jml_exports.py --seed 7 --out DIR [--people 28] [--days 60]

Same seed, same bytes. The simulation is event sourced: every effective event (hire, transfer, job change,
termination, contract end, rehire) changes a person's held facts, writes one HR row, writes IdP events (with 0..1 day lag),
and appends a truth record. Real-world mess is injected on top: duplicate deliveries, out of order delivery, and failed
deprovisioning (some retried later, some never, which leaves real orphaned access that the truth keeps)."""
import argparse
import csv
import hashlib
import json
import random
from datetime import datetime, timedelta, date
from pathlib import Path

DEPTS = {
    "support": {"apps": ["zendesk", "slack", "google_workspace"], "groups": ["support-agents"], "titles": ["support agent", "support lead"]},
    "finance": {"apps": ["netsuite", "expensify", "slack", "google_workspace"], "groups": ["finance-ledger-read"], "titles": ["finance analyst", "finance manager"]},
    "engineering": {"apps": ["github", "aws_console", "pagerduty", "slack", "google_workspace"], "groups": ["eng-all", "oncall"], "titles": ["platform engineer", "staff engineer"]},
    "sales": {"apps": ["salesforce", "gong", "slack", "google_workspace"], "groups": ["sales-all"], "titles": ["account executive", "sales manager"]},
    "people_ops": {"apps": ["workday", "slack", "google_workspace"], "groups": ["hr-restricted"], "titles": ["people partner", "people ops lead"]},
}
COMMON = {"slack", "google_workspace"}
FIRST = ["Alice", "Bob", "Carol", "David", "Eve", "Frank", "Grace", "Henry", "Ivy", "Jack", "Kate", "Liam", "Mia", "Noah",
         "Olivia", "Paul", "Quinn", "Rosa", "Sam", "Tara", "Uma", "Victor", "Wendy", "Xena", "Yuri", "Zara"]
LAST = ["Adams", "Baker", "Clark", "Dixon", "Evans", "Foster", "Grant", "Hart", "Ito", "Jones", "King", "Lane", "Moss", "Nolan",
        "Olsen", "Perry", "Quill", "Rice", "Stone", "Tate"]
START = date(2026, 9, 1)
FAIL_REASON = "Deprovisioning error: downstream API timeout"


def is_lead(title):
    return title.endswith("lead") or title.endswith("manager")


def dept_facts(dept, title, manager):
    d = DEPTS[dept]
    f = {"dept:" + dept, "title:" + title.replace(" ", "_")}
    if manager:
        f.add("manager:" + manager)
    f |= {"app:" + a for a in d["apps"]} | {"grp:" + g for g in d["groups"]}
    if is_lead(title):
        f.add("grp:managers")
    return f


class World:
    def __init__(self, seed, attempt, people, days):
        self.rng = random.Random(f"{seed}:{attempt}")
        self.people, self.days = people, days
        self.hr, self.idp, self.truth = [], [], {}
        self.counts = dict(transfer=0, job_change=0, termination=0, contract_end=0, rehire=0, failed=0, retried=0, stuck=0, mgr_reassign=0)
        self.w = {}            # id -> dict(name,type,dept,title,manager,held,active,end_date)
        self.stuck_ids = set()
        self.last = {}

    # --- helpers
    def when(self, d, lag=0):
        dd = START + timedelta(days=d + lag)
        r = self.rng
        return datetime(dd.year, dd.month, dd.day, r.randint(9, 17), r.randint(0, 59), r.randint(0, 59))

    def wt(self, wid, d, lag=0):
        """A timestamp for this worker's next IdP event: never earlier than the worker's previous one, so truth order == file order."""
        c = self.when(d, lag)
        last = self.last.get(wid)
        if last and c <= last:
            c = last + timedelta(seconds=self.rng.randint(1, 1800))
        self.last[wid] = c
        return c

    def mgr_for(self, dept, exclude):
        c = sorted(i for i, p in self.w.items() if p["active"] and p["dept"] == dept and is_lead(p["title"]) and i != exclude)
        return self.rng.choice(c) if c else ""

    def hr_row(self, wid, event, d, end_date=""):
        p = self.w[wid]
        self.hr.append(dict(worker_id=wid, legal_name=p["name"], worker_type=p["type"], event_type=event, effective_date=(START + timedelta(days=d)).isoformat(),
                            department=p["dept"], job_title=p["title"], manager_id=p["manager"], end_date=end_date))

    def idp_event(self, etype, ts, wid, target=None, ok=True, msg=""):
        tg = [{"id": wid, "type": "User", "alternateId": self.w[wid]["email"]}]
        if target:
            tg.append({"id": target[1], "type": "AppInstance" if target[0] == "app" else "UserGroup", "displayName": target[1]})
        ev = {"uuid": "%032x" % self.rng.getrandbits(128), "published": ts.strftime("%Y-%m-%dT%H:%M:%S.000Z"), "eventType": etype,
              "displayMessage": msg or etype, "actor": {"id": "system", "type": "SystemPrincipal"},
              "outcome": {"result": "SUCCESS" if ok else "FAILURE", "reason": "" if ok else FAIL_REASON}, "target": tg}
        self.idp.append(ev)
        return ev

    def record(self, wid, ts, event, lacks_before):
        p = self.w[wid]
        h = sorted(p["held"])
        self.truth.setdefault(wid, []).append({"worker_id": wid, "ts": ts.strftime("%Y-%m-%dT%H:%M:%SZ"), "event": event, "dept": p["dept"], "title": p["title"],
                                               "manager": p["manager"], "has": h, "lacks": sorted(lacks_before - set(h))})

    def apply_diff(self, wid, d, new_facts, event, fail_p=0.0, retry_p=0.5, final=False):
        """Move the person to new_facts. Removes of apps/groups go through the IdP and may fail."""
        p, r = self.w[wid], self.rng
        before = set(p["held"])
        lag = r.randint(0, 1)
        add, rem = sorted(new_facts - before), sorted(before - new_facts)
        t_last = self.when(d, lag)
        for f in add:
            kind = f.split(":")[0]
            if kind in ("app", "grp"):
                t_last = self.wt(wid, d, lag)
                self.idp_event(("application" if kind == "app" else "group") + ".user_membership.add", t_last, wid, (kind, f.split(":")[1]))
        held = set(before) | set(add)
        for f in rem:
            kind, name = f.split(":", 1)
            if kind not in ("app", "grp"):
                held.discard(f)      # dept/title/manager live in the HR feed, which has no failure mode here
                continue
            etype = ("application" if kind == "app" else "group") + ".user_membership.remove"
            if r.random() < fail_p:
                self.counts["failed"] += 1
                t_last = self.wt(wid, d, lag)
                self.idp_event(etype, t_last, wid, (kind, name), ok=False)
                if r.random() < retry_p:
                    self.counts["retried"] += 1
                    self.pending.append((d + lag + r.randint(1, 3), wid, f))   # retry later; access stays until then
                    held.add(f)
                else:
                    self.counts["stuck"] += 1
                    self.stuck_ids.add(wid)
                    held.add(f)                                                   # never retried: orphaned access is real
            else:
                t_last = self.wt(wid, d, lag)
                self.idp_event(etype, t_last, wid, (kind, name))
                held.discard(f)
        p["held"] = held
        self.record(wid, t_last, event, before)

    def settle_pending(self, d):
        for item in sorted(x for x in self.pending if x[0] == d):
            _, wid, f = item
            kind, name = f.split(":", 1)
            ts = self.wt(wid, d)
            self.idp_event(("application" if kind == "app" else "group") + ".user_membership.remove", ts, wid, (kind, name), msg="retry")
            before = set(self.w[wid]["held"])
            self.w[wid]["held"].discard(f)
            self.record(wid, ts, "retry_revoke", before)
        self.pending = [x for x in self.pending if x[0] != d]

    # --- lifecycle events
    def hire(self, wid, d, rehire=False):
        p, r = self.w[wid], self.rng
        dept = r.choice([x for x in DEPTS if x != p["dept"]]) if rehire else p["dept"]
        p.update(dept=dept, title=r.choice(DEPTS[dept]["titles"]), active=True)
        p["manager"] = self.mgr_for(dept, wid)
        p["held"] = set(p.get("held", set())) if rehire else set()
        if p["type"] == "contractor" and not rehire:
            p["end_date"] = d + r.randint(30, 50)
        self.hr_row(wid, "Rehire" if rehire else "Hire", d, end_date=(START + timedelta(days=p["end_date"])).isoformat() if p["end_date"] is not None and not rehire else "")
        before = set(p["held"])
        facts = dept_facts(dept, p["title"], p["manager"])
        t_last = self.wt(wid, d)
        self.idp_event("user.lifecycle.create", t_last, wid, msg="rehire" if rehire else "create")
        for f in sorted(facts - before):
            kind = f.split(":")[0]
            if kind in ("app", "grp"):
                t_last = self.wt(wid, d)
                self.idp_event(("application" if kind == "app" else "group") + ".user_membership.add", t_last, wid, (kind, f.split(":")[1]))
        p["held"] = before | facts
        self.record(wid, t_last, "rehire" if rehire else "hire", before)
        if rehire:
            self.counts["rehire"] += 1

    def transfer(self, wid, d):
        p, r = self.w[wid], self.rng
        old_dept = p["dept"]
        dept = r.choice([x for x in DEPTS if x != old_dept])
        p.update(dept=dept, title=r.choice(DEPTS[dept]["titles"]))
        p["manager"] = self.mgr_for(dept, wid)
        self.hr_row(wid, "Transfer", d)
        keep = {f for f in p["held"] if f.startswith("app:") and f[4:] in COMMON}
        self.apply_diff(wid, d, dept_facts(dept, p["title"], p["manager"]) | keep, "transfer", fail_p=0.04)
        self.counts["transfer"] += 1
        self.reassign_reports(wid, d + 1)

    def job_change(self, wid, d):
        p, r = self.w[wid], self.rng
        p["title"] = r.choice([t for t in DEPTS[p["dept"]]["titles"] if t != p["title"]])
        p["manager"] = self.mgr_for(p["dept"], wid)
        self.hr_row(wid, "Job Change", d)
        keep = {f for f in p["held"] if f.startswith(("app:", "grp:")) and f != "grp:managers"}
        self.apply_diff(wid, d, dept_facts(p["dept"], p["title"], p["manager"]) | keep, "job_change")
        self.counts["job_change"] += 1
        self.reassign_reports(wid, d + 1)

    def end(self, wid, d, contract):
        p = self.w[wid]
        self.hr_row(wid, "Contract End" if contract else "Termination", d)
        p["active"] = False
        self.apply_diff(wid, d, set(), "contract_end" if contract else "termination", fail_p=0.10)
        self.counts["contract_end" if contract else "termination"] += 1
        self.reassign_reports(wid, d + 1)
        lag = self.rng.randint(0, 1)
        self.idp_event("user.lifecycle.deactivate", self.wt(wid, d, lag), wid)

    def reassign_reports(self, boss, d):
        self.queue.append((d, boss))          # handled at the start of day d, when the reports' state is current

    def run_reassignments(self, d):
        for item in sorted(x for x in self.queue if x[0] == d):
            boss = item[1]
            p = self.w[boss]
            for wid in sorted(self.w):
                q = self.w[wid]
                if q["active"] and q["manager"] == boss and (not p["active"] or p["dept"] != q["dept"] or not is_lead(p["title"])):
                    new = self.mgr_for(q["dept"], wid)
                    q["manager"] = new
                    self.hr_row(wid, "Job Change", d)
                    keep = {f for f in q["held"] if f.startswith(("app:", "grp:"))}
                    self.apply_diff(wid, d, dept_facts(q["dept"], q["title"], new) | keep, "manager_change")
                    self.counts["mgr_reassign"] += 1
        self.queue = [x for x in self.queue if x[0] != d]

    # --- run
    def simulate(self):
        r = self.rng
        self.pending, self.queue = [], []
        names = [(r.choice(FIRST), r.choice(LAST)) for _ in range(self.people)]
        a, b = r.sample(range(self.people), 2)
        names[b] = names[a]                                   # the namesake pair
        hire_day = {}
        for i in range(self.people):
            wid = "W%05d" % (10001 + i)
            f, l = names[i]
            self.w[wid] = dict(name=f"{f} {l}", email=f"{f.lower()}.{l.lower()}{i if names.count(names[i]) > 1 else ''}@example.test", type="employee" if r.random() < 0.85 else "contractor",
                               dept=r.choice(list(DEPTS)), title="", manager="", held=set(), active=False, end_date=None)
            hire_day[wid] = r.randint(0, 3) if i < int(self.people * 0.6) else r.randint(4, max(4, self.days - 25))
        # the namesakes must sit in different departments
        ids = sorted(self.w)
        while self.w[ids[a]]["dept"] == self.w[ids[b]]["dept"]:
            self.w[ids[b]]["dept"] = r.choice(list(DEPTS))
        rehire_plan = {}
        for d in range(self.days):
            self.settle_pending(d)
            self.run_reassignments(d)
            for wid in ids:
                p = self.w[wid]
                if hire_day[wid] == d and not p["active"] and not p.get("hired"):
                    self.hire(wid, d); p["hired"] = True
                elif p["active"] and d > hire_day[wid] + 2:
                    if p["type"] == "contractor" and p["end_date"] == d:
                        self.end(wid, d, True)
                    elif p["type"] == "employee" and d > hire_day[wid] + 7:
                        x = r.random()
                        if x < 0.0030:
                            self.end(wid, d, False); rehire_plan[wid] = d + r.randint(15, 25)
                        elif x < 0.0075:
                            self.transfer(wid, d)
                        elif x < 0.0125:
                            self.job_change(wid, d)
                elif not p["active"] and rehire_plan.get(wid) == d and wid not in self.stuck_ids and self.counts["rehire"] == 0 and p["type"] == "employee":
                    self.hire(wid, d, rehire=True)
        return a, b

    def ok(self):
        c = self.counts
        return (c["transfer"] >= 6 and c["job_change"] >= 3 and c["termination"] >= 4 and c["contract_end"] >= 2 and c["rehire"] >= 1
                and c["retried"] >= 1 and c["stuck"] >= 1)


def build(seed, people, days):
    for attempt in range(400):
        w = World(seed, attempt, people, days)
        a, b = w.simulate()
        if w.ok():
            return w, attempt, a, b
    raise SystemExit("no seed attempt satisfied the scenario minimums; raise --people or --days")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--people", type=int, default=40)
    ap.add_argument("--days", type=int, default=90)
    args = ap.parse_args()
    w, attempt, a, b = build(args.seed, args.people, args.days)
    rng = random.Random(f"{args.seed}:{attempt}:noise")
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    idp = list(w.idp)
    dups = [dict(e) for e in rng.sample(idp, max(1, int(len(idp) * 0.08)))]       # duplicate deliveries, identical uuid
    idp += dups
    def key(e):  # out of order delivery: each event lands within about a day of its true position
        t = datetime.strptime(e["published"], "%Y-%m-%dT%H:%M:%S.000Z")
        return (t + timedelta(seconds=rng.uniform(-86400, 86400))).timestamp()
    idp.sort(key=key)
    hr = sorted(w.hr, key=lambda r: (r["effective_date"], r["worker_id"]))
    with open(out / "hr_feed.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["worker_id", "legal_name", "worker_type", "event_type", "effective_date", "department", "job_title", "manager_id", "end_date"])
        wr.writeheader(); wr.writerows(hr)
    with open(out / "idp_audit.jsonl", "w") as f:
        for e in idp:
            f.write(json.dumps(e, sort_keys=True) + "\n")
    for v in w.truth.values():
        v.sort(key=lambda x: x["ts"])
    (out / "truth.json").write_text(json.dumps(w.truth, sort_keys=True, indent=1))
    ids = sorted(w.w)
    man = {"seed": args.seed, "attempt": attempt, "people": args.people, "days": args.days, "start": START.isoformat(),
           "counts": dict(w.counts, hr_rows=len(hr), idp_events=len(idp), duplicates=len(dups), failed_removes=sum(e["outcome"]["result"] == "FAILURE" for e in idp) - sum(1 for e in dups if e["outcome"]["result"] == "FAILURE"),
                          stuck_workers=sorted(w.stuck_ids), namesake_pair=[ids[a], ids[b]]),
           "sha256": {n: hashlib.sha256((out / n).read_bytes()).hexdigest() for n in ("hr_feed.csv", "idp_audit.jsonl", "truth.json")}}
    (out / "manifest.json").write_text(json.dumps(man, sort_keys=True, indent=1))
    print(json.dumps(man["counts"]))


if __name__ == "__main__":
    main()
