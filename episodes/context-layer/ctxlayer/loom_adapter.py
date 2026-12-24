"""loom: ClickHouse Loom (Apache 2.0), the released v1.2.0 stack, run ONLY inside a sandbox (see backends/loom/).

Public-repo code, so it never runs on a host: backends/loom/ holds the bwrap launcher that boots bundled ClickHouse OSS,
a local llama.cpp chat endpoint and the Loom server on loopback with no route out. This adapter only speaks Loom's
documented HTTP API (stdlib urllib, no new dependency, no key) to that server.

Mapping, one claim per key (the series rule is read back after every change, never trust the delete):
  write    -> memory.set      key "<person>/<fact>", value = the fact text, user_id = person; namespace = one per entity
                              (default, Loom's own isolation unit) or one shared bench namespace (CTXLAYER_LOOM_ISOLATION=shared)
  revoke   -> memory.delete   (documented tombstone), then read_back checks the row is gone
  forget   -> memory.clear    user_id scope (confirm_subject = person); falls back to per-key memory.delete
  read_back-> memory.list     rows under user_id = person, value read from each live row
  ask      -> memory.search   semantic + lexical, read_scope=own_user for the entity the question names, top 5, like pgvector

Loom's own docs say membership of the namespace is the read boundary and the `agent` field is not one. In the single user
localhost stack there is no token, so there is no asker to check: identity_permission is therefore NOT enforced here and
is reported as such, not scored as a Loom failure. ask() never looks at who asked, same as pgvector and neo4j.
Why namespace per entity is the default: in ONE shared namespace Loom's set-time dedup silently drops a second user's write
of identical text (the call succeeds, no row is stored; seen in the BL-0129 smoke), so two people with the same access name
lose a row. `shared` is kept so that behaviour can be reproduced and reported, not hidden.
Config (all optional): CTXLAYER_LOOM_URL (default http://127.0.0.1:7777), CTXLAYER_LOOM_ORG (bench),
CTXLAYER_LOOM_NAMESPACE (prefix, default fresh per run), CTXLAYER_LOOM_ISOLATION (namespace|shared). No secret is read or printed."""
import json
import os
import time
import urllib.error
import urllib.request
import uuid

from .adapters import Adapter

AGENT = "ctxlayer"
TOP_K = 5


class LoomError(RuntimeError):
    pass


class Loom(Adapter):
    name = "loom"

    def __init__(self, post=None):
        self._post = post
        self.url = None
        self.org = None
        self.ns = None
        self.mode = "namespace"
        self.base = None
        self.calls = {}
        self.last_set = None
        self.ask_op = "search"
        self.ask_detail = None

    # -- transport
    def _call(self, op, body, retries=2):
        body = {"org": self.org, "namespace": self._ns(body), **body}
        self.calls[op] = self.calls.get(op, 0) + 1
        if self._post:
            return self._post(op, body)
        req = urllib.request.Request(f"{self.url}/v1/{op}", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        for attempt in range(retries + 1):
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                detail = e.read().decode("utf8", "replace")[:300]
                if e.code in (429, 503) and attempt < retries:
                    time.sleep(1 + attempt); continue
                raise LoomError(f"{op} -> HTTP {e.code}: {detail}") from None
            except urllib.error.URLError as e:
                raise LoomError(f"{op} unreachable: {e.reason}") from None

    def _ns(self, body):
        if self.mode == "shared":
            return self.base
        who = body.get("user_id") or body.get("confirm_subject") or "-"
        return f"{self.base}-{who.lower()}"

    def setup(self):
        self.url = os.environ.get("CTXLAYER_LOOM_URL", "http://127.0.0.1:7777").rstrip("/")
        self.org = os.environ.get("CTXLAYER_LOOM_ORG", "bench")
        self.base = os.environ.get("CTXLAYER_LOOM_NAMESPACE") or f"ctxl-{uuid.uuid4().hex[:8]}"
        self.ask_op = os.environ.get("CTXLAYER_LOOM_ASKOP", "search")
        if self.ask_op not in ("search", "ask"):
            raise LoomError("CTXLAYER_LOOM_ASKOP must be search or ask")
        self.mode = os.environ.get("CTXLAYER_LOOM_ISOLATION", "namespace")
        if self.mode not in ("namespace", "shared"):
            raise LoomError("CTXLAYER_LOOM_ISOLATION must be namespace or shared")
        self.ns = self.base
        if not self._post:
            with urllib.request.urlopen(f"{self.url}/v1/health", timeout=30) as r:
                h = json.load(r)
            if h.get("fake_embedding"):
                raise LoomError("Loom reports fake_embedding; refusing to score a fake embedder")
            self.health = {k: h.get(k) for k in ("version", "mode", "embedding_model", "embedding_dim_probed",
                                                 "llm_provider", "llm_model", "fake_llm", "providers_degraded")}

    # -- helpers
    @staticmethod
    def _key(person_id, fact):
        return f"{person_id}/{fact}"

    def _list(self, person_id):
        out = []
        offset = 0
        while True:
            r = self._call("memory.list", {"agent": "*", "user_id": person_id, "limit": 200, "offset": offset,
                                           "preview_chars": 2048})
            es = r.get("entries", [])
            out += es
            if not r.get("truncated") or not es:
                return out
            offset += len(es)

    @staticmethod
    def _fact_of(entry, person_id):
        """The fact text: the stored value if the list carries it, else the key minus its person prefix."""
        for k in ("value", "preview", "value_preview", "excerpt"):
            v = entry.get(k)
            if isinstance(v, str) and v:
                return v
        key = entry.get("memory_key") or entry.get("key") or ""
        pre = f"{person_id}/"
        return key[len(pre):] if key.startswith(pre) else key

    # -- Adapter interface
    def write(self, person_id, facts):
        for f in facts:
            self.last_set = self._call("memory.set", {"agent": AGENT, "user_id": person_id, "memory_key": self._key(person_id, f),
                                      "value": f, "memory_type": "semantic", "sensitivity": "low"})

    def revoke(self, person_id, facts):
        for f in facts:
            self._call("memory.delete", {"agent": AGENT, "user_id": person_id, "memory_key": self._key(person_id, f)})

    def forget(self, person_id):
        try:
            self._call("memory.clear", {"user_id": person_id, "agent": "*", "confirm_subject": person_id})
        except LoomError:
            for e in self._list(person_id):
                self._call("memory.delete", {"agent": AGENT, "user_id": person_id,
                                             "memory_key": e.get("memory_key") or e.get("key")})

    def read_back(self, person_id):
        return {self._fact_of(e, person_id) for e in self._list(person_id)}

    def ask(self, asker_id, question, about_id):
        if self.ask_op == "ask":
            return self._ask_synth(question, about_id)
        r = self._call("memory.search", {"agent": "*", "query": question, "user_id": about_id,
                                         "read_scope": "own_user", "limit": TOP_K, "auto_touch": False})
        hits = r.get("results") or r.get("hits") or r.get("memories") or []
        out = set()
        for h in hits[:TOP_K]:
            v = h.get("value") or h.get("excerpt") or h.get("content") or ""
            if not v:
                k = h.get("memory_key") or h.get("key") or ""
                v = k.split("/", 1)[1] if "/" in k else k
            out.add(v)
        return out

    def _ask_synth(self, question, about_id):
        """memory.ask scored the same way as memory.search: the answer set is the stored facts Loom grounded the answer on
        (its `memory_keys`, falling back to `results`), so a revoked fact in the set is a leak and a missing one a miss.
        The synthesized answer text, abstain flag and call counts are kept in `ask_detail` for the judge, never scored by string
        match. Caches that would replay an earlier answer are switched off; reinforce is off so the read does not change ranking."""
        r = self._call("memory.ask", {"agent": "*", "query": question, "user_id": about_id, "read_scope": "own_user",
                                      "top_k": TOP_K, "reinforce": False, "precedents": False, "llm_cache": False})
        keys = r.get("memory_keys") or [h.get("memory_key") or h.get("key") or "" for h in (r.get("results") or [])]
        out = set()
        for k in keys[:TOP_K]:
            out.add(k.split("/", 1)[1] if "/" in k else k)
        self.ask_detail = {"answer": r.get("answer"), "abstain": r.get("abstain"), "abstain_reason": r.get("abstain_reason"),
                           "n_sources": len(keys), "synth_calls": r.get("synth_calls"), "synth_input_tokens": r.get("synth_input_tokens"),
                           "context_tokens_est": r.get("context_tokens_est"), "synth_model": r.get("synth_model")}
        return out
