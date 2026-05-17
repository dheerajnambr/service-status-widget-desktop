#!/usr/bin/env bash
# Conky fallback — desktop layer, top-right.

set -euo pipefail

# shellcheck source=../lib/common.sh
source "$(dirname "$(readlink -f "$0")")/../lib/common.sh"
desktop_status_load_config

mkdir -p "${DESKTOP_STATUS_STATE}"

if [[ ! -f "${DESKTOP_STATUS_CONKY_CONF}" ]]; then
  cp "${DESKTOP_STATUS_ROOT}/share/conky/conky.conf" "${DESKTOP_STATUS_CONKY_CONF}"
fi

"${DESKTOP_STATUS_BIN}/desktop-status.sh"

if ! command -v conky >/dev/null 2>&1; then
  echo "desktop-status: install: sudo apt install -y conky-all" >&2
  exit 1
fi

pkill -x conky 2>/dev/null || true
sleep 0.2

echo "desktop-status: Conky running (top-right)." >&2
exec conky -c "${DESKTOP_STATUS_CONKY_CONF}"
