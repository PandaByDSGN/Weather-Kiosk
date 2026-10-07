#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
APP_DIR=$(pwd)
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/bus}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-0}"
socket="$WAYLAND_DISPLAY"
case "$socket" in /*) ;; *) socket="$XDG_RUNTIME_DIR/$socket" ;; esac
attempt=0
until [ -S "$socket" ] && curl --silent --fail --max-time 2 --noproxy '*' http://127.0.0.1:8765/api/health >/dev/null; do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 30 ]; then
        printf 'Waiting for the Wayland desktop and weather dashboard; retrying through systemd.\n' >&2
        exit 1
    fi
    sleep 1
done
mkdir -p .kiosk/chromium-profile
# Kanshi maintains the installed HDMI profile; this also sets the best advertised
# 1080p mode now, including TVs which advertise 59.94 instead of exactly 60 Hz.
python3 - <<'PY'
import json, subprocess
try:
    outputs = json.loads(subprocess.check_output(['wlr-randr', '--json'], text=True, timeout=5))
    output = next(o for o in outputs if o['name'] == 'HDMI-A-1')
    modes = [m for m in output['modes'] if m['width'] == 1920 and m['height'] == 1080]
    mode = min(modes, key=lambda m: abs(m['refresh'] - 60))
    value = f"1920x1080@{mode['refresh']:.3f}Hz"
    subprocess.run(['wlr-randr', '--output', 'HDMI-A-1', '--on', '--mode', value], check=True, timeout=5)
except (OSError, ValueError, KeyError, StopIteration, subprocess.SubprocessError) as error:
    print(f'1080p display setup deferred ({type(error).__name__}); starting the dashboard on the available display.')
PY
# The public kiosk needs no saved sign-ins. Avoid a keyring unlock prompt on
# desktop auto-login by selecting Chromium's basic store for this profile only.
exec /usr/bin/chromium --ozone-platform=wayland --kiosk --no-first-run --password-store=basic \
    --noerrdialogs --disable-session-crashed-bubble --user-data-dir="$APP_DIR/.kiosk/chromium-profile" \
    --remote-debugging-address=127.0.0.1 --remote-debugging-port=9222 \
    http://127.0.0.1:8765
