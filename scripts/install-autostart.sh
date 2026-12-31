#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
APP_DIR=$(pwd)
if [ "$APP_DIR" != "$HOME/weather-kiosk" ] || [ "$(id -un)" != 'weather-kiosk' ]; then
    printf 'Install this kiosk as weather-kiosk from ~/weather-kiosk.\n' >&2
    exit 1
fi
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/bus}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-0}"
mkdir -p .kiosk/autostart-backup "$HOME/.config/systemd/user" "$HOME/.config/autostart" "$HOME/.config/kanshi"
backup_once() {
    source_file="$1"
    backup_name="$2"
    if [ ! -f ".kiosk/autostart-backup/$backup_name.present" ] && [ ! -f ".kiosk/autostart-backup/$backup_name.absent" ]; then
        if [ -f "$source_file" ]; then
            cp -p "$source_file" ".kiosk/autostart-backup/$backup_name"
            : > ".kiosk/autostart-backup/$backup_name.present"
        else
            : > ".kiosk/autostart-backup/$backup_name.absent"
        fi
    fi
}
backup_once "$HOME/.config/systemd/user/weather-dashboard.service" weather-dashboard.service
backup_once "$HOME/.config/systemd/user/weather-browser.service" weather-browser.service
backup_once "$HOME/.config/systemd/user/weather-watchdog.service" weather-watchdog.service
backup_once "$HOME/.config/systemd/user/weather-watchdog.timer" weather-watchdog.timer
backup_once "$HOME/.config/autostart/weather-kiosk.desktop" weather-kiosk.desktop
backup_once "$HOME/.config/kanshi/config" kanshi.conf
# Only identified trial units are stopped; completed measurements stay on disk.
for unit in weather-monitor-trial weather-browser-trial weather-dashboard-trial; do
    systemctl --user stop "$unit.service" 2>/dev/null || true
done
install -m 644 deploy/systemd/weather-dashboard.service "$HOME/.config/systemd/user/weather-dashboard.service"
install -m 644 deploy/systemd/weather-browser.service "$HOME/.config/systemd/user/weather-browser.service"
install -m 644 deploy/systemd/weather-watchdog.service "$HOME/.config/systemd/user/weather-watchdog.service"
install -m 644 deploy/systemd/weather-watchdog.timer "$HOME/.config/systemd/user/weather-watchdog.timer"
install -m 644 deploy/weather-kiosk.desktop "$HOME/.config/autostart/weather-kiosk.desktop"
install -m 644 deploy/kanshi.conf "$HOME/.config/kanshi/config"
systemd-analyze --user verify "$HOME/.config/systemd/user/weather-dashboard.service" "$HOME/.config/systemd/user/weather-browser.service" \
    "$HOME/.config/systemd/user/weather-watchdog.service" "$HOME/.config/systemd/user/weather-watchdog.timer"
systemctl --user daemon-reload
systemctl --user enable weather-dashboard.service
# The graphical session hook launches the browser after labwc, not at user-manager startup.
systemctl --user disable weather-browser.service 2>/dev/null || true
for pid in $(pgrep -u "$(id -u)" -x kanshi || true); do kill -HUP "$pid" 2>/dev/null || true; done
sh scripts/session-start.sh
printf 'Automatic startup installed. Dashboard and browser are starting in this desktop session.\n'
