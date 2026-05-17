#!/usr/bin/env bash
# Refresh status files (IP + custom service).

set -euo pipefail

# shellcheck source=../lib/common.sh
source "$(dirname "$(readlink -f "$0")")/../lib/common.sh"
desktop_status_load_config

OUT="${DESKTOP_STATUS_STATE}/status.txt"
JSON="${DESKTOP_STATUS_STATE}/status.json"
mkdir -p "${DESKTOP_STATUS_STATE}"

PUBLIC_IP=$(curl -s --max-time 3 "${PUBLIC_IP_URL}" 2>/dev/null || echo "N/A")
LAN_IP=$(hostname -I 2>/dev/null | awk '{print $1}')
[[ -z "$LAN_IP" ]] && LAN_IP="N/A"

SVC_UP=0
SVC_LABEL="DOWN"

if [[ -n "${SERVICE_NAME}" ]] && systemctl --user is-active --quiet "${SERVICE_NAME}" 2>/dev/null; then
  SVC_UP=1
  SVC_LABEL="${SERVICE_LABEL}"
elif curl -sf --max-time 2 "${HEALTH_URL}" >/dev/null 2>&1; then
  SVC_UP=1
  SVC_LABEL="${SERVICE_LABEL} (port ${SERVICE_PORT})"
fi

{
  echo "Public IP: ${PUBLIC_IP}"
  echo "LAN IP:    ${LAN_IP}"
  if [[ "$SVC_UP" -eq 1 ]]; then
    echo "Service:   UP (${SVC_LABEL})"
  else
    echo "Service:   DOWN"
  fi
} >"$OUT"

python3 -c "
import json, sys
json.dump(
    {
        'public_ip': sys.argv[1],
        'lan_ip': sys.argv[2],
        'service_up': sys.argv[3] == '1',
        'service_label': sys.argv[4],
    },
    open(sys.argv[5], 'w'),
)
" "$PUBLIC_IP" "$LAN_IP" "$SVC_UP" "$SVC_LABEL" "$JSON"
