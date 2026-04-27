#!/usr/bin/env bash
# Configure the production Azure Web App to run the ACR image.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/azure/common.sh
source "$SCRIPT_DIR/common.sh"

load_env_file
script_header
ensure_required_vars AZ_RESOURCE_GROUP AZ_WEBAPP_NAME AZ_DEPLOY_CLIENT_ID AZ_DEPLOY_CLIENT_SECRET

if [[ -z "$EFFECTIVE_PROD_IMAGE_REF" ]]; then
  echo "Unable to resolve the production image reference." >&2
  exit 1
fi

login_azure_with_spn

run_step "Configuring the production Azure Web App container image" \
  az webapp config container set \
    --resource-group "$AZ_RESOURCE_GROUP" \
    --name "$AZ_WEBAPP_NAME" \
    --container-image-name "$EFFECTIVE_PROD_IMAGE_REF" \
    --container-registry-url "https://${EFFECTIVE_PROD_ACR_LOGIN_SERVER}" \
    --container-registry-user "$AZ_DEPLOY_CLIENT_ID" \
    --container-registry-password "$AZ_DEPLOY_CLIENT_SECRET" \
    --output none

if [[ -n "$EFFECTIVE_PROD_APP_STARTUP_COMMAND" ]]; then
  run_step "Applying the production startup command override" \
    az webapp config set \
      --resource-group "$AZ_RESOURCE_GROUP" \
      --name "$AZ_WEBAPP_NAME" \
      --startup-file "$EFFECTIVE_PROD_APP_STARTUP_COMMAND" \
      --output none
else
  log_step "Skipping startup command override because no production startup command is configured"
fi

echo "Production container configuration step completed."
