#!/usr/bin/env bash
# Smoke test the production Azure Web App.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/azure/common.sh
source "$SCRIPT_DIR/common.sh"

load_env_file
script_header
require_command curl

if [[ "$DRY_RUN" == "true" ]]; then
  log_step "Smoke test would probe ${EFFECTIVE_PROD_APP_BASE_URL}/ with retries"
  exit 0
fi

ATTEMPT=1
while [[ "$ATTEMPT" -le "$EFFECTIVE_PROD_SMOKE_MAX_RETRIES" ]]; do
  log_step "Smoke test attempt ${ATTEMPT}/${EFFECTIVE_PROD_SMOKE_MAX_RETRIES}"
  if curl --silent --show-error --fail --max-time 15 "${EFFECTIVE_PROD_APP_BASE_URL}/" >/dev/null; then
    echo "Production smoke test passed."
    exit 0
  fi
  sleep "$EFFECTIVE_PROD_SMOKE_RETRY_INTERVAL_SEC"
  ATTEMPT=$((ATTEMPT + 1))
done

echo "Production smoke test failed for ${EFFECTIVE_PROD_APP_BASE_URL}/" >&2
exit 1
