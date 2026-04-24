#!/usr/bin/env bash
# Initialize the base Microsoft Purview environment for this project.

set -euo pipefail

SCRIPT_DIR="$(CDPATH="" cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(CDPATH="" cd "$SCRIPT_DIR/.." && pwd)"
ENV_FILE="$REPO_ROOT/.env.local"

log() {
    printf '[INFO] %s\n' "$*"
}

warn() {
    printf '[WARN] %s\n' "$*" >&2
}

fail() {
    printf '[ERROR] %s\n' "$*" >&2
    exit 1
}

require_command() {
    local command_name="$1"
    command -v "$command_name" >/dev/null 2>&1 || fail "Required command not found: $command_name"
}

load_env_file() {
    [[ -f "$ENV_FILE" ]] || fail "Missing environment file: $ENV_FILE"

    set -a
    # shellcheck disable=SC1090
    source "$ENV_FILE"
    set +a
}

require_env() {
    local var_name="$1"
    [[ -n "${!var_name:-}" ]] || fail "Missing required environment variable: $var_name"
}

resolve_purview_location() {
    if [[ -n "${PURVIEW_LOCATION:-}" ]]; then
        printf '%s' "$PURVIEW_LOCATION"
        return
    fi

    printf '%s' "$AZ_LOCATION"
}

sanitize_name() {
    local raw_value="$1"
    local sanitized
    sanitized="$(printf '%s' "$raw_value" | tr '[:upper:]' '[:lower:]' | tr -cd 'a-z0-9')"
    printf '%s' "$sanitized"
}

infer_purview_account_name() {
    if [[ -n "${PURVIEW_ACCOUNT_NAME:-}" ]]; then
        printf '%s' "$PURVIEW_ACCOUNT_NAME"
        return
    fi

    local base_name
    local subscription_suffix
    base_name="$(sanitize_name "${AZ_WEBAPP_NAME:-aigovernpurview}")"
    [[ -n "$base_name" ]] || base_name="aigovernpurview"
    subscription_suffix="$(printf '%s' "$AZ_SUBSCRIPTION_ID" | tr -cd 'a-zA-Z0-9' | cut -c1-6 | tr '[:upper:]' '[:lower:]')"
    printf 'pv%s%s' "$base_name" "$subscription_suffix"
}

infer_managed_resource_group_name() {
    if [[ -n "${PURVIEW_MANAGED_RESOURCE_GROUP:-}" ]]; then
        printf '%s' "$PURVIEW_MANAGED_RESOURCE_GROUP"
        return
    fi

    local account_name="$1"
    printf '%s' "${AZ_RESOURCE_GROUP}-${account_name}-managed"
}

ensure_purview_extension() {
    if az extension show --name purview >/dev/null 2>&1; then
        log "Azure CLI purview extension already installed"
        return
    fi

    log "Installing Azure CLI purview extension"
    az config set extension.dynamic_install_allow_preview=true >/dev/null
    az extension add --name purview --allow-preview true >/dev/null
}

azure_login() {
    local tenant_id="$1"
    local client_id="$2"
    local client_secret="$3"

    log "Logging in to Azure with service principal"
    az login \
        --service-principal \
        --username "$client_id" \
        --password "$client_secret" \
        --tenant "$tenant_id" \
        --output none
}

register_provider() {
    local provider_namespace="$1"
    local state

    state="$(az provider show --namespace "$provider_namespace" --query registrationState -o tsv 2>/dev/null || true)"
    if [[ "$state" == "Registered" ]]; then
        log "Provider already registered: $provider_namespace"
        return
    fi

    log "Registering provider: $provider_namespace"
    az provider register --namespace "$provider_namespace" --wait >/dev/null
}

purview_account_exists() {
    local account_name="$1"
    az purview account show \
        --name "$account_name" \
        --resource-group "$AZ_RESOURCE_GROUP" \
        --subscription "$AZ_SUBSCRIPTION_ID" \
        --output none >/dev/null 2>&1
}

create_purview_account() {
    local account_name="$1"
    local purview_location="$2"
    local managed_group_name="$3"
    local public_network_access="$4"

    log "Creating Purview account: $account_name"
    az purview account create \
        --name "$account_name" \
        --resource-group "$AZ_RESOURCE_GROUP" \
        --subscription "$AZ_SUBSCRIPTION_ID" \
        --location "$purview_location" \
        --managed-group-name "$managed_group_name" \
        --public-network-access "$public_network_access" \
        --tags "Purview environment=ProofOfConcept" "Project=AIGovernDataPrivacy" >/dev/null

    az purview account wait \
        --name "$account_name" \
        --resource-group "$AZ_RESOURCE_GROUP" \
        --subscription "$AZ_SUBSCRIPTION_ID" \
        --created
}

lookup_service_principal_object_id() {
    local client_id="$1"
    az ad sp show --id "$client_id" --query id -o tsv
}

add_root_collection_admin() {
    local account_name="$1"
    local object_id="$2"

    [[ -n "$object_id" ]] || {
        warn "Skipping root collection admin assignment because object id is empty"
        return
    }

    log "Adding root collection admin: $object_id"
    az purview account add-root-collection-admin \
        --name "$account_name" \
        --resource-group "$AZ_RESOURCE_GROUP" \
        --subscription "$AZ_SUBSCRIPTION_ID" \
        --object-id "$object_id" >/dev/null || warn "Failed to add root collection admin automatically"
}

main() {
    require_command az
    load_env_file

    require_env AZ_SUBSCRIPTION_ID
    require_env AZ_RESOURCE_GROUP
    require_env AZ_LOCATION

    local login_tenant_id="${AZ_DEPLOY_TENANT_ID:-${AZURE_TENANT_ID:-}}"
    local login_client_id="${AZ_DEPLOY_CLIENT_ID:-${AZURE_CLIENT_ID:-}}"
    local login_client_secret="${AZ_DEPLOY_CLIENT_SECRET:-${AZURE_CLIENT_SECRET:-}}"

    [[ -n "$login_tenant_id" ]] || fail "Missing deploy or application tenant id in .env.local"
    [[ -n "$login_client_id" ]] || fail "Missing deploy or application client id in .env.local"
    [[ -n "$login_client_secret" ]] || fail "Missing deploy or application client secret in .env.local"

    ensure_purview_extension
    azure_login "$login_tenant_id" "$login_client_id" "$login_client_secret"

    log "Setting active subscription: $AZ_SUBSCRIPTION_ID"
    az account set --subscription "$AZ_SUBSCRIPTION_ID"

    register_provider "Microsoft.Purview"
    register_provider "Microsoft.Storage"
    register_provider "Microsoft.EventHub"

    local purview_account_name
    local purview_location
    local managed_resource_group_name
    local public_network_access
    local root_collection_admin_object_id

    purview_account_name="$(infer_purview_account_name)"
    purview_location="$(resolve_purview_location)"
    managed_resource_group_name="$(infer_managed_resource_group_name "$purview_account_name")"
    public_network_access="${PURVIEW_PUBLIC_NETWORK_ACCESS:-Enabled}"

    if purview_account_exists "$purview_account_name"; then
        log "Purview account already exists: $purview_account_name"
    else
        create_purview_account "$purview_account_name" "$purview_location" "$managed_resource_group_name" "$public_network_access"
    fi

    root_collection_admin_object_id="${PURVIEW_ROOT_COLLECTION_ADMIN_OBJECT_ID:-}"
    if [[ -z "$root_collection_admin_object_id" ]]; then
        log "No PURVIEW_ROOT_COLLECTION_ADMIN_OBJECT_ID provided, using the deployment service principal object id"
        root_collection_admin_object_id="$(lookup_service_principal_object_id "$login_client_id")"
    fi

    add_root_collection_admin "$purview_account_name" "$root_collection_admin_object_id"

    cat <<EOF
[INFO] Purview initialization completed.
[INFO] Subscription: $AZ_SUBSCRIPTION_ID
[INFO] Resource group: $AZ_RESOURCE_GROUP
[INFO] Purview account: $purview_account_name
[INFO] Purview location: $purview_location
[INFO] Managed resource group: $managed_resource_group_name
[INFO] Portal: https://purview.microsoft.com/

[INFO] Optional next step:
[INFO] If you want a human administrator in the portal, add PURVIEW_ROOT_COLLECTION_ADMIN_OBJECT_ID to .env.local and rerun this script.
EOF
}

main "$@"