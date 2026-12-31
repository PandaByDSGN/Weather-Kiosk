#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/bus}"
# Disable the session hook first so it cannot bring a stopped browser back.
if [ -f "$HOME/.config/autostart/weather-kiosk.desktop" ]; then
    mv "$HOME/.config/autostart/weather-kiosk.desktop" "$HOME/.config/autostart/weather-kiosk.desktop.disabled"
fi
systemctl --user stop weather-watchdog.timer weather-watchdog.service 2>/dev/null || true
systemctl --user disable --now weather-dashboard.service
systemctl --user stop weather-browser.service
if cmp -s deploy/kanshi.conf "$HOME/.config/kanshi/config"; then
    if [ -f .kiosk/autostart-backup/kanshi.conf.present ]; then
        cp -p .kiosk/autostart-backup/kanshi.conf "$HOME/.config/kanshi/config"
    else
        mv "$HOME/.config/kanshi/config" "$HOME/.config/kanshi/weather-kiosk.config.disabled"
    fi
    for pid in $(pgrep -u "$(id -u)" -x kanshi || true); do kill -HUP "$pid" 2>/dev/null || true; done
fi
printf 'Automatic startup disabled; the Chromium profile and completed trial logs are preserved.\n'
