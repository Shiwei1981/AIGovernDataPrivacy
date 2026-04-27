#!/usr/bin/env bash
# Azure SPN login script.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/azure/common.sh
source "$SCRIPT_DIR/common.sh"

load_env_file
script_header
login_azure_with_spn

echo "Azure SPN login step completed."
