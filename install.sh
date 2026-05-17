#!/usr/bin/env bash
# Install desktop-status-widget for the current user.

set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_ROOT="${DESKTOP_STATUS_INSTALL_ROOT:-${HOME}/.local/share/desktop-status-widget}"
BIN_LINK="${HOME}/.local/bin"
CONFIG_DIR="${HOME}/.config"

echo "==> Installing to ${INSTALL_ROOT}"
mkdir -p "${INSTALL_ROOT}" "${BIN_LINK}" "${CONFIG_DIR}/conky" \
  "${CONFIG_DIR}/autostart" "${CONFIG_DIR}/systemd/user"

mkdir -p "${INSTALL_ROOT}"
cp -a "${SRC}/README.md" "${SRC}/bin" "${SRC}/lib" "${SRC}/share" \
  "${SRC}/systemd" "${SRC}/autostart" "${SRC}/config.env.example" \
  "${SRC}/install.sh" "${SRC}/uninstall.sh" "${INSTALL_ROOT}/"

if [[ ! -f "${INSTALL_ROOT}/config.env" ]]; then
  cp "${SRC}/config.env.example" "${INSTALL_ROOT}/config.env"
  echo "    Created ${INSTALL_ROOT}/config.env — edit SERVICE_NAME and SERVICE_PORT."
else
  cp "${SRC}/config.env" "${INSTALL_ROOT}/config.env" 2>/dev/null || true
fi

chmod +x "${INSTALL_ROOT}/bin/"*.sh "${INSTALL_ROOT}/install.sh" 2>/dev/null || true
chmod +x "${INSTALL_ROOT}/bin/desktop-status-widget.py" 2>/dev/null || true

echo "==> Linking commands into ${BIN_LINK}"
for cmd in desktop-status.sh desktop-status-widget.py \
  start-desktop-status.sh stop-desktop-status.sh \
  desktop-status-launch-widget.sh desktop-status-launch-conky.sh \
  install-deps.sh enable-autostart.sh; do
  ln -sf "${INSTALL_ROOT}/bin/${cmd}" "${BIN_LINK}/${cmd}"
done
ln -sf "${INSTALL_ROOT}/install.sh" "${BIN_LINK}/install-desktop-status.sh" 2>/dev/null || true
ln -sf "${INSTALL_ROOT}/bin/stop-desktop-status.sh" "${BIN_LINK}/stop-desktop-status.sh"

echo "==> Conky config"
cp "${INSTALL_ROOT}/share/conky/conky.conf" "${CONFIG_DIR}/conky/conky.conf"

echo "==> systemd user units (autostart at login)"
for unit in desktop-status.service desktop-status-update.service desktop-status-update.timer; do
  sed "s|@INSTALL_ROOT@|${INSTALL_ROOT}|g" \
    "${INSTALL_ROOT}/systemd/user/${unit}" >"${CONFIG_DIR}/systemd/user/${unit}"
done

echo "==> Enable GTK glass autostart (run again after login if this fails)"
"${INSTALL_ROOT}/bin/enable-autostart.sh" 2>/dev/null || \
  echo "    Run once logged in: ${INSTALL_ROOT}/bin/enable-autostart.sh"

echo ""
echo "Installed. Edit: ${INSTALL_ROOT}/config.env"
echo ""
echo "  Start now:  start-desktop-status.sh"
echo "  Stop:       stop-desktop-status.sh"
echo "  At login:   enabled (systemd user service + autostart)"
echo ""
echo "Optional: ./bin/install-deps.sh  (apt packages on new servers)"
