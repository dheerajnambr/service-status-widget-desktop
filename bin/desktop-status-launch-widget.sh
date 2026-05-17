#!/usr/bin/env bash
# GTK frosted-glass widget (top-right on GNOME Wayland via wmctrl).

set -euo pipefail

# shellcheck source=../lib/common.sh
source "$(dirname "$(readlink -f "$0")")/../lib/common.sh"
desktop_status_load_config

WIDGET="${DESKTOP_STATUS_BIN}/desktop-status-widget.py"
LAYER_LIB="/usr/lib/x86_64-linux-gnu/libgtk4-layer-shell.so.0"
ON_WAYLAND=0
[[ -n "${WAYLAND_DISPLAY:-}" || "${XDG_SESSION_TYPE:-}" == "wayland" ]] && ON_WAYLAND=1

if [[ "$ON_WAYLAND" -eq 1 ]]; then
  if ! command -v wmctrl >/dev/null 2>&1; then
    echo "desktop-status: install wmctrl: sudo apt install -y wmctrl" >&2
    exit 1
  fi
  export GDK_BACKEND=x11
  export DESKTOP_STATUS_USE_WMCTRL=1
  unset LD_PRELOAD
  echo "desktop-status: XWayland + wmctrl → top-right glass." >&2
else
  if [[ -f "$LAYER_LIB" ]]; then
    export LD_PRELOAD="${LAYER_LIB}${LD_PRELOAD:+:$LD_PRELOAD}"
  fi
fi

exec python3 "$WIDGET" "$@"
