#!/usr/bin/env bash
set -euo pipefail

# The Local Node - Build Lab virtualized environment lifecycle CLI
# Backends: uv | docker | cua
# Stages:   preflight | setup | run | verify | teardown

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CODEBASE_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
CURRICULUM_DIR="$(cd "${CODEBASE_DIR}/.." && pwd)"

DEFAULT_VENV_DIR="${CODEBASE_DIR}/.buildlab-venv"
FALLBACK_VENV_DIR="${TMPDIR:-/tmp}/localnode-agents-lab-venv"
VENV_DIR="${LOCALNODE_VENV_DIR:-}"
COMPOSE_FILE="${CODEBASE_DIR}/docker-compose.lab.yml"
COMPOSE_PROJECT="localnode-agents-lab"
DOCKER_IMAGE="localnode-agents-lab:latest"
CUA_VM_NAME="${LOCALNODE_CUA_VM:-localnode-agents-lab}"
CUA_SHARED_MOUNT="/Volumes/My Shared Files"
CUA_GUEST_VENV="/tmp/localnode-lab-venv"

RUNTIME_DIR_NAMES=(
  ".state"
  ".runs"
  ".bench"
  ".deep_workspace"
  ".durable"
  ".factory"
  ".knowledge"
  "__pycache__"
  ".pytest_cache"
)

usage() {
  cat <<'EOF'
Usage:
  ./scripts/labenv.sh <command> --backend <uv|docker|cua> [options] [-- <lab-args>]

Commands:
  preflight   Check OS, arch, RAM, disk, ports, and backend prerequisites
  setup       Clean-slate install and stand-up of the isolated lab environment
  run         Run any lab script inside the selected isolated environment
  verify      Run test_all_labs.py and test_manifest_handoff.py inside the backend
  teardown    Stop/remove managed envs, containers, or VMs and wipe lab artifacts

Options:
  --backend <uv|docker|cua>   Required backend selector
  --with-oss                  Also start Redis OSS and Neo4j Community (docker backend)
  --auto-install              Install missing backend CLI automatically (uv or lume)
  --purge                     Also remove cached Docker lab image or Lume image cache
  --dry-run                   Print planned CUA/Docker commands without executing
  -h, --help                  Show this help

Examples:
  ./scripts/labenv.sh preflight --backend uv
  ./scripts/labenv.sh setup --backend uv
  ./scripts/labenv.sh run --backend uv -- codebase/phase-1/hello-agent/lab_1_1_hello_agent.py --mock
  ./scripts/labenv.sh verify --backend uv
  ./scripts/labenv.sh teardown --backend uv
EOF
}

log_info() { printf '[labenv] %s
' "$*"; }
log_ok()   { printf '[labenv] OK: %s
' "$*"; }
log_warn() { printf '[labenv] WARN: %s
' "$*" >&2; }
log_err()  { printf '[labenv] ERROR: %s
' "$*" >&2; }

detect_host() {
  HOST_OS="$(uname -s)"
  HOST_ARCH="$(uname -m)"
  if [[ "${HOST_OS}" == "Darwin" ]]; then
    HOST_RAM_GB="$(( $(sysctl -n hw.memsize 2>/dev/null || echo 0) / 1073741824 ))"
    HOST_CPUS="$(sysctl -n hw.ncpu 2>/dev/null || echo 1)"
  else
    local mem_kb
    mem_kb="$(awk '/MemTotal/ {print $2}' /proc/meminfo 2>/dev/null || echo 0)"
    HOST_RAM_GB="$(( mem_kb / 1048576 ))"
    HOST_CPUS="$(nproc 2>/dev/null || echo 1)"
  fi
  HOST_DISK_GB="$(df -Pk "${CURRICULUM_DIR}" 2>/dev/null | awk 'NR==2 {printf "%d", $4 / 1048576}')"
  if [[ -z "${HOST_DISK_GB}" || "${HOST_DISK_GB}" -eq 0 ]]; then
    HOST_DISK_GB="$(df -Pk "${HOME:-/tmp}" 2>/dev/null | awk 'NR==2 {printf "%d", $4 / 1048576}')"
  fi
}

check_port_free() {
  local port="$1"
  local label="$2"
  local busy=0
  if command -v ss >/dev/null 2>&1; then
    if ss -ltn 2>/dev/null | awk '{print $4}' | grep -Eq "[:.]${port}$"; then
      busy=1
    fi
  elif command -v lsof >/dev/null 2>&1; then
    if lsof -iTCP:"${port}" -sTCP:LISTEN >/dev/null 2>&1; then
      busy=1
    fi
  fi
  if [[ "${busy}" -eq 1 ]]; then
    log_warn "Port ${port} (${label}) is already in use on host."
  else
    log_ok "Port ${port} (${label}) is available."
  fi
}

clean_runtime_artifacts() {
  local removed=0
  local name
  for name in "${RUNTIME_DIR_NAMES[@]}"; do
    while IFS= read -r -d '' dir; do
      rm -rf "${dir}"
      removed=$((removed + 1))
    done < <(find "${CODEBASE_DIR}" -depth -type d -name "${name}" -print0 2>/dev/null || true)
  done
  log_ok "Removed ${removed} runtime artifact and cache directories under codebase/."
}

resolve_uv_venv_dir() {
  if [[ -n "${VENV_DIR}" ]]; then
    return 0
  fi
  local probe_src="${CODEBASE_DIR}/.labenv-probe-$"
  local probe_lnk="${CODEBASE_DIR}/.labenv-probe-lnk-$"
  if printf '#!/bin/sh\nexit 0\n' > "${probe_src}" 2>/dev/null      && chmod +x "${probe_src}" 2>/dev/null      && ln -s "${probe_src}" "${probe_lnk}" 2>/dev/null      && [[ -x "${probe_lnk}" ]]; then
    rm -f "${probe_lnk}" "${probe_src}"
    VENV_DIR="${DEFAULT_VENV_DIR}"
  else
    rm -f "${probe_lnk}" "${probe_src}" 2>/dev/null || true
    VENV_DIR="${FALLBACK_VENV_DIR}"
  fi
}

ensure_uv_in_path() {
  if ! command -v uv >/dev/null 2>&1; then
    if [[ -x "${HOME}/.local/bin/uv" ]]; then
      export PATH="${HOME}/.local/bin:${PATH}"
    elif [[ -x "${HOME}/.cargo/bin/uv" ]]; then
      export PATH="${HOME}/.cargo/bin:${PATH}"
    fi
  fi
}

ensure_lume_in_path() {
  if ! command -v lume >/dev/null 2>&1; then
    if [[ -x "${HOME}/.local/bin/lume" ]]; then
      export PATH="${HOME}/.local/bin:${PATH}"
    fi
  fi
}

# -------------------------
# Backend: uv
# -------------------------
uv_preflight() {
  detect_host
  log_info "Preflight [uv] on ${HOST_OS} ${HOST_ARCH} (${HOST_CPUS} CPUs, ${HOST_RAM_GB} GB RAM, ${HOST_DISK_GB} GB free disk)"
  if [[ "${HOST_DISK_GB}" -lt 2 ]]; then
    log_err "At least 2 GB free disk space required for uv backend (found ${HOST_DISK_GB} GB)."
    return 1
  fi
  log_ok "Disk check passed (${HOST_DISK_GB} GB free)."

  ensure_uv_in_path
  if ! command -v uv >/dev/null 2>&1; then
    if [[ "${AUTO_INSTALL}" -eq 1 ]]; then
      log_info "Installing uv via official Astral installer..."
      curl -LsSf https://astral.sh/uv/install.sh | sh
      ensure_uv_in_path
    else
      log_err "uv is not installed. Install with: curl -LsSf https://astral.sh/uv/install.sh | sh"
      log_err "Or re-run with: ./scripts/labenv.sh preflight --backend uv --auto-install"
      return 1
    fi
  fi
  log_ok "uv found: $(uv --version)"

  if [[ "${WITH_OSS}" -eq 1 ]]; then
    check_port_free 6379 "Redis OSS"
    check_port_free 7474 "Neo4j HTTP"
    check_port_free 7687 "Neo4j Bolt"
  fi
  log_ok "Preflight [uv] passed."
}

uv_setup() {
  uv_preflight
  resolve_uv_venv_dir
  log_info "Creating isolated virtualenv at ${VENV_DIR}..."
  rm -rf "${VENV_DIR}"
  if ! uv venv --clear "${VENV_DIR}" --python 3.12; then
    uv venv --clear "${VENV_DIR}"
  fi
  log_info "Installing pinned requirements from codebase/requirements.txt..."
  uv pip install --python "${VENV_DIR}/bin/python" -r "${CODEBASE_DIR}/requirements.txt"
  log_ok "Setup [uv] complete. Virtualenv ready at ${VENV_DIR}."
}

uv_run() {
  resolve_uv_venv_dir
  if [[ ! -x "${VENV_DIR}/bin/python" ]]; then
    log_err "uv virtualenv not found at ${VENV_DIR}. Run: ./scripts/labenv.sh setup --backend uv"
    return 1
  fi
  if [[ "${#RUN_ARGS[@]}" -eq 0 ]]; then
    log_err "No lab script provided. Example: ./scripts/labenv.sh run --backend uv -- codebase/phase-1/hello-agent/lab_1_1_hello_agent.py --mock"
    return 1
  fi
  (cd "${CURRICULUM_DIR}" && "${VENV_DIR}/bin/python" "${RUN_ARGS[@]}")
}

uv_verify() {
  resolve_uv_venv_dir
  if [[ ! -x "${VENV_DIR}/bin/python" ]]; then
    log_err "uv virtualenv not found at ${VENV_DIR}. Run: ./scripts/labenv.sh setup --backend uv"
    return 1
  fi
  log_info "Running test_all_labs.py inside uv virtualenv..."
  (cd "${CURRICULUM_DIR}" && "${VENV_DIR}/bin/python" codebase/tests/test_all_labs.py)
  log_info "Running test_manifest_handoff.py inside uv virtualenv..."
  (cd "${CURRICULUM_DIR}" && "${VENV_DIR}/bin/python" codebase/tests/test_manifest_handoff.py)
  log_ok "Verify [uv] passed."
}

uv_teardown() {
  resolve_uv_venv_dir
  local removed_venv=0
  for d in "${VENV_DIR}" "${DEFAULT_VENV_DIR}" "${FALLBACK_VENV_DIR}"; do
    if [[ -n "${d}" && -d "${d}" ]]; then
      rm -rf "${d}"
      log_ok "Removed virtualenv ${d}."
      removed_venv=1
    fi
  done
  if [[ "${removed_venv}" -eq 0 ]]; then
    log_info "Virtualenv already absent."
  fi
  clean_runtime_artifacts
  if [[ "${PURGE}" -eq 1 ]]; then
    ensure_uv_in_path
    if command -v uv >/dev/null 2>&1; then
      uv cache clean >/dev/null 2>&1 || true
      log_ok "Cleared uv cache."
    fi
  fi
  log_ok "Teardown [uv] complete. Zero unmanaged lab files left behind."
}

# -------------------------
# Backend: docker
# -------------------------
docker_preflight() {
  detect_host
  log_info "Preflight [docker] on ${HOST_OS} ${HOST_ARCH} (${HOST_CPUS} CPUs, ${HOST_RAM_GB} GB RAM, ${HOST_DISK_GB} GB free disk)"
  if [[ "${HOST_DISK_GB}" -lt 5 ]]; then
    log_err "At least 5 GB free disk space required for Docker backend (found ${HOST_DISK_GB} GB)."
    return 1
  fi
  log_ok "Disk check passed (${HOST_DISK_GB} GB free)."

  if ! command -v docker >/dev/null 2>&1; then
    log_err "docker CLI is not installed. Install Docker Engine or Docker Desktop: https://docs.docker.com/get-docker/"
    return 1
  fi
  log_ok "docker CLI found: $(docker --version)"

  if ! docker compose version >/dev/null 2>&1; then
    log_err "docker compose v2 plugin is required. Install Docker Compose v2: https://docs.docker.com/compose/install/"
    return 1
  fi
  log_ok "docker compose found: $(docker compose version)"

  if [[ "${DRY_RUN}" -eq 1 ]]; then
    log_info "[dry-run] Skipping live Docker daemon check."
  else
    if ! docker info >/dev/null 2>&1; then
      log_err "Docker daemon is not running or not reachable. Start Docker Desktop / dockerd and retry."
      return 1
    fi
    log_ok "Docker daemon is running."
  fi

  if [[ "${WITH_OSS}" -eq 1 ]]; then
    check_port_free 6379 "Redis OSS"
    check_port_free 7474 "Neo4j HTTP"
    check_port_free 7687 "Neo4j Bolt"
  fi
  log_ok "Preflight [docker] passed."
}

export LOCALNODE_UID="${LOCALNODE_UID:-$(id -u)}"
export LOCALNODE_GID="${LOCALNODE_GID:-$(id -g)}"

docker_compose_cmd() {
  local args=(-p "${COMPOSE_PROJECT}" -f "${COMPOSE_FILE}")
  if [[ "${WITH_OSS}" -eq 1 ]]; then
    args+=(--profile oss)
  fi
  docker compose "${args[@]}" "$@"
}

docker_setup() {
  if [[ "${DRY_RUN}" -eq 1 ]]; then
    log_info "[dry-run] docker compose -p ${COMPOSE_PROJECT} -f ${COMPOSE_FILE} build lab"
    if [[ "${WITH_OSS}" -eq 1 ]]; then
      log_info "[dry-run] docker compose -p ${COMPOSE_PROJECT} -f ${COMPOSE_FILE} --profile oss up -d redis neo4j"
    fi
    return 0
  fi
  docker_preflight
  log_info "Building isolated Docker lab image (${DOCKER_IMAGE})..."
  docker_compose_cmd build lab
  if [[ "${WITH_OSS}" -eq 1 ]]; then
    log_info "Starting optional OSS services (Redis 7 Alpine + Neo4j 5 Community)..."
    docker_compose_cmd up -d redis neo4j
  fi
  log_ok "Setup [docker] complete."
}

docker_run() {
  if [[ "${#RUN_ARGS[@]}" -eq 0 ]]; then
    log_err "No lab script provided. Example: ./scripts/labenv.sh run --backend docker -- codebase/phase-1/hello-agent/lab_1_1_hello_agent.py --mock"
    return 1
  fi
  if [[ "${DRY_RUN}" -eq 1 ]]; then
    log_info "[dry-run] docker compose -p ${COMPOSE_PROJECT} -f ${COMPOSE_FILE} run --rm lab python ${RUN_ARGS[*]}"
    return 0
  fi
  docker_compose_cmd run --rm lab python "${RUN_ARGS[@]}"
}

docker_verify() {
  if [[ "${DRY_RUN}" -eq 1 ]]; then
    log_info "[dry-run] docker compose -p ${COMPOSE_PROJECT} -f ${COMPOSE_FILE} run --rm lab python codebase/tests/test_all_labs.py"
    log_info "[dry-run] docker compose -p ${COMPOSE_PROJECT} -f ${COMPOSE_FILE} run --rm lab python codebase/tests/test_manifest_handoff.py"
    return 0
  fi
  log_info "Running test_all_labs.py inside Docker container..."
  docker_compose_cmd run --rm lab python codebase/tests/test_all_labs.py
  log_info "Running test_manifest_handoff.py inside Docker container..."
  docker_compose_cmd run --rm lab python codebase/tests/test_manifest_handoff.py
  log_ok "Verify [docker] passed."
}

docker_teardown() {
  if [[ "${DRY_RUN}" -eq 1 ]]; then
    log_info "[dry-run] docker compose -p ${COMPOSE_PROJECT} -f ${COMPOSE_FILE} --profile oss down -v --remove-orphans"
    if [[ "${PURGE}" -eq 1 ]]; then
      log_info "[dry-run] docker rmi -f ${DOCKER_IMAGE}"
    fi
    return 0
  fi
  if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
    docker compose -p "${COMPOSE_PROJECT}" -f "${COMPOSE_FILE}" --profile oss down -v --remove-orphans || true
    log_ok "Removed managed Docker containers, networks, and volumes."
    if [[ "${PURGE}" -eq 1 ]]; then
      docker rmi -f "${DOCKER_IMAGE}" >/dev/null 2>&1 || true
      log_ok "Purged Docker image ${DOCKER_IMAGE}."
    fi
  else
    log_warn "Docker daemon unavailable; skipped container teardown."
  fi
  clean_runtime_artifacts
  log_ok "Teardown [docker] complete."
}

# -------------------------
# Backend: cua (Cua / Lume lightweight VM)
# Verified CLI docs: https://cua.ai/docs/lume/reference/cli-reference
# -------------------------
cua_preflight() {
  detect_host
  log_info "Preflight [cua] on ${HOST_OS} ${HOST_ARCH} (${HOST_CPUS} CPUs, ${HOST_RAM_GB} GB RAM, ${HOST_DISK_GB} GB free disk)"

  if [[ "${HOST_OS}" != "Darwin" || "${HOST_ARCH}" != "arm64" ]]; then
    log_err "CUA/Lume local VMs require Apple Silicon macOS (Darwin arm64, macOS 13+)."
    log_err "Detected host: ${HOST_OS} ${HOST_ARCH}."
    log_err "On Linux or x86_64 hosts, use --backend docker (container isolation) or --backend uv (isolated virtualenv)."
    log_err "Docs: https://cua.ai/docs/lume/guide/getting-started/installation"
    return 1
  fi

  if [[ "${HOST_RAM_GB}" -lt 8 ]]; then
    log_err "CUA/Lume requires at least 8 GB RAM (found ${HOST_RAM_GB} GB)."
    return 1
  fi
  if [[ "${HOST_DISK_GB}" -lt 50 ]]; then
    log_err "CUA/Lume requires at least 50 GB free disk space for a VM image (found ${HOST_DISK_GB} GB)."
    return 1
  fi
  log_ok "Hardware check passed (${HOST_RAM_GB} GB RAM, ${HOST_DISK_GB} GB free disk)."

  ensure_lume_in_path
  if ! command -v lume >/dev/null 2>&1; then
    if [[ "${AUTO_INSTALL}" -eq 1 ]]; then
      log_info "Installing Lume via official Cua installer..."
      /bin/bash -c "$(curl -fsSL https://cua.ai/lume/install.sh)"
      ensure_lume_in_path
    else
      log_err "lume CLI is not installed. Install with:"
      log_err "  /bin/bash -c "$(curl -fsSL https://cua.ai/lume/install.sh)""
      log_err "Or re-run with: ./scripts/labenv.sh preflight --backend cua --auto-install"
      return 1
    fi
  fi
  log_ok "lume found: $(lume --version)"
  check_port_free 7777 "Lume API server (optional)"
  log_ok "Preflight [cua] passed."
}

cua_setup() {
  if [[ "${DRY_RUN}" -eq 1 ]]; then
    log_info "[dry-run] lume create ${CUA_VM_NAME} --ipsw latest --unattended tahoe"
    log_info "[dry-run] lume run ${CUA_VM_NAME} --detach --no-display --vnc disabled --shared-dir "${CURRICULUM_DIR}""
    log_info "[dry-run] lume ssh ${CUA_VM_NAME} 'bash "/Volumes/My Shared Files/codebase/scripts/cua-provision.sh"'"
    return 0
  fi
  cua_preflight
  if ! lume get "${CUA_VM_NAME}" >/dev/null 2>&1; then
    log_info "Creating unattended Lume VM '${CUA_VM_NAME}'..."
    lume create "${CUA_VM_NAME}" --ipsw latest --unattended tahoe
  else
    log_info "Lume VM '${CUA_VM_NAME}' already exists."
  fi
  log_info "Starting Lume VM '${CUA_VM_NAME}' headless with shared curriculum folder..."
  lume run "${CUA_VM_NAME}" --detach --no-display --vnc disabled --shared-dir "${CURRICULUM_DIR}"

  log_info "Waiting for SSH inside '${CUA_VM_NAME}'..."
  local tries=0
  until lume ssh "${CUA_VM_NAME}" 'true' >/dev/null 2>&1; do
    tries=$((tries + 1))
    if [[ "${tries}" -ge 30 ]]; then
      log_err "Timed out waiting for SSH on Lume VM '${CUA_VM_NAME}'. Check: lume get ${CUA_VM_NAME}"
      return 1
    fi
    sleep 2
  done

  log_info "Provisioning isolated Python environment inside VM..."
  lume ssh "${CUA_VM_NAME}" "bash '${CUA_SHARED_MOUNT}/codebase/scripts/cua-provision.sh'"
  log_ok "Setup [cua] complete. VM '${CUA_VM_NAME}' is ready."
}

cua_run() {
  if [[ "${#RUN_ARGS[@]}" -eq 0 ]]; then
    log_err "No lab script provided. Example: ./scripts/labenv.sh run --backend cua -- codebase/phase-1/hello-agent/lab_1_1_hello_agent.py --mock"
    return 1
  fi
  local escaped_args
  escaped_args="$(printf '%q ' "${RUN_ARGS[@]}")"
  local guest_cmd="cd '${CUA_SHARED_MOUNT}' && '${CUA_GUEST_VENV}/bin/python' ${escaped_args}"
  if [[ "${DRY_RUN}" -eq 1 ]]; then
    log_info "[dry-run] lume ssh ${CUA_VM_NAME} "${guest_cmd}""
    return 0
  fi
  ensure_lume_in_path
  lume ssh "${CUA_VM_NAME}" "${guest_cmd}"
}

cua_verify() {
  local guest_cmd="cd '${CUA_SHARED_MOUNT}' && '${CUA_GUEST_VENV}/bin/python' codebase/tests/test_all_labs.py && '${CUA_GUEST_VENV}/bin/python' codebase/tests/test_manifest_handoff.py"
  if [[ "${DRY_RUN}" -eq 1 ]]; then
    log_info "[dry-run] lume ssh ${CUA_VM_NAME} "${guest_cmd}""
    return 0
  fi
  ensure_lume_in_path
  log_info "Running full lab verification suite inside Lume VM '${CUA_VM_NAME}'..."
  lume ssh "${CUA_VM_NAME}" "${guest_cmd}"
  log_ok "Verify [cua] passed."
}

cua_teardown() {
  if [[ "${DRY_RUN}" -eq 1 ]]; then
    log_info "[dry-run] lume stop ${CUA_VM_NAME}"
    log_info "[dry-run] lume delete ${CUA_VM_NAME}"
    if [[ "${PURGE}" -eq 1 ]]; then
      log_info "[dry-run] lume prune"
    fi
    return 0
  fi
  ensure_lume_in_path
  if command -v lume >/dev/null 2>&1; then
    if lume get "${CUA_VM_NAME}" >/dev/null 2>&1; then
      lume stop "${CUA_VM_NAME}" >/dev/null 2>&1 || true
      lume delete "${CUA_VM_NAME}"
      log_ok "Stopped and deleted Lume VM '${CUA_VM_NAME}'."
    else
      log_info "Lume VM '${CUA_VM_NAME}' not present."
    fi
    if [[ "${PURGE}" -eq 1 ]]; then
      lume prune || true
      log_ok "Pruned Lume cached images."
    fi
  else
    log_warn "lume CLI not installed; skipped VM teardown."
  fi
  clean_runtime_artifacts
  log_ok "Teardown [cua] complete."
}

# -------------------------
# CLI argument parsing
# -------------------------
if [[ "$#" -lt 1 ]]; then
  usage
  exit 1
fi

COMMAND="$1"
shift

if [[ "${COMMAND}" == "-h" || "${COMMAND}" == "--help" ]]; then
  usage
  exit 0
fi

BACKEND=""
WITH_OSS=0
AUTO_INSTALL=0
PURGE=0
DRY_RUN=0
RUN_ARGS=()

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --backend)
      if [[ "$#" -lt 2 ]]; then
        log_err "--backend requires a value (uv, docker, or cua)"
        exit 1
      fi
      BACKEND="$2"
      shift 2
      ;;
    --with-oss)
      WITH_OSS=1
      shift
      ;;
    --auto-install)
      AUTO_INSTALL=1
      shift
      ;;
    --purge)
      PURGE=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    --)
      shift
      RUN_ARGS=("$@")
      break
      ;;
    *)
      log_err "Unknown option: $1"
      usage
      exit 1
      ;;
  esac
done

case "${BACKEND}" in
  uv|docker|cua) ;;
  *)
    log_err "Missing or invalid --backend '${BACKEND}'. Choose one of: uv, docker, cua"
    exit 1
    ;;
esac

case "${COMMAND}" in
  preflight|setup|run|verify|teardown)
    "${BACKEND}_${COMMAND}"
    ;;
  *)
    log_err "Unknown command: ${COMMAND}"
    usage
    exit 1
    ;;
esac
