# Desktop Status Widget

Frosted-glass desktop panel (GTK) or Conky fallback showing **public IP**, **LAN IP**, and a **custom systemd service** status. Designed for **Ubuntu GNOME** (Wayland); top-right placement uses **wmctrl** + XWayland.

## Quick start (this machine)

```bash
cd ~/Documents/desktop-status-widget
./bin/install-deps.sh    # once per server (apt packages)
./install.sh             # install for your user + enable autostart
start-desktop-status.sh  # start now
```

## Copy to another server

```bash
# On your laptop — pack the folder (no secrets required)
tar -czf desktop-status-widget.tar.gz -C ~/Documents desktop-status-widget

# On the new server
tar -xzf desktop-status-widget.tar.gz
cd desktop-status-widget
cp config.env.example config.env
nano config.env          # edit service name, port, etc.
./bin/install-deps.sh
./install.sh
```

Installed location: `~/.local/share/desktop-status-widget/`  
Commands linked in: `~/.local/bin/`

## Configuration (`config.env`)

Copy `config.env.example` to `config.env` before first install (install.sh creates it if missing).

| Variable | Description | Example |
|----------|-------------|---------|
| `SERVICE_NAME` | systemd **user** unit to check | `home-library.service` |
| `SERVICE_PORT` | TCP port for HTTP health check | `5000` |
| `SERVICE_LABEL` | Text when service is UP | `home-library` |
| `HEALTH_URL` | Optional full URL (overrides port) | `http://127.0.0.1:5000/` |
| `PUBLIC_IP_URL` | URL to fetch public IP | `https://ifconfig.me` |
| `DESKTOP_STATUS_BACKEND` | `gtk` (glass), `conky`, or `auto` | `gtk` |
| `REFRESH_SEC` | Hint for refresh interval | `60` |

### Example: different app on port 8080

```bash
SERVICE_NAME="my-api.service"
SERVICE_PORT="8080"
SERVICE_LABEL="my-api"
HEALTH_URL="http://127.0.0.1:8080/health"
```

### Example: HTTP only (no systemd unit)

```bash
SERVICE_NAME=""
SERVICE_PORT="3000"
SERVICE_LABEL="node-app"
```

After editing:

```bash
~/.local/share/desktop-status-widget/bin/desktop-status.sh
start-desktop-status.sh
```

## Commands

| Command | Action |
|---------|--------|
| `start-desktop-status.sh` | Start widget |
| `stop-desktop-status.sh` | Stop widget |
| `desktop-status.sh` | Refresh IP/status files only |
| `desktop-status-launch-widget.sh` | GTK glass only (foreground) |
| `desktop-status-launch-conky.sh` | Conky only |

## Autostart at login

`./install.sh` enables:

1. **systemd user service** `desktop-status.service` (starts with graphical session)
2. **Timer** `desktop-status-update.timer` (refreshes data every minute)
3. **GNOME autostart** entry (backup)

Check:

```bash
systemctl --user status desktop-status.service
systemctl --user status desktop-status-update.timer
```

Disable autostart:

```bash
systemctl --user disable --now desktop-status.service
rm -f ~/.config/autostart/desktop-status.desktop
```

## Dependencies (`install-deps.sh`)

- `python3`, `python3-gi`, `gir1.2-gtk-4.0` — GTK glass widget  
- `wmctrl` — top-right position on Wayland  
- `curl` — public IP + health checks  
- `conky-all` — optional fallback panel  
- `gir1.2-gtk4layershell-1.0` — optional (layer-shell; not required on GNOME)

## Backends

- **gtk** (recommended): frosted glass card, top-right via wmctrl on Wayland  
- **conky**: dark panel on desktop layer; no real blur  
- **auto**: try gtk, then conky  

## Uninstall

```bash
./uninstall.sh
```

## Files layout

```
desktop-status-widget/
├── README.md
├── config.env.example
├── config.env              # your settings (edit)
├── install.sh / uninstall.sh
├── bin/                    # scripts + desktop-status-widget.py
├── lib/common.sh
├── share/conky/conky.conf
├── systemd/user/           # autostart + timer templates
└── autostart/              # GNOME desktop entry template
```

## Troubleshooting

- **Centered instead of top-right:** run `desktop-status-launch-widget.sh` (needs `wmctrl`).  
- **Black fullscreen:** do not use old scripts; use this package only.  
- **Stop everything:** `stop-desktop-status.sh`  
- **Logs:** `~/.config/conky/widget.log`
