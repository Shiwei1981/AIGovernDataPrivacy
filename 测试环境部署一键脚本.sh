#!/usr/bin/env bash
# Manual UI test environment deployment script.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${ENV_FILE:-$REPO_ROOT/.env.local.PurviewIntegrated}"
RUNTIME_DIR="$REPO_ROOT/.runtime/manual-ui-test"
PID_FILE="$RUNTIME_DIR/app.pid"
LOG_FILE="$RUNTIME_DIR/app.log"

REQUESTED_APP_ENV="${APP_ENV:-}"
REQUESTED_LOG_LEVEL="${LOG_LEVEL:-}"
REQUESTED_MOCK_AUTH_ENABLED="${MOCK_AUTH_ENABLED:-}"
REQUESTED_WEB_APP_PORT="${WEB_APP_PORT:-}"
REQUESTED_SESSION_COOKIE_HTTPS_ONLY="${SESSION_COOKIE_HTTPS_ONLY:-}"
REQUESTED_APP_BASE_URL="${APP_BASE_URL:-}"

mkdir -p "$RUNTIME_DIR"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "Environment file not found: $ENV_FILE" >&2
  exit 1
fi

# Load environment variables from the local integrated environment file.
set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a

# Apply safe defaults for Linux manual UI testing while still allowing caller overrides.
export APP_ENV="${REQUESTED_APP_ENV:-${APP_ENV:-development}}"
export LOG_LEVEL="${REQUESTED_LOG_LEVEL:-${LOG_LEVEL:-INFO}}"
export MOCK_AUTH_ENABLED="${REQUESTED_MOCK_AUTH_ENABLED:-${MOCK_AUTH_ENABLED:-false}}"
export WEB_APP_PORT="${REQUESTED_WEB_APP_PORT:-${WEB_APP_PORT:-8000}}"
export SESSION_COOKIE_HTTPS_ONLY="${REQUESTED_SESSION_COOKIE_HTTPS_ONLY:-${SESSION_COOKIE_HTTPS_ONLY:-false}}"
APP_BASE_URL="${REQUESTED_APP_BASE_URL:-http://127.0.0.1:${WEB_APP_PORT}}"

if [[ -z "${SESSION_SECRET:-}" ]]; then
  echo "Missing required environment variable: SESSION_SECRET" >&2
  exit 1
fi

# Stop the previous process only if it was started by this script and is still alive.
if [[ -f "$PID_FILE" ]]; then
  EXISTING_PID="$(cat "$PID_FILE")"
  if [[ "$EXISTING_PID" =~ ^[0-9]+$ ]] && kill -0 "$EXISTING_PID" 2>/dev/null; then
    echo "Stopping previous manual UI test process: $EXISTING_PID"
    kill "$EXISTING_PID"
    for _ in $(seq 1 20); do
      if ! kill -0 "$EXISTING_PID" 2>/dev/null; then
        break
      fi
      sleep 1
    done
  fi
  rm -f "$PID_FILE"
fi

cd "$REPO_ROOT"

# Create the local virtual environment if it does not already exist.
if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi

source .venv/bin/activate

# Install the runtime and test-time dependencies used by local self-testing.
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements-dev.txt

echo "Starting manual UI test environment on port $WEB_APP_PORT ..."
nohup .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port "$WEB_APP_PORT" >"$LOG_FILE" 2>&1 &
APP_PID=$!
echo "$APP_PID" >"$PID_FILE"

# Wait for the login gate page to become reachable.
STARTED="false"
for _ in $(seq 1 30); do
  if curl --silent --output /dev/null --max-time 5 "$APP_BASE_URL/"; then
    STARTED="true"
    break
  fi
  sleep 1
done

if [[ "$STARTED" != "true" ]]; then
  echo "Application failed to become ready." >&2
  echo "Recent log output:" >&2
  tail -n 60 "$LOG_FILE" >&2 || true
  exit 1
fi

SERVER_IP="$(hostname -I 2>/dev/null | awk '{print $1}')"

echo
echo "Manual UI test environment is ready."
echo "PID file : $PID_FILE"
echo "Log file : $LOG_FILE"
echo "Local URL: $APP_BASE_URL/"
if [[ -n "${SERVER_IP:-}" ]]; then
  echo "Server URL: http://$SERVER_IP:$WEB_APP_PORT/"
fi
echo
echo "Suggested next steps:"
echo "1. Open the login page in a browser."
echo "2. Verify the unauthenticated login gate page is shown."
echo "3. Complete the Entra ID sign-in flow."
echo "4. Perform the manual UI checks documented in 测试环境部署手册.md."
echo
echo "Stop command:"
echo "kill \"\$(cat \"$PID_FILE\")\""
