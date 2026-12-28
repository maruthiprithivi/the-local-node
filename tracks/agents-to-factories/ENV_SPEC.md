# The Local Node Virtualized Lab Environment Specification (BL-0291)

Standing policy for every The Local Node lab and learning flow: learners choose one of three reproducible, isolated environment backends (`uv`, `docker`, or `cua`) backed by standardized pre-flight, stand-up, verification, and teardown scripts.

## 1. Supported Backends

| Backend | Isolation Model | Host Requirements | Clean-Slate Install | Managed Artifacts |
| --- | --- | --- | --- | --- |
| `uv` | Isolated Python 3.12 virtualenv (`.buildlab-venv/`) | macOS, Linux, or WSL2; 2 GB free disk | `curl -LsSf https://astral.sh/uv/install.sh | sh` (or `--auto-install`) | `codebase/.buildlab-venv/` + lab runtime dirs |
| `docker` | Non-root `python:3.12-slim` container + optional OSS stack (`--with-oss`: Redis 7 Alpine, Neo4j 5 Community) | Docker Engine or Docker Desktop + Compose v2; 5 GB free disk | Official Docker install (`https://docs.docker.com/get-docker/`) | Compose project `localnode-agents-lab`, labeled volumes, image `localnode-agents-lab:latest` |
| `cua` | Full lightweight macOS VM via Cua Lume CLI (`lume`) | Apple Silicon Mac (macOS 13+), 8 GB free RAM, 50 GB free disk | `/bin/bash -c "$(curl -fsSL https://cua.ai/lume/install.sh)"` (or `--auto-install`) | Named Lume VM `localnode-agents-lab` + guest venv `/tmp/localnode-lab-venv` |

On Linux or x86_64 hosts, `preflight --backend cua` detects the architecture cleanly and directs the learner to `--backend docker` or `--backend uv`.

## 2. Four-Stage Lifecycle

All commands live in `codebase/scripts/labenv.sh` with thin wrapper scripts (`preflight.sh`, `setup.sh`, `verify.sh`, `teardown.sh`).

1. **Pre-flight (`preflight`):** Inspects OS, CPU, RAM, free disk space, required CLI/daemon, and optional OSS service ports (6379, 7474, 7687, 7777) before touching the host. Fails fast with exact remediation or installs `uv` / `lume` when `--auto-install` is passed.
2. **Stand-up (`setup`):** Builds the isolated environment from a clean slate (`uv venv` + pinned `requirements.txt`, `docker compose build lab`, or `lume create` + `lume run --detach --no-display --vnc disabled --shared-dir` + `cua-provision.sh`).
3. **Run and Verify (`run`, `verify`):** Executes any individual lab (`-- <script> [args]`) or runs the complete verification harness (`codebase/tests/test_all_labs.py` and `codebase/tests/test_manifest_handoff.py`) inside the isolated backend.
4. **Teardown (`teardown`):** Stops and removes every managed virtualenv, container, network, volume, or Lume VM, and wipes all lab runtime artifact directories so zero unmanaged files or environments remain.

## 3. Standard Commands

```bash
# Pick one backend: uv | docker | cua
./codebase/scripts/preflight.sh --backend uv
./codebase/scripts/setup.sh     --backend uv
./codebase/scripts/verify.sh    --backend uv
./codebase/scripts/teardown.sh  --backend uv

# Run a single lab inside the chosen backend
./codebase/scripts/labenv.sh run --backend uv -- codebase/phase-1/hello-agent/lab_1_1_hello_agent.py --mock

# Optional: Docker with live Redis OSS + Neo4j Community
./codebase/scripts/setup.sh    --backend docker --with-oss
./codebase/scripts/verify.sh   --backend docker
./codebase/scripts/teardown.sh --backend docker --purge
```

## 4. Zero-Leftover Cleanup Guarantees

Every `teardown` run removes:
- **Runtime lab state directories** anywhere under `codebase/`: `.state`, `.runs`, `.bench`, `.deep_workspace`, `.durable`, `.factory`, `.knowledge`, `__pycache__`, and `.pytest_cache`.
- **`uv`:** Removes `codebase/.buildlab-venv/` (and clears `uv cache` with `--purge`).
- **`docker`:** Runs `docker compose -p localnode-agents-lab -f codebase/docker-compose.lab.yml --profile oss down -v --remove-orphans` (and removes `localnode-agents-lab:latest` with `--purge`).
- **`cua`:** Runs `lume stop localnode-agents-lab` and `lume delete localnode-agents-lab` (and `lume prune` with `--purge`).

## 5. Verified Upstream References

- uv (Astral): https://docs.astral.sh/uv/getting-started/installation/
- Docker Engine and Compose v2: https://docs.docker.com/get-docker/
- Cua Lume Quickstart: https://cua.ai/docs/lume/guide/getting-started/installation
- Cua Lume CLI Reference: https://cua.ai/docs/lume/reference/cli-reference
- Cua Lume VM Management: https://cua.ai/docs/lume/guides/manage-vms
