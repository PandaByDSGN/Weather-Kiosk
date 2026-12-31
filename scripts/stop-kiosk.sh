#!/bin/sh
set -eu
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/bus}"
systemctl --user stop weather-watchdog.timer weather-watchdog.service 2>/dev/null || true
systemctl --user stop weather-browser.service weather-dashboard.service
printf 'Weather kiosk stopped for this session. Automatic startup is still installed.\n'
