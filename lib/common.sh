# shellcheck shell=bash
# Shared paths and config for desktop-status-widget.

desktop_status_resolve_root() {
  if [[ -n "${DESKTOP_STATUS_ROOT:-}" ]]; then
    return 0
  fi
  local here
  here="$(readlink -f "${BASH_SOURCE[0]}")"
  DESKTOP_STATUS_ROOT="$(cd "$(dirname "$here")/.." && pwd)"
}

desktop_status_load_config() {
  desktop_status_resolve_root
  DESKTOP_STATUS_BIN="${DESKTOP_STATUS_ROOT}/bin"
  DESKTOP_STATUS_CONFIG="${DESKTOP_STATUS_ROOT}/config.env"
  DESKTOP_STATUS_STATE="${HOME}/.config/conky"
  DESKTOP_STATUS_CONKY_CONF="${DESKTOP_STATUS_STATE}/conky.conf"

  if [[ ! -f "${DESKTOP_STATUS_CONFIG}" ]]; then
    echo "desktop-status: missing ${DESKTOP_STATUS_CONFIG} — copy config.env.example to config.env" >&2
    return 1
  fi
  # shellcheck source=/dev/null
  source "${DESKTOP_STATUS_CONFIG}"

  : "${SERVICE_NAME:=my-service.service}"
  : "${SERVICE_PORT:=5000}"
  : "${SERVICE_LABEL:=my-service}"
  : "${HEALTH_URL:=}"
  : "${PUBLIC_IP_URL:=https://ifconfig.me}"
  : "${DESKTOP_STATUS_BACKEND:=gtk}"
  : "${REFRESH_SEC:=60}"

  if [[ -z "${HEALTH_URL}" ]]; then
    HEALTH_URL="http://127.0.0.1:${SERVICE_PORT}/"
  fi
  export SERVICE_NAME SERVICE_PORT SERVICE_LABEL HEALTH_URL PUBLIC_IP_URL
  export DESKTOP_STATUS_BACKEND REFRESH_SEC
  export DESKTOP_STATUS_ROOT DESKTOP_STATUS_BIN DESKTOP_STATUS_STATE
  export DESKTOP_STATUS_CONKY_CONF
}
