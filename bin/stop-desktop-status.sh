#!/usr/bin/env bash
# Stop desktop status widget.

set -euo pipefail

# shellcheck source=../lib/common.sh
source "$(dirname "$(readlink -f "$0")")/../lib/common.sh"
desktop_status_load_config || true

pkill -f "${DESKTOP_STATUS_BIN}/desktop-status-widget.py" 2>/dev/null || true
pkill -x conky 2>/dev/null || true
rm -f "${DESKTOP_STATUS_STATE}/widget.lock"
echo "desktop-status: stopped."
