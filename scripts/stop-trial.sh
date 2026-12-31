#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export XDG_RUNTIME_DIR="/run/user/$(id -u)"
export DBUS_SESSION_BUS_ADDRESS="unix:path=$XDG_RUNTIME_DIR/bus"
export WAYLAND_DISPLAY=wayland-0
systemctl --user stop weather-monitor-trial.service 2>/dev/null || true
if ! systemctl --user is-active --quiet weather-browser-trial.service weather-dashboard-trial.service; then
    printf 'Measurement stopped. Installed kiosk and display settings are unchanged.\n'
    exit 0
fi
for unit in weather-browser-trial weather-dashboard-trial; do
    systemctl --user stop "$unit.service" 2>/dev/null || true
done
# Restore the saved display mode for this trial when available.
if [ -f .trial/original-display.json ]; then
    original_mode=$(python3 -c 'import json; p=json.load(open(".trial/original-display.json")); o=next(x for x in p if x["name"]=="HDMI-A-1"); m=next(x for x in o["modes"] if x.get("current")); print("%dx%d@%.3fHz" % (m["width"], m["height"], m["refresh"]))')
    wlr-randr --output HDMI-A-1 --mode "$original_mode"
fi
printf 'Trial stopped.\n'
