#!/usr/bin/env bash
# Enable glass widget autostart at login (systemd + GNOME).

set -euo pipefail

# shellcheck source=../lib/common.sh
source "$(dirname "$(readlink -f "$0")")/../lib/common.sh"
desktop_status_load_config

CONFIG_DIR="${HOME}/.config"
INSTALL_ROOT="${DESKTOP_STATUS_ROOT}"

echo "==> Installing systemd user units"
mkdir -p "${CONFIG_DIR}/systemd/user" "${CONFIG_DIR}/autostart"

for unit in desktop-status.service desktop-status-update.service desktop-status-update.timer; do
  sed "s|@INSTALL_ROOT@|${INSTALL_ROOT}|g" \
    "${INSTALL_ROOT}/systemd/user/${unit}" >"${CONFIG_DIR}/systemd/user/${unit}"
done

sed "s|@INSTALL_ROOT@|${INSTALL_ROOT}|g" \
  "${INSTALL_ROOT}/autostart/desktop-status.desktop" \
  >"${CONFIG_DIR}/autostart/desktop-status.desktop"

if ! systemctl --user daemon-reload; then
  echo "desktop-status: could not talk to user systemd (log in to a desktop session first)." >&2
  exit 1
fi

systemctl --user enable desktop-status.service
systemctl --user enable desktop-status-update.timer
systemctl --user start desktop-status-update.timer 2>/dev/null || true

if systemctl --user start desktop-status.service 2>/dev/null; then
  echo "==> Started glass widget now."
else
  echo "==> Autostart enabled; glass will start on next login."
fi

echo ""
systemctl --user is-enabled desktop-status.service desktop-status-update.timer
echo ""
echo "GTK glass autostart is ON (Conky will not start)."
echo "Config: ${INSTALL_ROOT}/config.env"
echo "Stop:   stop-desktop-status.sh"
