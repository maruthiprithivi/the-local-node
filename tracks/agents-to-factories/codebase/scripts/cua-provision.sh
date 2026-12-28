#!/usr/bin/env bash
set -euo pipefail

# Runs inside the CUA / Lume guest VM to provision an isolated Python environment.
SHARED_ROOT="/Volumes/My Shared Files"
REQ_FILE="${SHARED_ROOT}/codebase/requirements.txt"
GUEST_VENV="/tmp/localnode-lab-venv"

if [[ ! -f "${REQ_FILE}" ]]; then
  echo "[cua-provision] ERROR: Shared requirements.txt not found at ${REQ_FILE}" >&2
  exit 1
fi

export PATH="${HOME}/.local/bin:${HOME}/.cargo/bin:${PATH}"

if ! command -v uv >/dev/null 2>&1; then
  echo "[cua-provision] Installing uv inside guest VM..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="${HOME}/.local/bin:${HOME}/.cargo/bin:${PATH}"
fi

echo "[cua-provision] Creating isolated guest venv at ${GUEST_VENV}..."
rm -rf "${GUEST_VENV}"
uv venv "${GUEST_VENV}" --python 3.12 >/dev/null 2>&1 || uv venv "${GUEST_VENV}"
uv pip install --python "${GUEST_VENV}/bin/python" -r "${REQ_FILE}"
echo "[cua-provision] Guest VM environment ready."
