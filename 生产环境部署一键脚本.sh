#!/usr/bin/env bash
# Production one-click deployment script.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export ENV_FILE="${ENV_FILE:-$REPO_ROOT/.env.local.PurviewIntegrated}"
export DRY_RUN="${DRY_RUN:-false}"

echo "Starting the production deployment workflow..."
echo "Environment file: $ENV_FILE"
if [[ "$DRY_RUN" == "true" ]]; then
  echo "Dry-run mode is enabled. No Azure or Docker mutation will be performed."
fi

bash "$REPO_ROOT/scripts/azure/login-azure-spn.sh"
bash "$REPO_ROOT/scripts/azure/build-push-acr-image.sh"
bash "$REPO_ROOT/scripts/azure/ensure-prod-webapp.sh"
bash "$REPO_ROOT/scripts/azure/set-webapp-env.sh"
bash "$REPO_ROOT/scripts/azure/configure-prod-webapp-container.sh"
bash "$REPO_ROOT/scripts/azure/smoke-test-prod-webapp.sh"

echo
echo "Production deployment workflow completed."
