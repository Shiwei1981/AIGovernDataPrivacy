#!/usr/bin/env bash
# Local startup script.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi

source .venv/bin/activate
python -m pip install -r requirements-dev.txt

export APP_ENV="${APP_ENV:-development}"
export WEB_APP_PORT="${WEB_APP_PORT:-8000}"

if [[ -z "${SESSION_SECRET:-}" ]]; then
  echo "Missing required environment variable: SESSION_SECRET" >&2
  exit 1
fi

exec uvicorn app.main:app --host 0.0.0.0 --port "$WEB_APP_PORT"
