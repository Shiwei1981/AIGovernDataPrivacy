#!/usr/bin/env bash
# Build and push the production image to ACR.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/azure/common.sh
source "$SCRIPT_DIR/common.sh"

load_env_file
script_header
require_command docker
ensure_required_vars AZ_ACR_NAME PROD_CONTAINER_IMAGE_REPOSITORY

if [[ -z "$EFFECTIVE_PROD_IMAGE_REF" ]]; then
  echo "Unable to resolve the production image reference." >&2
  exit 1
fi

login_azure_with_spn
login_acr_with_spn

run_step "Building the production Docker image" \
  docker build -t "$EFFECTIVE_PROD_IMAGE_REF" -f "$REPO_ROOT/Dockerfile" "$REPO_ROOT"

run_step "Pushing the production Docker image to ACR" \
  docker push "$EFFECTIVE_PROD_IMAGE_REF"

echo "Production image reference: $EFFECTIVE_PROD_IMAGE_REF"
