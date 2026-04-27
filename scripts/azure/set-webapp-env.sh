#!/usr/bin/env bash
# Azure app settings script.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/azure/common.sh
source "$SCRIPT_DIR/common.sh"

load_env_file
script_header
ensure_required_vars \
  AZ_SUBSCRIPTION_ID \
  AZ_RESOURCE_GROUP \
  AZ_WEBAPP_NAME \
  PROD_AZURE_CLIENT_ID \
  PROD_AZURE_CLIENT_SECRET \
  AZURE_TENANT_ID \
  OIDC_AUTHORITY_URL \
  SESSION_SECRET \
  SQL_SERVER \
  SQL_DATABASE

login_azure_with_spn

app_settings=(
  "APP_ENV=${EFFECTIVE_PROD_APP_ENV}"
  "LOG_LEVEL=${EFFECTIVE_PROD_LOG_LEVEL}"
  "MOCK_AUTH_ENABLED=${EFFECTIVE_PROD_MOCK_AUTH_ENABLED}"
  "AZURE_TENANT_ID=${AZURE_TENANT_ID}"
  "PROD_AZURE_CLIENT_ID=${PROD_AZURE_CLIENT_ID}"
  "PROD_AZURE_CLIENT_SECRET=${PROD_AZURE_CLIENT_SECRET}"
  "AZURE_CLIENT_REDIRECT_URI_PRODUCTION=${AZURE_CLIENT_REDIRECT_URI_PRODUCTION:-}"
  "OIDC_CALLBACK_URL_PROD=${OIDC_CALLBACK_URL_PROD:-}"
  "OIDC_AUTHORITY_URL=${OIDC_AUTHORITY_URL}"
  "OIDC_USERINFO_URL=${OIDC_USERINFO_URL:-https://graph.microsoft.com/oidc/userinfo}"
  "SESSION_SECRET=${SESSION_SECRET}"
  "SESSION_COOKIE_NAME=${SESSION_COOKIE_NAME:-aigovern_session}"
  "SESSION_MAX_AGE_SECONDS=${SESSION_MAX_AGE_SECONDS:-3600}"
  "SESSION_COOKIE_HTTPS_ONLY=${SESSION_COOKIE_HTTPS_ONLY:-true}"
  "SQL_SERVER=${SQL_SERVER}"
  "SQL_DATABASE=${SQL_DATABASE}"
  "SQL_DRIVER=${SQL_DRIVER:-ODBC Driver 18 for SQL Server}"
  "SQL_CONNECTION_STRING=${SQL_CONNECTION_STRING:-}"
  "PURVIEW_ACCOUNT_NAME=${PURVIEW_ACCOUNT_NAME:-}"
  "PURVIEW_API_BASE_URL=${PURVIEW_API_BASE_URL:-}"
  "GRAPH_API_BASE_URL=${GRAPH_API_BASE_URL:-https://graph.microsoft.com/v1.0}"
  "WEBSITES_PORT=${EFFECTIVE_WEBSITES_PORT}"
)

run_step "Applying runtime environment variables to the production Azure Web App" \
  az webapp config appsettings set \
    --resource-group "$AZ_RESOURCE_GROUP" \
    --name "$AZ_WEBAPP_NAME" \
    --settings "${app_settings[@]}" \
    --output none

echo "Production Azure Web App settings step completed."
