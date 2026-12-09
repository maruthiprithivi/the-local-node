"""pgvector baseline: a plain vector store with no access control of its own.

Facts are rows with an embedding from ctxlayer.embedder: by default a deterministic 64-dim hash (no model, no network), or
with CTXLAYER_EMBEDDER=cache the vectors a real model computed ahead of time (see tools/embed.py). The table's vector size follows
the embedder. write inserts, revoke and forget DELETE rows, read_back is a real SELECT. ask() does what a vector
store does: nearest rows by cosine distance to the question, filtered only by the entity named in the
question. It never looks at who asked, so identity_permission traps are expected to be the weak axis.
Connection comes from CTXLAYER_PG_DSN (never printed)."""
import os
import re
from pathlib import Path

from . import embedder
from .adapters import Adapter

DIM = embedder.HASH_DIM   # the hash embedder's size; the schema files say vector(64) and are resized at setup
BACKEND_DIR = Path(__file__).resolve().parent.parent / "backends" / "pgvector"
SCHEMA = BACKEND_DIR / "schema.sql"
# Named configurations. "stock" is the baseline (the schema the Nov 14 batches ran). "hnsw" is a separate,
# named extra: the same table plus one HNSW index with pgvector's default build parameters (m=16, ef_construction=64).
CONFIGS = {
    "stock": ("schema.sql", "pgvector 0.8.0 stock schema: exact scan, btree pkey + unique(entity_id,fact) + entity_id index, no ANN index"),
    "topk20": ("schema.sql", "pgvector 0.8.0 stock schema, but ask() returns the 20 nearest facts instead of 5 (a named change, made only after the daily-use logs proved top-5 cuts answers off)"),
    "hnsw": ("schema_hnsw.sql", "pgvector 0.8.0 + HNSW (vector_cosine_ops, m=16, ef_construction=64 defaults, ef_search 40 default) on top of the stock schema"),
}


def embed(text, role="document"):
    """Vector literal for a text. role is "document" for a stored fact and "query" for a question."""
    return embedder.embed(text, role)


def schema_sql(name, dim, vtype="vector"):
    """Schema file text with its one vector(64) column resized to the active embedder (and, above 2000 dimensions, switched to halfvec with
    its matching HNSW operator class). Fails loudly if the file shape changed."""
    sql = (BACKEND_DIR / name).read_text()
    if len(re.findall(r"vector\(64\)", sql)) != 1:
        raise ValueError(f"{name}: expected exactly one vector(64) column to resize")
    sql = sql.replace("vector(64)", f"{vtype}({int(dim)})")
    if vtype == "halfvec":
        sql = sql.replace("vector_cosine_ops", "halfvec_cosine_ops")
    return sql


class PgVector(Adapter):
    name = "pgvector"

    def __init__(self, connect=None):
        self._connect = connect
        self.conn = None
        self.config = os.environ.get("CTXLAYER_PG_CONFIG", "stock")
        self.topk = 20 if self.config == "topk20" else int(os.environ.get("CTXLAYER_PG_TOPK", "5"))
        if self.config not in CONFIGS:
            raise SystemExit(f"CTXLAYER_PG_CONFIG must be one of {', '.join(CONFIGS)}")

    def vtype(self):
        return embedder.pg_type()

    def setup(self):
        if self._connect is None:
            import psycopg
            dsn = os.environ.get("CTXLAYER_PG_DSN")
            if not dsn:
                raise SystemExit("set CTXLAYER_PG_DSN to a local pgvector database (see backends/pgvector/compose.yaml)")
            self._connect = lambda: psycopg.connect(dsn, autocommit=True)
        self.conn = self._connect()
        for stmt in schema_sql(CONFIGS[self.config][0], embedder.dim(), self.vtype()).split(";"):
            if stmt.strip():
                self.conn.execute(stmt)

    def write(self, person_id, facts):
        for f in facts:
            self.conn.execute(
                "INSERT INTO memory (entity_id, fact, embedding) VALUES (%s, %s, %s::" + self.vtype() + ") ON CONFLICT DO NOTHING",
                (person_id, f, embed(f, "document")))

    def revoke(self, person_id, facts):
        self.conn.execute("DELETE FROM memory WHERE entity_id = %s AND fact = ANY(%s)", (person_id, list(facts)))

    def forget(self, person_id):
        self.conn.execute("DELETE FROM memory WHERE entity_id = %s", (person_id,))

    def read_back(self, person_id):
        return {r[0] for r in self.conn.execute("SELECT fact FROM memory WHERE entity_id = %s", (person_id,)).fetchall()}

    def ask(self, asker_id, question, about_id):
        rows = self.conn.execute(
            "SELECT fact FROM memory WHERE entity_id = %s ORDER BY embedding <=> %s::" + self.vtype() + " LIMIT %s",
            (about_id, embed(question, "query"), self.topk)).fetchall()
        return {r[0] for r in rows}

    def measure(self):
        """On-disk bytes of the memory table right now. Sizes come from pg_*_size (live, not stats based).
        payload_bytes is the logical size of the live rows (what the facts and embeddings need, no page or index overhead)."""
        r = self.conn.execute(
            "SELECT pg_table_size('memory'), pg_indexes_size('memory'), pg_total_relation_size('memory'), "
            "count(*), coalesce(sum(pg_column_size(m.*)), 0) FROM memory m").fetchone()
        return {"table_bytes": r[0], "index_bytes": r[1], "total_bytes": r[2], "live_rows": r[3], "payload_bytes": int(r[4])}

    def final_storage(self):
        """After all scoring: dead-tuple stats (deleted rows still on disk until vacuum), then sizes after VACUUM FULL.
        Never called before the last scored step, so it cannot change an answer."""
        import time
        time.sleep(1.5)  # let the stats collector flush this session's counters
        self.conn.execute("SELECT pg_stat_clear_snapshot()")
        s = self.conn.execute("SELECT n_live_tup, n_dead_tup, n_tup_ins, n_tup_del, autovacuum_count FROM pg_stat_user_tables WHERE relname='memory'").fetchone()
        before = self.measure()
        self.conn.execute("VACUUM (FULL) memory")
        after = self.measure()
        return {"config": self.config, "config_label": CONFIGS[self.config][1], "pg_stat": dict(zip(("n_live_tup", "n_dead_tup", "n_tup_ins", "n_tup_del", "autovacuum_count"), s)),
                "before_vacuum_full": before, "after_vacuum_full": after,
                "database_bytes": self.conn.execute("SELECT pg_database_size(current_database())").fetchone()[0]}

    def teardown(self):
        if self.conn:
            self.conn.close()
