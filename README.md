# Portland weather kiosk

A small Python server and a single HTML page for the Raspberry Pi 4, 1 GB. The dashboard displays one muted Sinclair/KATU Downtown Portland live view, eight refreshed regional camera images, NWS outdoor conditions at Portland International Airport, local NWS alerts, and a Portland clock. Air temperature, relative humidity, and dew point remain visible together for shift checks.

![Weather kiosk dashboard showing Downtown Portland, regional cameras, and temperature, humidity, and dew point](docs/images/weather-kiosk.png)

Dashboard screenshot captured October 2, 2026. Camera imagery courtesy of KATU / Sinclair and PBOT / TripCheck.

## Current sources

- Downtown Portland: Sinclair/KATU H.264 live stream in the large panel; one decoder runs continuously while the smaller photos rotate.
- Fremont Bridge, Government Camp, and Multnomah Falls parking: ODOT, refreshed every 5 minutes.
- Broadway/Lovejoy, Glisan/16th, Couch/15th, and Burnside/15th: PBOT via TripCheck, refreshed every 5 minutes; downtown and Pearl views appear first in the rotation.
- Timberline Lodge: refreshed every 2 minutes.
- Conditions and alerts: National Weather Service, checked every 5 minutes.

See [FEEDS.md](FEEDS.md) for source validation and the pinned HLS player provenance. The readings come from KPDX, clearly labeled as PDX airport, rather than a sensor at the datacenter. The nearest NWS observation station returned for the Pearl-area point was KPDX; a reliable station in the Pearl District providing all three measurements was not confirmed. Alerts are requested for a representative Pearl District point (45.529, -122.682).

## Run manually

Python 3.10 or newer and Pillow are needed. Pillow was already installed on this Pi. On another machine, install `requirements.txt` first. The HTTP server, weather API, and frontend otherwise use built-in libraries.

For development on a machine without an existing kiosk server:

```sh
python3 server.py
```

Open `http://127.0.0.1:8765`. For a LAN preview, run `python3 server.py --host 0.0.0.0`. On the configured Pi, stop the permanent services with `scripts/stop-kiosk.sh` before starting another server on this port. The server exposes only a read-only dashboard, its images, and health data; it has no administrative endpoints. Camera choices and refresh intervals are in `cameras.json`.

## Permanent Raspberry Pi startup

The files are deployed to `/home/weather-kiosk/weather-kiosk`. Install or reinstall startup as the `weather-kiosk` user:

```sh
cd ~/weather-kiosk
/bin/sh scripts/install-autostart.sh
```

The installer backs up replaced files, installs `weather-dashboard.service` and `weather-browser.service` under `~/.config/systemd/user/`, and enables the dashboard at the user manager's `default.target`. It creates `~/.config/autostart/weather-kiosk.desktop` so the desktop session calls `scripts/session-start.sh`, imports its Wayland environment, and starts the browser service. The existing LightDM autologin supplies the `weather-kiosk` desktop session; the system labwc startup file is retained.

The browser wrapper `scripts/start-browser.sh` waits for the Wayland socket and dashboard health endpoint, selects supported 1080p60 output on HDMI-A-1, and runs Chromium fullscreen with a dedicated `~/weather-kiosk/.kiosk/chromium-profile`. The installer also manages `~/.config/kanshi/config` for that display mode and preserves the previous config. The backend and browser services restart after crashes; live-stream recovery and photo fallback run inside the page. Installation starts both services in the current desktop session without rebooting.

Completed trial logs are preserved. Permanent startup launches the dashboard and browser; the 24-hour measurement process is run separately when requested.

The dedicated kiosk profile uses Chromium's `--password-store=basic` option to avoid a desktop keyring password prompt during automatic login. Existing desktop keyrings remain intact. This profile is for the public weather dashboard; passwords saved in it would not have keyring protection.

Useful checks from the Pi's terminal or SSH session:

```sh
systemctl --user status weather-dashboard.service weather-browser.service
curl --fail http://127.0.0.1:8765/api/health
journalctl --user -u weather-dashboard.service -u weather-browser.service -n 50
python3 scripts/browser_state.py
```

Chromium's diagnostic port remains bound to `127.0.0.1:9222`. Dashboard access from this PC is `http://192.168.137.157:8765` while the Pi retains that address and the PC is on the same LAN. Use the new address if the network changes it.

### Stop or disable startup

To stop the current kiosk session while retaining startup for the next desktop login:

```sh
cd ~/weather-kiosk
/bin/sh scripts/stop-kiosk.sh
```

To disable permanent startup:

```sh
cd ~/weather-kiosk
/bin/sh scripts/disable-autostart.sh
```

That disables the desktop hook, disables and stops the backend, stops the browser, and restores the installer's backed-up kanshi config when the current config still matches the managed version. Reinstall with `install-autostart.sh` to enable the kiosk again.

The equivalent manual commands for stopping startup are:

```sh
mv ~/.config/autostart/weather-kiosk.desktop ~/.config/autostart/weather-kiosk.desktop.disabled
systemctl --user disable --now weather-dashboard.service
systemctl --user stop weather-browser.service
```

These manual commands leave the kanshi display config in place; use `disable-autostart.sh` when its backed-up display configuration should also be restored. Stopping or disabling startup preserves the application, cached images, and trial logs.

### Reboot verification

The installer can verify the current session immediately. Automatic startup after a reboot requires a separate check when you reboot the Pi:

1. Confirm the existing desktop autologin completes and the TV returns to the fullscreen kiosk at 1080p60.
2. Run the service and health checks above. Both permanent services should be active.
3. Confirm the live label appears after playback advances, regional photos rotate, and temperature, humidity, and dew point remain visible. A provider outage should show photo fallback and retry status.
4. Confirm `weather-monitor-trial.service` has not started; permanent boot should not run another 24-hour measurement.

The completed endurance trial validates a running desktop session. Reboot recovery remains unverified until this check is performed.

## Completed 24-hour trial — October 2, 2026

The live-video trial finished with 1,430 checks, no dashboard failures, no samples with Chromium missing, and no service restarts. Weather and alerts remained fresh. In 1,411 checks, presented-frame counters explicitly advanced; no comparable frame-progress checks showed nonprogress.

Timberline accounted for all 34 camera-source warning samples, including three stale samples; its last good image remained available. Eight browser diagnostic samples timed out and leave playback unknown at those moments. One successful probe observed reconnecting with photo fallback, followed by healthy playback at the next check. Two automatic player resets occurred across the run. These are sampled observations, not exact outage durations or a claim of uninterrupted playback.

Minimum available system RAM was 97.2 MiB. Peak logical zram swap use was about 905 MiB; the reported historical peak physical zram storage was about 184 MiB. Logical swap size is distinct from the RAM actually used to store compressed pages. Memory repeatedly grew and recovered following player resets, so headroom on this 1 GB Pi remains a constraint. Maximum temperature was 66.705°C, throttling was `0x0` at every check, and no kernel memory events occurred within the trial.

`logs/trial-summary.json` is the completed summary, and `logs/trial.jsonl` contains the sampled evidence. The October 1 deployment preflight is retained as `logs/trial-summary-sinclair-preflight.json`; the earlier photo-only summary is `logs/trial-summary-before-sinclair.json`.

## Optional diagnostic trial

The original `scripts/start-trial.sh` and `scripts/stop-trial.sh` remain available for a separate 24-hour diagnostic run. They use transient user services named `weather-dashboard-trial`, `weather-browser-trial`, and `weather-monitor-trial`, with a separate `.trial/chromium-profile` and saved display mode under `.trial/`.

Stop permanent services before starting another trial, and save the completed trial logs first: another measurement overwrites `logs/trial-summary.json` and rotates `logs/trial.jsonl`.

```sh
cd ~/weather-kiosk
/bin/sh scripts/stop-kiosk.sh
/bin/sh scripts/start-trial.sh
```

To finish the optional trial and return to permanent operation in the current desktop session:

```sh
/bin/sh scripts/stop-trial.sh
/bin/sh scripts/session-start.sh
```

The monitor samples available RAM, logical swap, temperature, server health, source warnings, and browser playback about once per minute. Measurement time adds to that interval, so brief interruptions can occur between samples. A standard-library probe reads actual video state and frame counters through loopback CDP; failed probes are diagnostic gaps, and process presence alone does not establish playback. A visual check remains useful. The image cache retains the latest successful image for each source.

## Freshness and outages

The live hero is labeled Live only after playback advances. Startup failure or a stall longer than 15 seconds switches the large panel to rotating photos and reconnects with a capped delay. The smaller panels keep rotating all eight cameras. The video element persists through photo rotations and polling, and the old player is destroyed before retrying. One minute of stable playback resets the retry backoff. No live source freshness claim comes from the Python API; the browser measures playback. A moving stream is not proof that the provider's camera scene is current.

HLS.js 1.7.3 light is vendored under `web/vendor/`, with its Apache-2.0 license. Only that exact JS asset is publicly served. The content policy allows video requests to the verified Sinclair CloudFront host and local blob media buffers; scripts are local, workers are disabled, and no third-party iframe runs. The optional `live_camera` setting in `cameras.json` can be set to null to return to the photo-only layout.

The browser retains the last good image if a refresh fails. “Checked” means the source returned image data, not that the camera captured a new frame. Byte-change time is tracked separately; an unchanged-image warning is not proof that a camera has failed. Missing or stale weather/alert data is visibly distinguished from current data and from no active alerts. Expired or ended alerts are removed even while offline.

ODOT/PBOT images have fixed white metadata strips around the photograph. The server preserves the raw provider image and metadata in its cache, extracts the actual 320×240 scene for display, and uses a separate hash for the displayed JPEG. Original capture timestamps remain available in the raw cache/source image. Camera scene masks are preserved. A provider image size change causes a warning and retains the last good image until the crop configuration is reviewed. The UI uses filling photos and overlay captions, with provider attribution and Checked status retained outside the removed strips.

Source requests have a 20-second timeout, an 8 MB limit, and backoff after failures. Known provider placeholder images are rejected using configured SHA-256 hashes; this cannot identify every future placeholder variant. The frontend skips unavailable cameras when another view is ready, polls the local cached state every 15 seconds, and downloads camera images only when their bytes change. Camera and API calls never block an HTTP request to the dashboard. Static file serving uses an explicit allowlist.

## Validation

```sh
python3 -m unittest discover -s tests -v
```

Permanent startup was verified in the Pi's current desktop session: the TV ran at 1920×1080 at 60 Hz, live frame counters advanced, and all eight camera images were available. Repeating the session hook preserved both existing processes; the backend and browser each restarted automatically after a controlled termination. Shell syntax, desktop-entry validation, and systemd unit checks passed. Startup after a reboot remains unverified until the user performs that test.

All 45 backend tests passed locally and on the Pi. Frontend syntax and a deterministic playback lifecycle check passed, including progress-gated Live status, startup/stall deadlines, bounded retries, cleanup, unsupported-browser fallback, and configuration changes. The actual TV showed a 720×404 live view, regional photo rotation, and all three readings. A deliberately unavailable playlist demonstrated photo fallback and automatic recovery without restarting Chromium.

Before adding another video stream or heavier content such as radar, review the measured memory headroom, source freshness, playback continuity, and recovery behavior.
