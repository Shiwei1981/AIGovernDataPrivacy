#!/usr/bin/env bash
# Shared Azure deployment helpers.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
ENV_FILE="${ENV_FILE:-$REPO_ROOT/.env.local.PurviewIntegrated}"
DRY_RUN="${DRY_RUN:-false}"

log_step() {
  echo
  echo "==> $1"
}

run_step() {
  local description="$1"
  shift
  log_step "$description"
  if [[ "$DRY_RUN" == "true" ]]; then
    return 0
  fi
  "$@"
}

require_command() {
  local command_name="$1"
  if ! command -v "$command_name" >/dev/null 2>&1; then
    echo "Missing required command: $command_name" >&2
    exit 1
  fi
}

ensure_required_vars() {
  local var_name
  for var_name in "$@"; do
    if [[ -z "${!var_name:-}" ]]; then
      echo "Missing required environment variable: $var_name" >&2
      exit 1
    fi
  done
}

load_env_file() {
  if [[ ! -f "$ENV_FILE" ]]; then
    echo "Environment file not found: $ENV_FILE" >&2
    exit 1
  fi

  local line
  local key
  local value
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line#"${line%%[![:space:]]*}"}"
    line="${line%"${line##*[![:space:]]}"}"
    [[ -z "$line" || "$line" == \#* || "$line" == '//'*
    ]] && continue
    if [[ "$line" != *=* ]]; then
      continue
    fi
    key="${line%%=*}"
    value="${line#*=}"
    value="${value%$'\r'}"
    if [[ "$value" =~ ^\".*\"$ || "$value" =~ ^\'.*\'$ ]]; then
      value="${value:1:-1}"
    fi
    export "$key=$value"
  done < "$ENV_FILE"

  resolve_production_profile
}

resolve_production_profile() {
  export EFFECTIVE_PROD_APP_ENV="${PROD_APP_ENV:-${APP_ENV:-production}}"
  export EFFECTIVE_PROD_LOG_LEVEL="${PROD_LOG_LEVEL:-${LOG_LEVEL:-WARNING}}"
  export EFFECTIVE_PROD_MOCK_AUTH_ENABLED="${PROD_MOCK_AUTH_ENABLED:-${MOCK_AUTH_ENABLED:-false}}"
  export EFFECTIVE_PROD_APP_STARTUP_COMMAND="${PROD_APP_STARTUP_COMMAND:-${APP_STARTUP_COMMAND:-}}"
  export EFFECTIVE_PROD_SMOKE_MAX_RETRIES="${PROD_SMOKE_MAX_RETRIES:-${SMOKE_MAX_RETRIES:-60}}"
  export EFFECTIVE_PROD_SMOKE_RETRY_INTERVAL_SEC="${PROD_SMOKE_RETRY_INTERVAL_SEC:-${SMOKE_RETRY_INTERVAL_SEC:-10}}"
  export EFFECTIVE_PROD_CONTAINER_IMAGE_REPOSITORY="${PROD_CONTAINER_IMAGE_REPOSITORY:-}"
  export EFFECTIVE_PROD_CONTAINER_IMAGE_TAG="${PROD_CONTAINER_IMAGE_TAG:-latest}"
  export EFFECTIVE_PROD_ACR_LOGIN_SERVER="${PROD_ACR_LOGIN_SERVER:-}"
  export EFFECTIVE_WEBSITES_PORT="${WEBSITES_PORT:-8000}"
  export EFFECTIVE_PROD_APP_BASE_URL="${PROD_APP_BASE_URL:-https://${AZ_WEBAPP_NAME:-unset}.azurewebsites.net}"

  if [[ -z "$EFFECTIVE_PROD_ACR_LOGIN_SERVER" && -n "${AZ_ACR_NAME:-}" ]]; then
    EFFECTIVE_PROD_ACR_LOGIN_SERVER="${AZ_ACR_NAME}.azurecr.io"
    export EFFECTIVE_PROD_ACR_LOGIN_SERVER
  fi

  if [[ -n "$EFFECTIVE_PROD_ACR_LOGIN_SERVER" && -n "$EFFECTIVE_PROD_CONTAINER_IMAGE_REPOSITORY" ]]; then
    export EFFECTIVE_PROD_IMAGE_REF="${EFFECTIVE_PROD_ACR_LOGIN_SERVER}/${EFFECTIVE_PROD_CONTAINER_IMAGE_REPOSITORY}:${EFFECTIVE_PROD_CONTAINER_IMAGE_TAG}"
  else
    export EFFECTIVE_PROD_IMAGE_REF=""
  fi
}

login_azure_with_spn() {
  require_command az
  ensure_required_vars AZ_DEPLOY_TENANT_ID AZ_DEPLOY_CLIENT_ID AZ_DEPLOY_CLIENT_SECRET AZ_SUBSCRIPTION_ID
  run_step "Logging in to Azure with the deployment SPN" \
    az login \
      --service-principal \
      --username "$AZ_DEPLOY_CLIENT_ID" \
      --password "$AZ_DEPLOY_CLIENT_SECRET" \
      --tenant "$AZ_DEPLOY_TENANT_ID" \
      --output none
  run_step "Selecting the target Azure subscription" \
    az account set --subscription "$AZ_SUBSCRIPTION_ID"
}

login_acr_with_spn() {
  require_command az
  ensure_required_vars AZ_ACR_NAME AZ_DEPLOY_CLIENT_ID AZ_DEPLOY_CLIENT_SECRET
  run_step "Logging in to ACR with the deployment SPN" \
    az acr login \
      --name "$AZ_ACR_NAME" \
      --username "$AZ_DEPLOY_CLIENT_ID" \
      --password "$AZ_DEPLOY_CLIENT_SECRET" \
      --output none
}

script_header() {
  echo "Using environment file: $ENV_FILE"
  if [[ "$DRY_RUN" == "true" ]]; then
    echo "Dry-run mode is enabled. No Azure or Docker mutation will be performed."
  fi
}
