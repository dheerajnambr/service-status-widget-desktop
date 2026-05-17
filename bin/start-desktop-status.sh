#!/usr/bin/env bash
# Start desktop status widget (single instance).

set -euo pipefail

# shellcheck source=../lib/common.sh
source "$(dirname "$(readlink -f "$0")")/../lib/common.sh"
desktop_status_load_config

LOCK="${DESKTOP_STATUS_STATE}/widget.lock"
mkdir -p "${DESKTOP_STATUS_STATE}"

exec 9>"$LOCK"
if ! flock -n 9; then
  echo "desktop-status: already running." >&2
  exit 0
fi

pkill -f "${DESKTOP_STATUS_BIN}/desktop-status-widget.py" 2>/dev/null || true
pkill -x conky 2>/dev/null || true
sleep 0.3

"${DESKTOP_STATUS_BIN}/desktop-status.sh"

if systemctl --user list-unit-files desktop-status-update.timer &>/dev/null; then
  systemctl --user enable --now desktop-status-update.timer 2>/dev/null || true
fi

BACKEND="${DESKTOP_STATUS_BACKEND:-auto}"

run_conky() {
  echo "desktop-status: backend=Conky (top-right)." >&2
  set +e
  "${DESKTOP_STATUS_BIN}/desktop-status-launch-conky.sh"
  local rc=$?
  set -e
  [[ "$rc" -eq 0 ]] || exit "$rc"
}

run_gtk() {
  echo "desktop-status: backend=GTK (frosted glass)." >&2
  set +e
  nohup "${DESKTOP_STATUS_BIN}/desktop-status-launch-widget.sh" \
    >>"${DESKTOP_STATUS_STATE}/widget.log" 2>&1 &
  sleep 1.2
  if pgrep -f "${DESKTOP_STATUS_BIN}/desktop-status-widget.py" >/dev/null; then
    return 0
  fi
  return 1
}

case "$BACKEND" in
  conky)
    run_conky
    ;;
  gtk|auto|*)
    pkill -x conky 2>/dev/null || true
    if ! run_gtk; then
      echo "desktop-status: GTK glass failed (Conky fallback disabled)." >&2
      echo "desktop-status: see ${DESKTOP_STATUS_STATE}/widget.log" >&2
      exit 1
    fi
    ;;
esac
