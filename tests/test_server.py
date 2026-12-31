import hashlib
import io
import json
from unittest.mock import patch
from PIL import Image
import server
import feeds
from kiosk_fixtures import (camera_with_metadata, scene_crop, HTTPTestCase, PNG, PLACEHOLDER_PNG)


class HTTPTests(HTTPTestCase):
    def test_only_explicit_web_assets_are_served(self):
        for path in ("/", "/index.html", "/styles.css", "/app.js"):
            with self.subTest(path=path):
                self.assertEqual(self.get(path)[0], 200)
        for path in ("/cameras.json", "/server.py", "/WeatherKioskConvo.md", "/private.txt",
                     "/web/private.txt", "/../cameras.json", "/%2e%2e/cameras.json",
                     "/cache/portland.image"):
            with self.subTest(path=path):
                status, _, body = self.get(path)
                self.assertEqual(status, 404)
                self.assertEqual(body, b"Not found")

    def test_confirmed_unavailable_camera_suppresses_image_route_and_health_count(self):
        self.dashboard.config["known_invalid_image_hashes"] = [hashlib.sha256(PLACEHOLDER_PNG).hexdigest()]
        with patch.object(feeds, "fetch", return_value=(PLACEHOLDER_PNG, "image/png")):
            with self.assertRaises(server.ProviderUnavailableError):
                self.dashboard.refresh_camera("portland")
        state = json.loads(self.get("/api/dashboard")[2])["cameras"][0]
        self.assertTrue(state["available"])
        self.assertTrue(state["display_unavailable"])
        self.assertIsNone(state["image_url"])
        self.assertEqual(self.get("/api/cameras/portland/image")[0], 503)
        self.assertEqual(json.loads(self.get("/api/health")[2])["available_cameras"], 0)
        self.assertEqual((self.root / "cache" / "portland.image").read_bytes(), PNG)

    def test_only_the_allowlisted_vendored_player_asset_is_served(self):
        vendor = self.root / "web" / "vendor"
        vendor.mkdir()
        player = b"/* local HLS player test fixture */"
        (vendor / "hls.light.min.js").write_bytes(player)
        for filename in ("private.js", "hls.light.min.js.map", "README.md"):
            (vendor / filename).write_text("not a public asset", encoding="utf-8")
        status, headers, body = self.get("/vendor/hls.light.min.js")
        self.assertEqual(status, 200)
        self.assertEqual(body, player)
        self.assertIn("javascript", headers["Content-Type"])
        for path in ("/vendor/", "/vendor/private.js", "/vendor/hls.light.min.js.map",
                     "/vendor/README.md", "/vendor/../private.txt", "/vendor/%2e%2e/private.txt",
                     "/web/vendor/hls.light.min.js"):
            with self.subTest(path=path):
                status, _, body = self.get(path)
                self.assertEqual(status, 404)
                self.assertEqual(body, b"Not found")

    def test_weather_scenes_have_explicit_allowlist_webp_type_and_revalidation(self):
        scenes = self.root / "web" / "weather-scenes"
        scenes.mkdir()
        fixture = b"RIFF weather scene WEBP fixture"
        for condition in ("clear", "partly-cloudy", "cloudy", "rain", "snow", "fog", "storm"):
            for period in ("day", "night"):
                filename = f"{condition}-{period}.webp"
                (scenes / filename).write_bytes(fixture)
                with self.subTest(filename=filename):
                    status, headers, body = self.get(f"/weather-scenes/{filename}")
                    self.assertEqual((status, body), (200, fixture))
                    self.assertEqual(headers["Content-Type"], "image/webp")
                    self.assertEqual(headers["Cache-Control"], "no-cache")
        (scenes / "private.webp").write_bytes(b"private file")
        for path in ("/weather-scenes/private.webp", "/weather-scenes/clear-day.png", "/weather-scenes/",
                     "/weather-scenes/../private.txt", "/weather-scenes/%2e%2e/private.txt",
                     "/weather-scenes/%2e%2e/%2e%2e/cameras.json", "/web/weather-scenes/clear-day.webp"):
            with self.subTest(path=path):
                self.assertEqual(self.get(path)[0], 404)

    def test_fullscreen_backgrounds_have_explicit_allowlist_webp_type_and_revalidation(self):
        backgrounds = self.root / "web" / "weather-backgrounds"
        backgrounds.mkdir()
        fixture = b"RIFF full-screen weather background WEBP fixture"
        conditions = ("clear", "partly-cloudy", "cloudy", "rain", "snow", "fog", "storm")
        filenames = [f"{condition}-{period}.webp" for condition in conditions for period in ("day", "night")]
        filenames += [f"{condition}-{season}-{period}.webp"
                      for condition in (*conditions, "haze") for season in ("spring", "summer", "fall", "winter")
                      for period in ("day", "night")]
        for filename in filenames:
            (backgrounds / filename).write_bytes(fixture)
            with self.subTest(filename=filename):
                # A failed-image retry query must resolve to the same allowlisted asset.
                status, headers, body = self.get(f"/weather-backgrounds/{filename}?retry=1")
                self.assertEqual((status, body), (200, fixture))
                self.assertEqual(headers["Content-Type"], "image/webp")
                self.assertEqual(headers["Cache-Control"], "no-cache")
        (backgrounds / "private.webp").write_bytes(b"private file")
        for path in ("/weather-backgrounds/private.webp", "/weather-backgrounds/clear-day.png",
                     "/weather-backgrounds/", "/weather-backgrounds/../private.txt",
                     "/weather-backgrounds/%2e%2e/private.txt",
                     "/weather-backgrounds/%2e%2e/%2e%2e/cameras.json",
                     "/weather-backgrounds/clear-day.webp/extra",
                     "/weather-backgrounds/clear-autumn-day.webp",
                     "/weather-backgrounds/rain-monsoon-night.webp",
                     "/weather-backgrounds/haze-day.webp",
                     "/weather-scenes/haze-fall-day.webp",
                     "/weather-backgrounds/clear-Spring-day.webp",
                     "/weather-backgrounds/clear-winter-night.png",
                     "/weather-backgrounds/clear-fall-day.webp/../../cameras.json",
                     "/weather-scenes/clear-fall-day.webp",
                     "/web/weather-backgrounds/clear-day.webp"):
            with self.subTest(path=path):
                status, _, body = self.get(path)
                self.assertEqual((status, body), (404, b"Not found"))

    def test_missing_allowlisted_background_is_unavailable_without_serving_other_files(self):
        for path in ("/weather-backgrounds/clear-day.webp", "/weather-backgrounds/partly-cloudy-winter-night.webp"):
            with self.subTest(path=path):
                status, headers, body = self.get(path)
                self.assertEqual((status, body), (503, b"Dashboard asset unavailable"))
                self.assertEqual(headers["Content-Type"], "text/plain")

    def test_csp_permits_only_the_approved_stream_host_for_media_and_connections(self):
        host = "https://d237lhmlzpreh2.cloudfront.net"
        for path in ("/", "/api/dashboard", "/api/cameras/portland/image"):
            with self.subTest(path=path):
                _, headers, _ = self.get(path)
                directives = {parts[0]: set(parts[1:]) for raw in headers["Content-Security-Policy"].split(";")
                              if (parts := raw.strip().split())}
                self.assertEqual(directives["default-src"], {"'self'"})
                self.assertEqual(directives["script-src"], {"'self'"})
                self.assertEqual(directives["connect-src"], {"'self'", host})
                self.assertEqual(directives["media-src"], {"'self'", "blob:", host})
                self.assertEqual(directives["object-src"], {"'none'"})
                self.assertNotIn("'unsafe-inline'", headers["Content-Security-Policy"])
                self.assertNotIn("'unsafe-eval'", headers["Content-Security-Policy"])
                self.assertNotIn("*", headers["Content-Security-Policy"])

    def test_camera_etag_returns_304_with_no_body(self):
        path = "/api/cameras/portland/image"
        status, headers, body = self.get(path)
        self.assertEqual(status, 200)
        self.assertEqual(body, PNG)
        self.assertEqual(headers["Content-Type"], "image/png")
        self.assertEqual(headers["Cache-Control"], "no-cache")
        status, conditional_headers, body = self.get(path, {"If-None-Match": headers["ETag"]})
        self.assertEqual(status, 304)
        self.assertEqual(conditional_headers["ETag"], headers["ETag"])
        self.assertEqual(body, b"")

    def test_camera_etag_tracks_processed_scene_when_raw_bytes_do_not_change(self):
        raw = camera_with_metadata()
        self.dashboard.cameras["portland"]["photo_crop"] = scene_crop()
        with patch.object(feeds, "fetch", return_value=(raw, "image/png")):
            self.dashboard.refresh_camera("portland")
        raw_version = self.dashboard.cameras["portland"]["version"]
        changed_at = self.dashboard.cameras["portland"]["last_changed_at"]
        path = "/api/cameras/portland/image"
        status, headers, rendered = self.get(path)
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "image/jpeg")
        self.assertNotEqual(headers["ETag"], f'"{raw_version}"')
        with Image.open(io.BytesIO(rendered)) as image:
            self.assertEqual(image.size, (64, 48))
        self.assertEqual(self.get(path, {"If-None-Match": headers["ETag"]})[0], 304)
        self.dashboard.cameras["portland"]["photo_crop"] = scene_crop([40, 16, 72, 64])
        with patch.object(feeds, "fetch", return_value=(raw, "image/png")):
            self.dashboard.refresh_camera("portland")
        status, new_headers, rendered = self.get(path, {"If-None-Match": headers["ETag"]})
        self.assertEqual(status, 200)
        self.assertNotEqual(new_headers["ETag"], headers["ETag"])
        self.assertEqual(self.dashboard.cameras["portland"]["version"], raw_version)
        self.assertEqual(self.dashboard.cameras["portland"]["last_changed_at"], changed_at)
        with Image.open(io.BytesIO(rendered)) as image:
            self.assertEqual(image.size, (32, 48))

    def test_unknown_camera_returns_unavailable_and_dashboard_hides_source_url(self):
        self.assertEqual(self.get("/api/cameras/unknown/image")[0], 503)
        status, headers, body = self.get("/api/dashboard")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        state = json.loads(body)
        self.assertNotIn("url", state["cameras"][0])
        self.assertNotIn("body", state["cameras"][0])
        status, _, body = self.get("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["available_cameras"], 1)
