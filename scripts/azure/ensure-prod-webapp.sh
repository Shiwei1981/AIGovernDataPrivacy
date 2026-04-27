#!/usr/bin/env bash
# Ensure the production Azure Web App infrastructure exists.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/azure/common.sh
source "$SCRIPT_DIR/common.sh"

load_env_file
script_header
ensure_required_vars \
  AZ_SUBSCRIPTION_ID \
  AZ_RESOURCE_GROUP \
  AZ_LOCATION \
  AZ_APP_SERVICE_PLAN \
  AZ_APP_SERVICE_SKU \
  AZ_WEBAPP_NAME \
  AZ_DEPLOY_CLIENT_ID \
  AZ_DEPLOY_CLIENT_SECRET

if [[ -z "$EFFECTIVE_PROD_IMAGE_REF" ]]; then
  echo "Unable to resolve the production image reference." >&2
  exit 1
fi

login_azure_with_spn

log_step "Ensuring the production resource group exists"
if [[ "$DRY_RUN" != "true" ]]; then
  if ! az group show --name "$AZ_RESOURCE_GROUP" --output none 2>/dev/null; then
    az group create \
      --name "$AZ_RESOURCE_GROUP" \
      --location "$AZ_LOCATION" \
      --output none
  fi
fi

log_step "Ensuring the production App Service plan exists"
if [[ "$DRY_RUN" != "true" ]]; then
  if ! az appservice plan show --resource-group "$AZ_RESOURCE_GROUP" --name "$AZ_APP_SERVICE_PLAN" --output none 2>/dev/null; then
    az appservice plan create \
      --resource-group "$AZ_RESOURCE_GROUP" \
      --name "$AZ_APP_SERVICE_PLAN" \
      --location "$AZ_LOCATION" \
      --sku "$AZ_APP_SERVICE_SKU" \
      --is-linux \
      --output none
  fi
fi

log_step "Ensuring the production Azure Web App exists"
if [[ "$DRY_RUN" != "true" ]]; then
  if ! az webapp show --resource-group "$AZ_RESOURCE_GROUP" --name "$AZ_WEBAPP_NAME" --output none 2>/dev/null; then
    az webapp create \
      --resource-group "$AZ_RESOURCE_GROUP" \
      --plan "$AZ_APP_SERVICE_PLAN" \
      --name "$AZ_WEBAPP_NAME" \
      --container-image-name "$EFFECTIVE_PROD_IMAGE_REF" \
      --container-registry-url "https://${EFFECTIVE_PROD_ACR_LOGIN_SERVER}" \
      --container-registry-user "$AZ_DEPLOY_CLIENT_ID" \
      --container-registry-password "$AZ_DEPLOY_CLIENT_SECRET" \
      --https-only true \
      --output none
  fi
fi

run_step "Configuring Always On for the production Azure Web App" \
  az webapp config set \
    --resource-group "$AZ_RESOURCE_GROUP" \
    --name "$AZ_WEBAPP_NAME" \
    --always-on true \
    --output none

echo "Production Azure Web App infrastructure step completed."
