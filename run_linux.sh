#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
BACKEND_VENV="$BACKEND_DIR/.venv"

BACKEND_HOST="${BACKEND_HOST:-0.0.0.0}"
BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_HOST="${FRONTEND_HOST:-0.0.0.0}"
FRONTEND_PORT="${FRONTEND_PORT:-5173}"
INSTALL_BACKEND_DEPS="${INSTALL_BACKEND_DEPS:-0}"
INSTALL_FRONTEND_DEPS="${INSTALL_FRONTEND_DEPS:-0}"

preflight_checks() {
  local failed=0

  if ! command -v python3 >/dev/null 2>&1; then
    echo "Missing required command: python3" >&2
    failed=1
  fi

  if command -v python3 >/dev/null 2>&1; then
    local tmpdir
    tmpdir="$(mktemp -d)"
    if ! python3 -m venv "$tmpdir/venv" >/dev/null 2>&1; then
      cat >&2 <<'EOF'
Python virtual environments are unavailable.
Install distro package: python3-venv (example: sudo apt install python3-venv)
EOF
      failed=1
    fi
    rm -rf "$tmpdir"
  fi

  if ! command -v node >/dev/null 2>&1; then
    echo "Missing required command: node" >&2
    failed=1
  fi

  if ! command -v npm >/dev/null 2>&1; then
    echo "Missing required command: npm" >&2
    failed=1
  fi

  if ! command -v curl >/dev/null 2>&1; then
    echo "Missing required command: curl" >&2
    failed=1
  fi

  if [ "$failed" -ne 0 ]; then
    exit 1
  fi
}

wait_for_url() {
  local url="$1"
  local label="$2"
  local retries=40
  local delay=0.5

  for _ in $(seq 1 "$retries"); do
    if curl -fsS "$url" >/dev/null 2>&1; then
      echo "$label is ready: $url"
      return 0
    fi
    sleep "$delay"
  done

  echo "$label did not become ready: $url" >&2
  return 1
}

is_windows_venv() {
  local venv_dir="$1"
  [ -d "$venv_dir/Scripts" ] && [ ! -d "$venv_dir/bin" ]
}

is_broken_linux_venv() {
  local venv_dir="$1"
  [ ! -f "$venv_dir/bin/activate" ] || [ ! -x "$venv_dir/bin/python" ]
}

backend_deps_installed() {
  source "$BACKEND_VENV/bin/activate"
  python -c "import fastapi, uvicorn, pydantic" >/dev/null 2>&1
}

preflight_checks

if [ -d "$BACKEND_VENV" ] && is_windows_venv "$BACKEND_VENV"; then
  echo "Detected Windows virtualenv at backend/.venv; recreating Linux virtualenv..."
  rm -rf "$BACKEND_VENV"
fi

if [ -d "$BACKEND_VENV" ] && is_broken_linux_venv "$BACKEND_VENV"; then
  echo "Detected incomplete Linux virtualenv at backend/.venv; recreating..."
  rm -rf "$BACKEND_VENV"
fi

if [ ! -d "$BACKEND_VENV" ]; then
  echo "Creating backend Linux virtualenv..."
  python3 -m venv "$BACKEND_VENV"
fi

if [ "$INSTALL_BACKEND_DEPS" = "1" ] || ! backend_deps_installed; then
  echo "Installing backend dependencies..."
  (
    cd "$BACKEND_DIR"
    source .venv/bin/activate
    pip install -r requirements.txt
  )
fi

if [ ! -d "$FRONTEND_DIR/node_modules" ] || [ "$INSTALL_FRONTEND_DEPS" = "1" ]; then
  echo "Installing frontend dependencies..."
  (cd "$FRONTEND_DIR" && npm install)
fi

cleanup() {
  set +e
  if [ -n "${FRONTEND_PID:-}" ] && kill -0 "$FRONTEND_PID" 2>/dev/null; then
    kill "$FRONTEND_PID"
  fi
  if [ -n "${BACKEND_PID:-}" ] && kill -0 "$BACKEND_PID" 2>/dev/null; then
    kill "$BACKEND_PID"
  fi
}

trap cleanup EXIT INT TERM

echo "Starting backend..."
(
  cd "$BACKEND_DIR"
  source .venv/bin/activate
  exec python -m uvicorn app.main:app --host "$BACKEND_HOST" --port "$BACKEND_PORT" --reload
) &
BACKEND_PID=$!

echo "Starting frontend..."
(
  cd "$FRONTEND_DIR"
  exec npm run dev -- --host "$FRONTEND_HOST" --port "$FRONTEND_PORT"
) &
FRONTEND_PID=$!

wait_for_url "http://127.0.0.1:${BACKEND_PORT}/api/health" "Backend"
wait_for_url "http://127.0.0.1:${FRONTEND_PORT}" "Frontend"

echo
echo "Backend:  http://localhost:${BACKEND_PORT}"
echo "Frontend: http://localhost:${FRONTEND_PORT}"
echo "Press Ctrl+C to stop both."

wait
