#!/usr/bin/env bash
# Remove user install of desktop-status-widget.

set -euo pipefail

INSTALL_ROOT="${HOME}/.local/share/desktop-status-widget"
BIN_LINK="${HOME}/.local/bin"

systemctl --user disable --now desktop-status.service 2>/dev/null || true
systemctl --user disable --now desktop-status-update.timer 2>/dev/null || true

"${INSTALL_ROOT}/bin/stop-desktop-status.sh" 2>/dev/null || true

rm -f "${HOME}/.config/autostart/desktop-status.desktop"
rm -f "${HOME}/.config/systemd/user/desktop-status.service"
rm -f "${HOME}/.config/systemd/user/desktop-status-update.service"
rm -f "${HOME}/.config/systemd/user/desktop-status-update.timer"
systemctl --user daemon-reload 2>/dev/null || true

for cmd in desktop-status.sh desktop-status-widget.py \
  start-desktop-status.sh stop-desktop-status.sh \
  desktop-status-launch-widget.sh desktop-status-launch-conky.sh \
  install-deps.sh install-desktop-status.sh; do
  rm -f "${BIN_LINK}/${cmd}"
done

rm -rf "${INSTALL_ROOT}"
echo "desktop-status-widget uninstalled."
