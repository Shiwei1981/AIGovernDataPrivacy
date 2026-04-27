#!/usr/bin/env bash
# Test runner script.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi

source .venv/bin/activate
python -m pip install -r requirements-dev.txt

export APP_ENV="${APP_ENV:-test}"
export MOCK_AUTH_ENABLED="${MOCK_AUTH_ENABLED:-true}"
export SESSION_SECRET="${SESSION_SECRET:-test-session-secret}"

exec pytest tests/website tests/external_api tests/integration -q
