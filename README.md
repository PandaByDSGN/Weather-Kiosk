# Portland Weather Kiosk

A lightweight, always-on weather and camera dashboard designed for a Raspberry Pi 4 (1 GB) and a fullscreen display. See Portland's streets, nearby mountain conditions, local outdoor measurements and weather alerts at a glance, without juggling tabs.

![Current Weather Kiosk interface with a winter rain illustration, Timberline Lodge, Portland cameras, and hourly weather trends](docs/images/weather-kiosk.png)

*Current interface rendered December 31, 2026, in photo-only mode with archived public camera frames and example weather readings. Camera imagery courtesy of Timberline Lodge, PBOT / TripCheck, and ODOT.*

## Features at a glance

- **Portland and Mount Hood:** one optional muted KATU / Sinclair downtown live stream, plus eight rotating regional camera feeds with photo-only fallback. [See an actual live-mode capture from November 21](docs/images/weather-kiosk-live.png).
- **Local weather:** Fremont Bridge ODOT observations with PDX airport NWS / METAR fallback; air temperature, humidity, dew point, wind, hourly changes and 24-hour high/low.
- **Weather-aware design:** 64 seasonal day/night illustrations, Portland sunrise and sunset, and clearly labeled NWS sky reports. Illustrations are not live camera images.
- **Save and revisit:** capture a camera frame, browse saved photos and manage the bounded local gallery.
- **Built for unattended displays:** cached data, transparent freshness indicators, one-click refresh, automatic reconnects, diagnostics and a Raspberry Pi watchdog.
- **Small footprint:** Python backend, native browser JavaScript, one video decoder and locally stored artwork. No account or AI service needed for the dashboard.

## Reading the display

- **Hourly trends** appear below air temperature, humidity and dew point. Each compares the current observation with the closest reading from the same station 45–75 minutes earlier. Humidity changes use percentage points (pp). Missing, delayed or incomparable readings have no arrow.
- **24h high and low** cover the available air temperatures from the displayed station in the last 24 hours. They appear after two observations and build up over the first day. **Spread** is air temperature minus dew point. History in `cache/weather-history.json` is bounded to 1,440 reports per station, deduplicated by observation time.
- **Sunrise and sunset** are approximate Portland local times calculated with the same solar model as the illustration.
- **Camera selector** chooses which regional photo appears first and restarts the 45-second rotation interval. Pause to keep that selection. The single downtown stream stays in place.
- **Details** next to an active alert opens the NWS descriptions and end times. The footer still shows every active headline. A failed check immediately marks alert status uncertain.
- **System** or **D** opens diagnostics. Press **D** or **Escape** to close. See memory, CPU temperature, power and cooling flags, uptime, video frame rate for the viewing browser, snapshot capacity and report ages. Camera ages reflect changes to the displayed scene. The optional night setting adds a visual shade from 10 PM to 6 AM Portland time on this browser. It defaults to off and leaves the TV settings alone.
- **Gallery** includes a space meter for the 512 MiB archive. **Refresh** or **R** retries data sources.

The diagnostics panel checks DNS for `api.weather.gov` and attempts a connection to port 443 on that provider. Results are shared for a minute. This identifies a resolution failure separately from an unreachable NWS endpoint. Other providers can still work. Normal polling, startup and the watchdog do not depend on the diagnostic network check.

## Current sources

- Downtown Portland: Sinclair/KATU H.264 live stream in the large panel; one decoder runs continuously while the smaller photos rotate.
- Fremont Bridge, Government Camp, and Multnomah Falls parking: ODOT, refreshed every 5 minutes.
- Broadway/Lovejoy, Glisan/16th, Couch/15th, and Burnside/15th: PBOT via TripCheck, refreshed every 5 minutes; downtown and Pearl views appear first in the rotation.
- Timberline Lodge: refreshed every 2 minutes.
- Conditions: ODOT Fremont Bridge West, checked every 5 minutes. If its report fails validation or is over 30 minutes old, conditions fall back to PDX airport via NWS, retaining the separate decoded METAR backup.
- Alerts: National Weather Service, checked every 5 minutes. Every active advisory appears in the footer, ordered by severity; full headlines wrap as needed.

See [FEEDS.md](FEEDS.md) for source validation and the pinned HLS player provenance. Fremont Bridge West is closer to the Pearl District than PDX. The source reads **Fremont Bridge · ODOT**, or **PDX airport · NWS** / **NWS METAR** with an amber fallback status. These are nearby outdoor measurements; no onsite sensor is connected to this installation. Alerts are requested for a representative Pearl District point (45.529, -122.682).

### Weather background and heading

The upper-left heading reads **Sky Near PDX · Illustration**, followed by the reported condition, source, and observation time. A generated photo fills the background behind the existing camera layout, replacing the green canvas and original Portland title. Eight scenes cover clear, partly cloudy, cloudy, rain, snow or wintry precipitation, fog, haze, and thunderstorms. The scenes use distinct colors and visible weather cues across the exposed top and bottom of the screen. Portland's approximate solar position chooses the lighting, including seasonal sunrise and sunset changes; no animation or additional video decoder runs.

Fremont Bridge does not report sky conditions. An independent five-minute worker checks the PDX NWS observation, with decoded METAR backup, and stores it separately in `cache/conditions.json`. Its report never replaces or combines with Fremont Bridge measurements. Reports without a sky description, over two hours old, or delayed by source or connection errors show a neutral header. An unsupported reported condition keeps its text without inventing a matching picture. Refresh retries this source along with the existing feeds.

Each weather condition has a day and night image for all four seasons, for 64 backgrounds in total. The kiosk uses Portland's local date and switches to spring on March 1, summer on June 1, fall on September 1, and winter on December 1. The sunrise and sunset calculation selects the lighting.

The static 1920×1080 WebP images live in [web/weather-backgrounds](web/weather-backgrounds/). The kiosk requests only the active scene, and repeated polls keep the same image. Dark gradients protect heading and clock contrast, and a translucent dark measurement strip keeps readings legible. Camera images remain opaque and their panels retain their existing sizes. The background uses no blur effects, animated layers, or preloading of other scenes. No image-generation service is contacted by the kiosk. Artwork prompts and provenance are in [docs/seasonal-clear-art.md](docs/seasonal-clear-art.md) and [docs/seasonal-weather-art.md](docs/seasonal-weather-art.md), with earlier artwork documented in [docs/weather-background-art.md](docs/weather-background-art.md) and [docs/weather-scene-art.md](docs/weather-scene-art.md). The heading also remains visible on narrow screens. The solar approximation follows [NOAA's solar-position equations](https://gml.noaa.gov/grad/solcalc/solareqns.PDF).

Interface labels, borders, and controls use cool white and blue-gray so they fit every weather background. The live badge has white text and a static red dot; amber still identifies delayed sources and advisories, with the existing critical-alert color retained.

See [seasonal haze artwork](docs/seasonal-haze-art.md) for its prompts and image provenance.

### Save a camera snapshot

Select the camera icon on any view to save the frame shown when you clicked. This works for the live downtown stream and the rotating camera photos. Each JPEG is saved in the Pi's `snapshots/` directory with the camera ID and capture time in its filename. You can also download the photo from the save confirmation on the camera card.

Select **Gallery** to browse saved photos, newest first. Its storage meter turns amber at 90% usage. Open any thumbnail to see the photo at full size or download the original JPEG.

On the installed Pi, the archive is `/home/weather-kiosk/weather-kiosk/snapshots`. The kiosk keeps saved photos across restarts and caps the archive at 512 MiB. If it fills up, move photos out of that directory to free space.

## Run manually

Python 3.10 or newer, Pillow, and timezone data are needed. Pillow and system timezone data were already installed on this Pi. On another machine, install `requirements.txt` first; it includes the Python `tzdata` package for Windows timezone support. The HTTP server, weather API, and frontend otherwise use built-in libraries.

For development on a machine without an existing kiosk server:

```sh
python3 -m pip install -r requirements.txt
python3 server.py
```

Open `http://127.0.0.1:8765`. For a LAN preview, run `python3 server.py --host 0.0.0.0`. On the configured Pi, stop the permanent services with `scripts/stop-kiosk.sh` before starting another server on this port. The server exposes the dashboard, its images, health data, and a limited source-refresh action. Camera choices and refresh intervals are in `cameras.json`.

### Refresh after an outage

Click **Refresh** in the bottom-right corner or press **R** on the connected keyboard. This immediately retries all camera photos, weather, and alerts while the live camera keeps playing. The button shows progress, then reports whether sources are current or still unavailable. Saved images and readings remain visible during the attempt. A 30-second cooldown prevents repeated clicks from flooding providers. **F5** reloads the page; **Refresh** also asks the server to retry external sources.

Network failures, including DNS failures, retry after a 60-second wait following each failed attempt. When Chromium reports the browser has reconnected, the dashboard also requests an immediate retry if data is stale or missing. Provider HTTP errors and rejected images retain their longer backoff. The button cannot restore Internet access by itself; a failed attempt leaves the delay indicators visible and automatic retries continue.

On the Raspberry Pi, the hotspot connection has saved DNS servers `1.1.1.1` and `8.8.8.8`, while still accepting DNS supplied by DHCP. These settings persist across reconnects. They were added November 5, 2026, after the Pi reconnected with a working Internet route but no DNS servers, leaving every feed unable to resolve its website. Reapplying the connection's DNS settings restored lookups without disconnecting Wi-Fi; the kiosk's Refresh button then updated all eight photos, weather, and alerts. Previous network settings are saved under `.kiosk/network-before-dns-20261105-xv_nw7ep/`.

## Permanent Raspberry Pi startup

The files are deployed to `/home/weather-kiosk/weather-kiosk`. Install or reinstall startup as the `weather-kiosk` user:

```sh
cd ~/weather-kiosk
/bin/sh scripts/install-autostart.sh
```

The installer backs up replaced files, installs `weather-dashboard.service` and `weather-browser.service` under `~/.config/systemd/user/`, and enables the dashboard at the user manager's `default.target`. It creates `~/.config/autostart/weather-kiosk.desktop` so the desktop session calls `scripts/session-start.sh`, imports its Wayland environment, and starts the browser service. The existing LightDM autologin supplies the `weather-kiosk` desktop session; the system labwc startup file is retained.

The browser wrapper `scripts/start-browser.sh` waits for the Wayland socket and dashboard health endpoint, selects supported 1080p60 output on HDMI-A-1, and runs Chromium fullscreen with a dedicated `~/weather-kiosk/.kiosk/chromium-profile`. The installer also manages `~/.config/kanshi/config` for that display mode and preserves the previous config. The backend and browser services restart after crashes. The page recovers the video player and switches to photos during outages. The session starts `weather-watchdog.timer`, which runs a short-lived check about once per minute. It verifies local HTTP health and the browser clock through the existing local Chromium probe. Three consecutive failures can restart the affected active service. The cooldown is ten minutes per service, with a maximum of two attempts until three checks succeed. A prolonged Chromium probe failure can trigger recovery even if playback is healthy. Provider outages alone never trigger a service restart. Installation starts both services in the current desktop session without rebooting.

Completed trial logs are preserved. Permanent startup launches the dashboard and browser; the 24-hour measurement process is run separately when requested.

The dedicated kiosk profile uses Chromium's `--password-store=basic` option to avoid a desktop keyring password prompt during automatic login. Existing desktop keyrings remain intact. This profile is for the public weather dashboard; passwords saved in it would not have keyring protection.

Useful checks from the Pi's terminal or SSH session:

```sh
systemctl --user status weather-dashboard.service weather-browser.service weather-watchdog.timer
curl --fail http://127.0.0.1:8765/api/health
journalctl --user -u weather-dashboard.service -u weather-browser.service -n 50
python3 scripts/browser_state.py
```

Chromium's diagnostic port remains bound to `127.0.0.1:9222`. Dashboard access from this PC is `http://<kiosk-lan-address>:8765` while the Pi retains that address and the PC is on the same LAN. Use the new address if the network changes it.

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
systemctl --user stop weather-watchdog.timer weather-watchdog.service
systemctl --user disable --now weather-dashboard.service
systemctl --user stop weather-browser.service
```

These manual commands leave the kanshi display config in place; use `disable-autostart.sh` when its backed-up display configuration should also be restored. Stopping or disabling startup preserves the application, cached images, and trial logs.

### Reboot verification

The installer can verify the current session immediately. Automatic startup after a reboot requires a separate check when you reboot the Pi:

1. Confirm the existing desktop autologin completes and the TV returns to the fullscreen kiosk at 1080p60.
2. Run the service and health checks above. Both permanent services and the watchdog timer should be active.
3. Confirm the live label appears after playback advances, regional photos rotate, and temperature, humidity, and dew point remain visible. A provider outage should show photo fallback and retry status.
4. Confirm `weather-monitor-trial.service` has not started; permanent boot should not run another 24-hour measurement.

After any startup changes, verify reboot recovery separately from a running-session trial.

## Completed 24-hour trial — October 2, 2026

The live-video trial finished with 1,430 checks, no dashboard failures, no samples with Chromium missing, and no service restarts. Weather and alerts remained fresh. In 1,411 checks, presented-frame counters explicitly advanced; no comparable frame-progress checks showed nonprogress.

Timberline accounted for all 34 camera-source warning samples, including three stale samples; its last good image remained available. Eight browser diagnostic samples timed out and leave playback unknown at those moments. One successful probe observed reconnecting with photo fallback, followed by healthy playback at the next check. Two automatic player resets occurred across the run. These are sampled observations, not exact outage durations or a claim of uninterrupted playback.

Minimum available system RAM was 97.2 MiB. Peak logical zram swap use was about 905 MiB; the reported historical peak physical zram storage was about 184 MiB. Logical swap size is distinct from the RAM actually used to store compressed pages. Memory repeatedly grew and recovered following player resets, so headroom on this 1 GB Pi remains a constraint. Maximum temperature was 66.705°C, throttling was `0x0` at every check, and no kernel memory events occurred within the trial.

`logs/trial-summary.json` is the completed summary, and `logs/trial.jsonl` contains the sampled evidence. The October 1 deployment preflight is retained as `logs/trial-summary-sinclair-preflight.json`; the earlier photo-only summary is `logs/trial-summary-before-sinclair.json`.

## Optional diagnostic trial

Run `/bin/sh scripts/start-trial.sh --monitor-only` from `~/weather-kiosk` to measure the installed kiosk for 24 hours without changing the screen or the browser profile. View the running summary in `logs/trial-summary.json` and samples in `logs/trial.jsonl`. Previous logs move into a dated `logs/trial-<UTC>/` directory. The transient monitor exits after 24 hours. To end it early use `/bin/sh scripts/stop-trial.sh`.

The original `scripts/start-trial.sh` and `scripts/stop-trial.sh` remain available for a separate 24-hour diagnostic run. They use transient user services named `weather-dashboard-trial`, `weather-browser-trial`, and `weather-monitor-trial`, with a separate `.trial/chromium-profile` and saved display mode under `.trial/`.

Stop installed services before running a separate trial with its own profile.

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

The monitor samples available RAM, logical swap, temperature, server health, source warnings, and browser playback about once per minute. Samples target a fixed one-minute cadence. Interruptions between checks can be missed. The summary separates probe failures, source warnings, page reloads and confirmed frame stalls. A standard-library probe reads actual video state and frame counters through loopback CDP; failed probes are diagnostic gaps, and process presence alone does not establish playback. A visual check remains useful. The image cache retains the latest successful image for each source.

## Freshness and outages

The downtown view is labeled Live only when playback advances and, where available, the browser reports new presented frames. Startup failure or a stall longer than 15 seconds switches the large panel to rotating photos and reconnects with a capped delay. The smaller panels rotate through usable camera photos. The kiosk skips confirmed blank or unavailable feeds, keeps checking them, and returns them to the rotation when a usable photo arrives. When there are too few usable photos to fill the wall, the empty panels show weather artwork and a camera status message. The video element persists through photo rotations and polling, and the old player is destroyed before retrying. One minute of stable playback resets the retry backoff. No live source freshness claim comes from the Python API; the browser measures playback. A moving stream is not proof that the provider's camera scene is current.

HLS.js 1.7.3 light is vendored under `web/vendor/`, with its Apache-2.0 license. Only that exact JS asset is publicly served. The content policy allows video requests to the verified Sinclair CloudFront host and local blob media buffers; scripts are local, workers are disabled, and no third-party iframe runs. The optional `live_camera` setting in `cameras.json` can be set to null to return to the photo-only layout.

The browser retains the last good image if a refresh fails. “Checked” means the source returned image data, not that the camera captured a new frame. The displayed photo has a separate change timestamp so a changing provider label cannot reset a frozen scene. Identical raw bytes reuse the processed photo and skip the image write. An unchanged photo can still be a valid view. Missing or stale weather/alert data is visibly distinguished from current data and from no active alerts. Expired or ended alerts are removed even while offline.

Weather freshness uses the observation timestamp as well as the download time. The ODOT source is the public TripCheck RWIS map feed at `https://tripcheck.com/Scripts/map/data/RWIS.js`. The backend validates Fremont Bridge station `2RW005`, report `161`, its active status, location, Fahrenheit air temperature, humidity, dew point, and Pacific observation timestamp. Road surface temperature is never used for air temperature. Missing, malformed, inactive, future, ambiguous daylight-saving, or over-30-minute reports trigger PDX fallback. A valid primary report takes precedence as soon as Fremont Bridge recovers. Set `weather_primary_source` to `nws` in `cameras.json` to use only the airport sources; `weather_station` and `weather_station_label` identify the NWS fallback station.

The PDX fallback first requests the NWS observation API, then the airport's separate decoded METAR feed if that response fails, omits a required reading, or is over 2 hours old. It shows **NWS METAR** when using that feed. A complete airport report within 2 hours is preferred over a newer incomplete airport report. All three measurements, wind, observation time, and source stay together; values from different stations are never mixed. A stale or incomplete airport backup cannot evict a recent complete bridge report. If every source fails, saved readings remain with a delay indicator. Missing values stay as `--` with an amber **Partial data** status. PDX fallback is visibly labeled, and the refresh status reports that Fremont Bridge is being retried. METAR reports usually arrive hourly, with additional reports when conditions change; polling every 5 minutes does not mean a new airport observation every 5 minutes. ODOT does not supply sky conditions, so its description is **Local observations**.

ODOT/PBOT images have fixed white metadata strips around the photograph. The server preserves the raw provider image and metadata in its cache, extracts the actual 320×240 scene for display, and uses a separate hash for the displayed JPEG. Original capture timestamps remain available in the raw cache/source image. Camera scene masks are preserved. A provider image size change causes a warning and retains the last good image until the crop configuration is reviewed. The UI uses filling photos and overlay captions, with provider attribution and Checked status retained outside the removed strips.

Source requests have a 20-second timeout, an 8 MB limit, and backoff after failures. Network failures retry after 60 seconds; provider failures back off up to 30 minutes. Manual refresh wakes the existing source workers immediately, coalesces repeated requests, and reports completion after every source has attempted its refresh, including failures. The refresh endpoint accepts an empty same-origin POST with a dashboard-specific header and enforces a 30-second global cooldown. Known provider placeholder images are rejected using configured SHA-256 hashes; this cannot identify every future placeholder variant. The frontend skips unavailable cameras when another view is ready, polls the local cached state every 15 seconds (every second during a manual refresh), and downloads camera images only when their bytes change. Camera and API calls never block an HTTP request to the dashboard. Static file serving uses an explicit allowlist.

## Source layout

`server.py` coordinates the worker threads, refresh requests and allowlisted HTTP routes. `feeds.py` owns shared transport and timestamps, `camera_feeds.py` handles photo validation and cropping, `snapshots.py` manages the archive, and `diagnostics.py` collects optional system data. `weather.py` selects observations, maintains the station histories and processes alerts. It uses `odot_weather.py` for Fremont Bridge. Sky and measurement workers can share a simultaneous or very recent airport download while parsing their fields independently.

The browser loads native JavaScript modules from `web/app.js`. Deploy all runtime Python modules, the entire `web/` directory, `cameras.json`, `scripts/` and `deploy/` together. Keep local caches, saved photographs, profiles and trial logs in place.

## Validation

```sh
python3 -m unittest discover -s tests -v
```

The optional frontend tests require Node.js on the development machine: `node --test tests/test_weather_ui.js tests/test_refresh_ui.js tests/test_header_weather.js tests/test_snapshots_ui.js tests/test_gallery_ui.js tests/test_camera_rotation_ui.js tests/test_insights.js`. Optional browser tests in `node tests/browser_smoke.cjs` use Playwright and Chromium with simulated feeds at four viewport sizes. Use `KIOSK_BROWSER` to select a local Chrome executable. Node.js and Playwright are only used for development.

October 28 Fremont Bridge source switch: all 89 backend tests passed locally and on the Pi, and all 21 display tests passed locally. A disposable-cache live probe used ODOT, fetched real PDX data during a deliberately simulated ODOT outage, and returned to ODOT after recovery. The deployed kiosk showed **Fremont Bridge · ODOT**, with 52°F air temperature, 82% humidity, and a 47°F dew point from the 13:55 PDT report. All eight photos and alerts were fresh, live video was playing, and the source label fit the screen. Source files, configuration, tests, and the previous weather cache were preserved under `.kiosk/weather-before-odot-20261028-XIN3Kd/` before deployment.

October 28 hotspot recovery: the Pi's logs showed repeated DNS failures while Wi-Fi remained associated, and the existing provider retry delay had reached 30 minutes. DNS resolution and direct photo/NWS requests succeeded after the hotspot recovered. The update adds the Refresh button and R shortcut, bypasses sleeping workers safely, and limits network-error retry waits to 60 seconds. All 66 backend tests passed locally and on the Pi; all 14 frontend tests passed locally. The actual kiosk button and shortcut each retried all sources successfully, all eight photos and weather/alerts were fresh, and the live stream's player identity and frame progress were preserved across each manual refresh. The button fit the 1920×1080 screen without horizontal overflow. Prior source files are preserved under `.kiosk/weather-before-refresh-fix-20261028-tqf3sN/`.

October 22 observation-feed recovery: all 53 backend tests passed on both the PC and the Pi. A disposable-cache live probe and the deployed dashboard selected the newer NWS METAR observation. The kiosk browser showed 60°F, 66% humidity, and a 49°F dew point while live playback was advancing, all eight cameras were fresh, and alerts were fresh. The previous server, tests, and feed documentation were backed up under `.kiosk/weather-before-feed-fix-20261022-dVAWDx/` before deployment.

The subsequent incomplete-reading fix passed all 58 backend tests locally and on the Pi, plus 5 frontend rendering tests locally. The deployed dashboard restored 60°F, 47% humidity, and a 40°F dew point from the 17:53 PDT METAR report. Source, display script, tests, and documentation were backed up under `.kiosk/weather-before-partial-fix-20261022-RsWIDD/` before this update.

Permanent startup was verified in the Pi's current desktop session: the TV ran at 1920×1080 at 60 Hz, live frame counters advanced, and all eight camera images were available. Repeating the session hook preserved both existing processes; the backend and browser each restarted automatically after a controlled termination. Shell syntax, desktop-entry validation, and systemd unit checks passed. Startup after a reboot remains unverified until the user performs that test.

All 45 backend tests passed locally and on the Pi. Frontend syntax and a deterministic playback lifecycle check passed, including progress-gated Live status, startup/stall deadlines, bounded retries, cleanup, unsupported-browser fallback, and configuration changes. The actual TV showed a 720×404 live view, regional photo rotation, and all three readings. A deliberately unavailable playlist demonstrated photo fallback and automatic recovery without restarting Chromium.

Before adding another video stream or heavier content such as radar, review the measured memory headroom, source freshness, playback continuity, and recovery behavior.
