# Validated weather kiosk camera feeds

Validated from this Windows PC on 2026-10-01 around 15:18 PDT (22:18 UTC), then checked visually at approximately 15:27 PDT. These are public URLs published by the camera providers, without authentication or access-control workarounds.

## Still-image feeds for the first version

| Camera | Direct image URL | Source page | Recommended fetch interval | Attribution |
| --- | --- | --- | --- | --- |
| Portland — Fremont Bridge, top of arch | `https://tripcheck.com/roadcams/cams/I-405%20at%20Fremont%20Top_pid4795.jpg` | [ODOT camera report](https://tripcheck.com/DynamicReports/Report/Cameras) | 300 seconds | Camera courtesy of ODOT |
| Mount Hood — Timberline Lodge | `https://timberlinelodge.com/snowcameras/lodge.jpg` | [Timberline webcams](https://timberlinelodge.com/webcams/) | 120 seconds, with a cache-busting query parameter | Camera courtesy of Timberline Lodge |
| Mount Hood — Government Camp | `https://tripcheck.com/roadcams/cams/GovernmentCamp_pid624.jpg` | [ODOT camera report](https://tripcheck.com/DynamicReports/Report/Cameras) | 300 seconds | Camera courtesy of ODOT |
| Columbia Gorge — Multnomah Falls parking | `https://tripcheck.com/roadcams/cams/I-84%20at%20Multnomah%20Falls%20Parking_pid2732.JPG` | [ODOT camera report](https://tripcheck.com/DynamicReports/Report/Cameras) | 300 seconds | Camera courtesy of ODOT |

The initial four endpoints (including Cascade Locks) returned HTTP 200, `Content-Type: image/jpeg`, and JPEG signature bytes (`FF D8 FF E0`). Follow-up visual inspection established that **Cascade Locks was a provider-generated "This image is currently unavailable" placeholder despite its successful HTTP response**. An HTTP 200 or JPEG signature alone is insufficient evidence of a working camera.

Government Camp was visually verified directly from response pixels: an actual road intersection, cars, forest, and sky. Its image overlay reads `US26 at Government Camp`, `Updated: Oct 01 2026 3:27 PM`, elevation 3989, and temperature 67.3°F. This is an onscreen provider update timestamp; an independent physical camera capture time was not established. The Pi dashboard screenshot separately confirmed that Timberline, Fremont Bridge, and Multnomah Falls parking show actual scenes.

The following dates are HTTP file modification times, not independently verified camera capture times.

| Camera | Response size | HTTP Last-Modified at initial validation |
| --- | ---: | --- |
| Timberline Lodge | 240,689 bytes | 2026-10-01 22:17:46 UTC |
| Fremont Bridge | 23,050 bytes | 2026-10-01 22:15:28 UTC |
| Cascade Locks — unavailable placeholder, exclude | 12,176 bytes | 2026-10-01 22:13:26 UTC |
| Multnomah Falls parking | 24,823 bytes | 2026-10-01 22:15:56 UTC |
| Government Camp — visually verified replacement | 25,407 bytes | 2026-10-01 22:27:22 UTC |

The known Cascade Locks unavailable-placeholder SHA-256 is `b19c519126b1a8b5749cd2e0e857fc8e2c9671ef6072921024da2f3cc3305220`. This same hash was confirmed from the Pi's fetched response. Reject it both when restoring a cached image and when accepting a new fetch; keep the last real scene if available and show an unavailable state. Different placeholder versions may have different hashes, so this guard does not replace visual validation of newly added feeds.

Timberline's image response includes `Cache-Control: max-age=31536000`, a one-year browser cache lifetime. Its official webcam page appends `?nocache=<timestamp>`. Do the same per refresh cycle; otherwise a browser can keep showing an old image indefinitely. ODOT can also use a changing query parameter for robust browser refreshes.

[ODOT's camera FAQ](https://tripcheck.com/Pages/Frequently-Asked-Questions) explicitly permits businesses, citizens, and organizations to use its images and data with credit. Most cameras update every five minutes; rural cameras can take longer. The FAQ also warns that metro cameras can pan, tilt, and zoom, so the framing can change. ODOT images are road views, and the Multnomah view is the parking area rather than a scenic waterfall view.

Timberline exposes these images publicly on its official webcam page. An explicit redistribution permission was not verified; the proposed use is the user's private kiosk with a provider credit and source link.

## KATU live-video feasibility

The current [KATU camera page](https://katu.com/weather/cameras) publicly embeds this HLS feed under the heading **Downtown Portland, OR**:

`https://d237lhmlzpreh2.cloudfront.net/KATUB/KATUSkyCam/m3u8/KATUB-KATUSkyCam_live.m3u8`

Its provider embed URL is:

`https://sinclairstoryline.com/resources/embeds/jw8-embed.html?file=https://d237lhmlzpreh2.cloudfront.net/KATUB/KATUSkyCam/m3u8/KATUB-KATUSkyCam_live.m3u8?resize=true&amp;autostart=true`

The playlist returned HTTP 200 and valid HLS text (`#EXTM3U`), five approximately ten-second segments, and `#EXT-X-PROGRAM-DATE-TIME:2026-10-01T22:17:34.816385+00:00`. A listed segment returned HTTP 200 to a HEAD request, with a recent Last-Modified value. Both responses use the unusual MIME type `application/x-compressed-tar`; a browser player should be tested with the actual Pi before relying on direct playback.

The KATU page also embeds a City Liquidators view:

`https://d237lhmlzpreh2.cloudfront.net/KATUB/CityLiquidators/m3u8/city-liquidators_live.m3u8`

That playlist and a listed segment also returned HTTP 200. The tested City Liquidators segment was 2,194,712 bytes for about ten seconds, compared with 960,304 bytes for the Downtown Portland segment. These are brief response samples, not a sustained bitrate measurement.

**Big Pink is not identified by that name in the current KATU page source.** The Downtown Portland feed may be the desired view, but its building location has not been established. Do not label it Big Pink until that is confirmed. No documented reuse permission or long-term URL stability was verified. The initial dashboard used still images; the user subsequently approved adding the published Downtown Portland live feed, with Pi playback and resource validation.

### Approved live player: current source and pinned library

Revalidated on **2026-10-01 around 16:12 PDT (23:12 UTC)**. The current [KATU camera page](https://katu.com/weather/cameras) continues to embed the exact `KATUB-KATUSkyCam_live.m3u8` URL above under **Downtown Portland, OR**. The playlist returned HTTP 200, `Access-Control-Allow-Origin: *`, `EXT-X-MEDIA-SEQUENCE:10075393`, an 11-second target duration, and five segments of approximately ten seconds each. A preceding manifest-and-segment check at 16:02 PDT also confirmed HTTP 200 and wildcard CORS on the listed segment. The playlist sequence advanced between checks. The sampled URLs did not contain session signatures or expiring tokens; no token expiration or CORS obstruction was observed. This is an observed state, not a guarantee that the provider will retain the same URL indefinitely.

The published Sinclair provider iframe remains another playback option. Both the Downtown and City Liquidators player pages returned HTTP 200 on the 16:02 PDT check, loaded Bitmovin Player 8, and did not return `X-Frame-Options` or `Content-Security-Policy` headers. The legacy `jw8-embed.html` filename does not describe the currently loaded player library. Pi validation separately confirmed that the Downtown stream is **H.264 Constrained Baseline, 720×404, approximately 29.97 fps**, and successfully decoded a frame. The current media playlist itself does not declare codec or resolution metadata.

For the kiosk's own player, vendor the **light UMD build of hls.js 1.7.3**. At validation, [GitHub's latest stable release](https://github.com/video-dev/hls.js/releases/tag/v1.7.3) and [npm's latest package metadata](https://registry.npmjs.org/hls.js/latest) both selected **1.7.3**, published September 11, 2026, with `prerelease:false` in GitHub release metadata.

Pinned bundle:

`https://cdn.jsdelivr.net/npm/hls.js@1.7.3/dist/hls.light.min.js`

Verified download details:

```text
Size:   385716 bytes
SHA256: 0251332c00a216a35d7d6919044d60da82b78beb3bd50ac6c662ae74a2f5474b
SRI:    sha384-y8wQxRLtNclrHbMBLBLTEkgUrdFu6uWzZiobE1wBE09nt2wHIZlBPvPepdZU4+MM
```

The CDN bundle bytes were compared with `package/dist/hls.light.min.js` from the [official npm package tarball](https://registry.npmjs.org/hls.js/-/hls.js-1.7.3.tgz) and matched exactly. Before that comparison, the tarball's SHA-512 was verified against the npm metadata's `dist.integrity`:

```text
sha512-MsPlx6yVW4Qv4C7mEVou4/gk/5cN2dVxOTnrNjPSmyH2f0Ln+/UkG10Ax1PE6OvrmTVPKgQYozTtBaPOuCzq7A==
```

The [pinned official README](https://github.com/video-dev/hls.js/blob/v1.7.3/README.md) documents H.264 in MPEG-2 TS and live-playlist support, making the light build appropriate for the currently verified Downtown stream. The light build omits features such as alternate audio, subtitles, DRM, interstitials, and HEVC/AC-3 in MPEG-2 TS; those are not required by the checked stream. Its UMD bundle inlines the transmuxer Web Worker, so this setup does not require a separately hosted worker file.

The project uses **Apache-2.0**. Retain a copy of its [versioned LICENSE](https://raw.githubusercontent.com/video-dev/hls.js/v1.7.3/LICENSE) with the vendored bundle and record the pinned version and checksum. The integrity-verified npm tarball contained `package/LICENSE` and no separate top-level `NOTICE` file.

Use `Hls.isSupported()` before testing native HLS playback, following the official README's preferred setup. The README specifically notes that a nonempty `video.canPlayType('application/vnd.apple.mpegurl')` result in some Chromium releases does not ensure a particular HLS stream will play natively. Keep the video muted for kiosk autoplay, bound buffering/recovery, and verify actual advancing frames on the Pi. The direct HLS path avoids dependence on the provider iframe's full player UI while retaining a visible **Camera courtesy of KATU / Sinclair** credit and link to the camera page.

## Freshness and failure behavior

- Record successful fetch time separately from HTTP Last-Modified and the time content bytes last changed.
- Label times precisely: `Fetched`, `Source file updated`, and `Image unchanged`, as applicable. Successful fetching does not prove the camera has captured a new frame.
- Keep the last successful image on network errors; mark it stale when the fetch failure lasts more than 15 minutes for Timberline or 20 minutes for ODOT.
- Warn separately if bytes and the provider's Last-Modified value remain unchanged for an extended period. A naturally stationary scene can remain unchanged, so this is a freshness warning rather than proof of a failure.
- Apply finite request timeouts and stagger downloads. Avoid refreshing all cameras simultaneously.
- Reject known provider placeholder hashes even when the HTTP request and JPEG decode succeed.

## Initial cameras.json

[cameras.json](cameras.json) uses the app's configuration schema with Portland, Oregon, America/Los_Angeles time, and KPDX weather observations. The recommended active set after visual validation is Fremont Bridge, Timberline Lodge, Government Camp, and Multnomah Falls parking. Replace the Cascade Locks entry with Government Camp and add the known invalid image hash. Timberline refreshes every 120 seconds; ODOT feeds every 300 seconds. Cache busting should remain enabled for all four.

A repeat probe at 2026-10-01 22:20:32 UTC confirmed both Timberline and Fremont Bridge had changed image bytes and newer Last-Modified values. Cascade Locks was unchanged since the first probe, with Last-Modified 22:13:26 UTC. Visual inspection later confirmed the unchanged content was an unavailable placeholder, and it was removed from the recommended active feed set.

## Pearl District and downtown additions

All URLs below were extracted from the official [TripCheck camera report](https://tripcheck.com/DynamicReports/Report/Cameras), fetched, decoded, and visually inspected on 2026-10-01 around 15:45–15:47 PDT. All four showed real scenes with current onscreen update times. These are **PBOT** cameras distributed through TripCheck; their provider footer says "Camera courtesy of PBOT." Use visible attribution such as **Camera courtesy of PBOT / TripCheck**, especially when stripping the embedded white information bands.

| Suggested ID | Camera | Exact image URL | Weather usefulness | HTTP Last-Modified during inspection |
| --- | --- | --- | --- | --- |
| `pearl-broadway-lovejoy` | NW Broadway at Lovejoy | `https://tripcheck.com/roadcams/cams/NW%20Broadway%20at%20Lovejoy_pid5355.jpg` | Broadway Bridge, buildings, roadway, and some sky; strongest new broad view | 2026-10-01 22:44:54 UTC |
| `pearl-glisan-16th` | NW Glisan at 16th | `https://tripcheck.com/roadcams/cams/NW%20Glisan%20at%2016th_pid5361.jpg` | Pearl-area streets, trees, buildings, and some sky | 2026-10-01 22:47:17 UTC |
| `pearl-couch-15th` | NW Couch at 15th | `https://tripcheck.com/roadcams/cams/NW%20Couch%20at%2015th_pid4852.jpg` | Pearl/I-405 scene with little sky; useful for wet pavement and visibility | 2026-10-01 22:45:27 UTC |
| `downtown-burnside-15th` | W Burnside at 15th | `https://tripcheck.com/roadcams/cams/W%20Burnside%20at%2015th_pid4854.jpg` | Downtown street immediately south of the Pearl area; little sky, trees and street conditions | 2026-10-01 22:46:53 UTC |

For all four: source page `https://tripcheck.com/DynamicReports/Report/Cameras`, refresh every **300 seconds**, cache bust enabled, attribution **Camera courtesy of PBOT / TripCheck**. The existing Fremont Bridge view provides a wider skyline than most of these intersection cameras. These views can pan or change framing, and none should be described as a camera at a specific installation site.

### Validated scene crop

Each new PBOT image was **328×334 pixels**. The actual photo occupies the Pillow box **`(4, 34, 324, 274)`**, which produces a **320×240** scene. Pillow's right and lower coordinates are exclusive. The header occupies rows 0–33, the white information strip starts at row 274, and the black PBOT credit panel occupies approximately rows 295–330. A simple `(4,34,324,274)` crop removes those panels while preserving the entire useful scene. Preserve privacy masks and pixelated areas that are already inside the provider's photo.

The visually checked ODOT I-405 Everett and SW Alder images were **328×295**, with the same **`(4, 34, 324, 274)`** scene crop. These specific validated dimensions are not a universal promise for every camera; only use this crop when the configured provider/frame matches the checked layout.

Other inspected candidates:

- **I-405 at Everett**: real current scene, primarily freeway and very little sky. URL `https://tripcheck.com/roadcams/cams/i405everett_pid545.jpg`.
- **N Broadway at Larrabee**: real current street scene east of the bridge; less useful than Lovejoy for the Pearl. URL `https://tripcheck.com/roadcams/cams/N%20Broadway%20at%20Larrabee%20CAM231_pid5286.jpg`.
- **W Burnside at 2nd**: real scene but a hazy/glare-affected lens at inspection. URL `https://tripcheck.com/roadcams/cams/W%20Burnside%20at%202nd_pid3718.JPG`.
- **I-405 at SW Alder**: real scene under an overpass, essentially no sky. URL `https://tripcheck.com/roadcams/cams/I-405%20at%20SW%20Alder%20NB_pid4797.jpg`.
- **NW Naito at Davis**: unavailable placeholder. URL `https://tripcheck.com/roadcams/cams/NW%20Naito%20at%20Davis_pid5363.jpg`. Its response returned HTTP 200 and Last-Modified `2026-10-01 22:43:26 UTC`, while the embedded overlay was dated September 29; this demonstrates why a current HTTP modification time alone does not prove a real, current scene. Add its unavailable-placeholder SHA-256 **`042d25dcc5fe24d8de9ae6e65e0124ed941dec9b9e051edb1b38342acf255b3c`** to the rejection list.

## Sky report and generated weather backgrounds

The upper-left **Sky Near PDX** heading and full-screen illustrative background use an independent PDX airport sky report from `https://api.weather.gov/stations/KPDX/observations/latest`, with `https://tgftp.nws.noaa.gov/data/observations/metar/decoded/KPDX.TXT` as backup when the API lacks a usable description or is over two hours old. A bounded worker checks every five minutes, participates in Refresh, and saves `cache/conditions.json`. It accepts a sky description even when temperature, humidity, or wind measurements are absent. Its station, source, and observation timestamp stay separate from the Fremont Bridge measurement report.

On November 12, 2026, a disposable-cache probe retrieved **Cloudy** from NWS/KPDX, observed at **6:53 PM PST**, checked at about **7:22 PM PST**. The measurement observation remained untouched. Reports with invalid/future timestamps or missing descriptions are rejected. Source errors, delayed polling, and observations over two hours old produce a neutral header. The displayed time is the source observation time, not a claim that the scene was photographed then.

The eight condition families have day and night artwork for each of four seasons. The kiosk selects an image from locally stored single-frame 1920×1080 WebPs in `web/weather-backgrounds/`, using the reported condition, Portland's local date, and the solar calculation. The artwork is labeled **Illustration**, and the reported condition and its timestamp remain visible in the heading. Only the selected asset is loaded. Dark overlays support text contrast while camera panels remain opaque. Exact prompts and provenance are recorded in [docs/seasonal-clear-art.md](docs/seasonal-clear-art.md), [docs/seasonal-weather-art.md](docs/seasonal-weather-art.md), and [docs/seasonal-haze-art.md](docs/seasonal-haze-art.md).

## Outdoor weather near the Pearl District

The initial October 1 lookup used an approximate Pearl District point of **45.529, -122.682** for NOAA/NWS station discovery. The October 28 Fremont Bridge selection below supersedes this initial airport-only choice.

- [NWS point metadata](https://api.weather.gov/points/45.529,-122.682) returns grid **PQR/113,104**.
- [Stations listed for that grid](https://api.weather.gov/gridpoints/PQR/113,104/stations) list **KPDX — Portland International Airport** at **45.59578, -122.60917**, approximately **9.35 km / 5.8 miles** from the chosen Pearl point.
- Next is **KVUO — Pearson Airfield**, at **45.62103, -122.65419**, approximately **10.46 km / 6.5 miles** away. Hillsboro and Troutdale are about 21.4 km away.

KPDX is the closest **verified station in this NWS grid's returned station list**, which does not establish that no closer private or mesonet station exists. Its observations are genuine outdoor airport measurements, but **they are not measurements in the Pearl District**. Keep the source visibly labeled **Portland International Airport · KPDX**, rather than "Pearl District current conditions."

The [NWS Portland observation page](https://www.weather.gov/pqr/observations) provides airport observations and other regional networks. NOAA also publishes a [current public MADIS station registry](https://madis-data.ncep.noaa.gov/madisPublic1/data/stations/public_stntbl.csv), which includes private/community stations; registry inclusion alone does not establish current reporting, complete humidity/dew point data, or adequate sensor siting. No closer station with a verified current, complete temperature/humidity/dew point feed and verified siting was established in this pass.

A genuinely local outdoor temperature/humidity sensor, properly shielded from sunlight and kept away from building exhaust and hot walls, is the strongest way to measure conditions at the installation site. A temperature/RH sensor supports a calculated dew point. [NWS CWOP guidance](https://www.weather.gov/fgz/cwop) explicitly requires properly sited stations for accurate readings. Until a local station is selected and verified, use the clearly labeled airport observation, or separately label a neighborhood-grid forecast/model as an **estimate**; a local forecast is not a local sensor observation.

Production access to commercial/mesonet APIs should use the user's own service account/token and obey that provider's access terms. A neighborhood lookup using the token publicly embedded in NOAA's observation page returned `403 Invalid request per token rules`; that token was not saved, deployed, or used to bypass the restriction.

### Observation-feed delay and fallback — October 22, 2026

At approximately 16:45 PDT, the running kiosk and a separate PC both received a successful response from the [NWS latest KPDX observation endpoint](https://api.weather.gov/stations/KPDX/observations/latest) with an observation timestamp of **06:15 PDT**: 45°F, 100% relative humidity, and a 45°F dew point. The station observation collection and `require_qc=false` also returned that old reading. The kiosk's download timestamp was current, and all eight camera sources were updating. This was a delayed observation feed after hotspot connectivity had recovered.

The independent [NWS decoded KPDX METAR](https://tgftp.nws.noaa.gov/data/observations/metar/decoded/KPDX.TXT) returned an observation from **16:21 PDT**: 60.1°F, 66% relative humidity, and a 48.9°F dew point. The [Aviation Weather Center API](https://aviationweather.gov/data/api/) independently returned the same report time and temperature/dew point. These are observations from the same airport, not a neighborhood forecast.

The backend now requests the decoded METAR when the main API fails, has an invalid timestamp, or returns an observation over 2 hours old. It validates the station, UTC observation time, and all three required readings. It selects the newer valid observation, prevents regression behind the cached observation, and keeps the existing stale-data indicator if neither source is current. The UI displays **PDX airport · NWS METAR** while using the fallback. No additional Python dependencies or browser connections are needed.

Later that evening, at approximately 18:19 PDT, the main API returned a recent **17:50 PDT** report with temperature **61°F** but null humidity and dew point. This exposed a gap in the initial fallback: a recent timestamp did not imply complete measurements. The independent decoded METAR provided all three measurements at **17:53 PDT**: **60.1°F**, **47% relative humidity**, and **39.9°F dew point**.

The fallback now also runs when any required measurement is missing. Selection prefers a complete report within the existing 2-hour freshness limit over a newer incomplete report, while retaining the report's original timestamp and source. A recent complete cache can survive a failed fallback; an old complete report cannot hide a fresh partial report. If readings remain missing, the frontend displays an amber **Partial data** status. Backend regression coverage includes newer incomplete cache entries, older complete fallback reports, fallback failure, and stale complete reports; frontend tests cover partial, delayed, zero-valued, and offline readings.

### Fremont Bridge primary, PDX fallback — October 28, 2026

NOAA's public station metadata identifies **ODT10 — I405 SB at Fremont Bridge (West end) MP3.14** at **45.53685, -122.68444**, closer to the Pearl District than KPDX.

ODOT's [public RWIS map layer](https://tripcheck.com/Scripts/map/data/RWIS.js) confirms the exact same station as `station-code: 2RW005`, `roadWeatherReportID: 161`, `locationName: I-405 MP 3.14 SB Fremont Bridge West`, and `tripcheckName: I-5 at Portland - Fremont Bridge`. Its location matches ODT10. The [Portland station report](https://tripcheck.com/DynamicReports/Report/WeatherStations/16) shows the measurements for the public. A direct feed probe returned an active report dated **October 28, 13:45 PDT**, with **52.3°F air temperature, 83% relative humidity, and a 47.3°F dew point**. `roadTemp` is a separate field and is not used. NWS also exposes ODT10 observations, but that copy was almost 2 hours behind when checked; the kiosk uses ODOT directly.

The `.js` URL serves a public plain-JSON Esri feature set with measurements in `features[].attributes`; it requires no account or embedded API token. The supported [TripCheck API](https://tripcheck.com/Pages/API) separately offers RWIS inventory and 5-minute status feeds with user API-key registration. This implementation uses the map's public feed, validates the known station identity, location, units, completeness, activity, and time, and fails over if its schema changes.

ODOT timestamps contain local Pacific time without an offset. `zoneinfo` converts them to UTC using system timezone data (or Python `tzdata` on Windows). Impossible spring times, ambiguous repeated fall times, and future reports are rejected rather than treated as fresh. ODOT data older than 30 minutes triggers fallback to KPDX's existing NWS/API-to-METAR chain. Recovery returns to ODOT even if the cached airport observation is newer. All readings retain the selected report's station and timestamp, and fallback is explicitly labeled. NWS alerts continue using the existing Pearl-area point.
