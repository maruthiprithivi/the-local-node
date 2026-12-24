# loom backend (sandbox only)

ClickHouse Loom (https://github.com/ClickHouse/loom, Apache-2.0), run as a peer in the context-layer harness.
It is public-repo code, so it **only runs inside the bwrap sandbox here**. Never on a host, never with a real key.

| piece | pin |
|---|---|
| Loom | release v1.2.0, commit `03c4aed9431846758618b48d46dacc1abe679432`, image `ghcr.io/clickhouse/loom@sha256:9512dcad...` (amd64) |
| ClickHouse OSS (bundled in Loom's own compose) | `clickhouse/clickhouse-server:26.10.3.7` (docs floor is 26.4+) |
| embedder | image-carried `local` = bge-small, 384-d, CPU, nothing downloaded |
| LLM | llama.cpp `b12405` CPU, Qwen2.5-3B-Instruct Q4_K_M (the model the Loom docs preset names) |

Full pins and sha256s: `pins.env`. `fetch.sh` is the only networked step. The sandbox has no network at all.

## Run

```bash
./tools/repro_loom.sh        # fetch (once), boot the stack in bwrap, run the JML workload in both isolation modes, write evidence/loom/
```

Config and ports live in `config/`. Single-user, localhost, auth off, `LOOM_CODE_*` off (no code-index arm in this pass).

## Deviation from the brief, on purpose

The brief and the BL-0128 note say `LOOM_LLM_PROVIDER=local`. **That value does not exist in the v1.2.0 release**
(`server/core/llm_provider.py` lists openai, anthropic, fake; the `local` provider and `LOOM_LOCAL_LLM_BASE_URL` are on `main`
after the tag). The same local-only path works on v1.2.0 with `LOOM_LLM_PROVIDER=openai` and `LOOM_OPENAI_BASE_URL` pointed at the
local llama.cpp server (`OPENAI_API_KEY` is a literal placeholder, there is no route to a hosted API to send it to). When a release
ships `local`, switch `config/loom.env` to it and re-pin.

## Mapping (see `ctxlayer/loom_adapter.py`)

write = `memory.set`, revoke = `memory.delete`, forget = `memory.clear`, read_back = `memory.list`, ask = `memory.search`
(`read_scope=own_user`, top 5). Default isolation is one namespace per entity; `CTXLAYER_LOOM_ISOLATION=shared` uses one namespace
and reproduces Loom's set-time dedup dropping a second person's identical fact (reported, not hidden).

Not covered yet: `memory.ask` scoring (only an unscored wiring probe), multi-user auth mode (identity_permission is not
enforceable in single-user mode), `erasure.request`, code-index arm, latency under load, crash durability.
