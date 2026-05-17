#!/usr/bin/env bash
# Install Ubuntu packages required by desktop-status-widget.

set -euo pipefail

echo "Installing dependencies (apt)…"
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
  python3 \
  python3-gi \
  gir1.2-gtk-4.0 \
  wmctrl \
  curl \
  conky-all \
  fonts-dejavu-core \
  gir1.2-gtk4layershell-1.0 \
  libgtk4-layer-shell0 \
  2>/dev/null || sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
  python3 python3-gi gir1.2-gtk-4.0 wmctrl curl conky-all fonts-dejavu-core

echo "Dependencies installed."
