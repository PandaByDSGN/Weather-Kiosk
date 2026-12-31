#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/bus}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-0}"
exec 9>"$XDG_RUNTIME_DIR/weather-kiosk-session.lock"
flock 9
# Import only the desktop variables needed by the service, never the whole SSH environment.
set -- WAYLAND_DISPLAY XDG_RUNTIME_DIR DBUS_SESSION_BUS_ADDRESS
if [ -n "${DISPLAY:-}" ]; then set -- "$@" DISPLAY; fi
if [ -n "${XDG_CURRENT_DESKTOP:-}" ]; then set -- "$@" XDG_CURRENT_DESKTOP; fi
systemctl --user import-environment "$@"
systemctl --user start weather-dashboard.service
# Repeated hooks in one desktop session keep the existing browser. A new
# compositor or boot replaces the browser so it cannot retain a stale socket.
socket="$WAYLAND_DISPLAY"
case "$socket" in /*) ;; *) socket="$XDG_RUNTIME_DIR/$socket" ;; esac
socket_inode=$(stat -c %i "$socket" 2>/dev/null || printf 'waiting')
session_token="$(cat /proc/sys/kernel/random/boot_id):$WAYLAND_DISPLAY:$socket_inode"
token_file="$XDG_RUNTIME_DIR/weather-kiosk-session"
previous_token=$(cat "$token_file" 2>/dev/null || true)
if [ "$session_token" = "$previous_token" ] && systemctl --user is-active --quiet weather-browser.service; then
    systemctl --user start weather-browser.service
else
    systemctl --user restart weather-browser.service
fi
printf '%s\n' "$session_token" > "$token_file"
systemctl --user start weather-watchdog.timer
