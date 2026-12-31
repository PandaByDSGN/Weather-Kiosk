#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
APP_DIR=$(pwd)
export XDG_RUNTIME_DIR="/run/user/$(id -u)"
export DBUS_SESSION_BUS_ADDRESS="unix:path=$XDG_RUNTIME_DIR/bus"
export WAYLAND_DISPLAY=wayland-0
mkdir -p .trial logs
start_monitor() {
    systemd-run --user --unit=weather-monitor-trial --description="24-hour weather kiosk measurement" \
        --property=WorkingDirectory="$APP_DIR" \
        /usr/bin/python3 "$APP_DIR/scripts/trial-monitor.py" --hours 24
}
if systemctl --user is-active --quiet weather-monitor-trial.service; then
    printf 'A measurement is already running. Stop it before starting another trial.\n' >&2
    exit 1
fi
systemctl --user reset-failed weather-monitor-trial.service 2>/dev/null || true
case "${1:-}" in
    --monitor-only)
        for unit in weather-dashboard.service weather-browser.service weather-watchdog.timer; do
            if ! systemctl --user is-active --quiet "$unit"; then
                printf 'Installed kiosk unit %s is inactive.\n' "$unit" >&2
                exit 1
            fi
        done
        start_monitor
        printf 'Monitoring the installed kiosk for 24 hours.\n'
        exit 0 ;;
    '') ;;
    *) printf 'Usage: sh scripts/start-trial.sh [--monitor-only]\n' >&2; exit 1 ;;
esac
if systemctl --user is-active --quiet weather-browser.service weather-dashboard.service; then
    printf 'Use --monitor-only for the installed kiosk, or stop it before starting a separate trial.\n' >&2
    exit 1
fi
wlr-randr --json > .trial/original-display.json
# Adjust only the running display session; do not set boot-time configuration.
wlr-randr --output HDMI-A-1 --mode 1920x1080@60Hz
for unit in weather-dashboard-trial weather-browser-trial; do
    systemctl --user stop "$unit.service" 2>/dev/null || true
    systemctl --user reset-failed "$unit.service" 2>/dev/null || true
done
systemd-run --user --unit=weather-dashboard-trial --description="Weather dashboard trial" \
    --property=Restart=on-failure --property=RestartSec=5 --property=WorkingDirectory="$APP_DIR" \
    /usr/bin/python3 "$APP_DIR/server.py" --host 0.0.0.0
attempt=0
until curl --silent --fail --max-time 2 --noproxy '*' http://127.0.0.1:8765/api/health >/dev/null; do
    attempt=$((attempt + 1))
    [ "$attempt" -lt 20 ] || exit 1
    sleep 1
done
systemd-run --user --unit=weather-browser-trial --description="Weather kiosk browser trial" \
    --setenv=XDG_RUNTIME_DIR="$XDG_RUNTIME_DIR" --setenv=WAYLAND_DISPLAY="$WAYLAND_DISPLAY" \
    --setenv=DBUS_SESSION_BUS_ADDRESS="$DBUS_SESSION_BUS_ADDRESS" \
    --property=Restart=on-failure --property=RestartSec=10 \
    /usr/bin/chromium --ozone-platform=wayland --kiosk --no-first-run --password-store=basic \
    --noerrdialogs --disable-session-crashed-bubble --user-data-dir="$APP_DIR/.trial/chromium-profile" \
    --remote-debugging-address=127.0.0.1 --remote-debugging-port=9222 \
    http://127.0.0.1:8765
start_monitor
printf 'Trial started. Dashboard: http://%s:8765\n' "$(hostname -I | cut -d ' ' -f 1)"
