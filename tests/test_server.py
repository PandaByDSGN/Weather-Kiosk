"""Offline regression tests for provider failure, freshness, cache and HTTP behavior."""

import base64
import copy
from datetime import datetime, timedelta, timezone
import hashlib
import http.client
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server


# A complete 1x1 PNG. Provider responses below never access the network.
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMB/"
    "6XhL3IAAAAASUVORK5CYII="
)
PLACEHOLDER_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUB"
    "AScY42YAAAAASUVORK5CYII="
)


def config():
    return {
        "location": {"name": "Portland", "latitude": 45.52, "longitude": -122.68},
        "weather_station": "KPDX",
        "cameras": [{"id": "portland", "name": "Portland", "url": "https://camera.example/image.png",
                     "refresh_seconds": 120, "attribution": "Camera provider"}],
    }


def json_response(value):
    return json.dumps(value).encode(), "application/geo+json"


def live_camera_config():
    return {"id": "big-pink", "name": "Big Pink", "region": "Portland",
            "attribution": "KATU / Sinclair", "source_page": "https://katu.com/weather/cameras",
            "url": "https://d237lhmlzpreh2.cloudfront.net/out/v1/test/index.m3u8"}


def camera_with_metadata(size=(80, 80)):
    """Small lossless provider image with distinct scene and metadata-strip colors."""
    image = Image.new("RGB", size, (255, 0, 0))
    image.paste((0, 0, 255), (0, 64, 80, 80))
    image.paste((255, 0, 255), (0, 16, 8, 64))
    image.paste((255, 0, 255), (72, 16, 80, 64))
    image.paste((0, 200, 0), (8, 16, 40, 64))
    image.paste((200, 200, 0), (40, 16, 72, 64))
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def scene_crop(box=None):
    return {"expected_size": [80, 80], "box": box or [8, 16, 72, 64]}


def rgb_pixels(image):
    image = image.convert("RGB")
    return (image.getpixel((x, y)) for y in range(image.height) for x in range(image.width))


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cfg = config()
        self.dashboard = server.Dashboard(self.cfg, self.temp.name)
        self.now = datetime.now(timezone.utc)

    def at(self, seconds=0):
        return (self.now + timedelta(seconds=seconds)).isoformat()

    def refresh_camera(self, body=PNG, when=None):
        with patch.object(server, "fetch", return_value=(body, "image/png")), \
             patch.object(server, "timestamp", return_value=when or self.at()):
            self.dashboard.refresh_camera("portland")

    def refresh_weather(self, properties=None):
        value = {"timestamp": self.at(), "temperature": {"value": 20, "unitCode": "wmoUnit:degC"},
                 "windSpeed": {"value": 10, "unitCode": "wmoUnit:m_s-1"},
                 "windDirection": {"value": 270}, "textDescription": "Partly cloudy",
                 "relativeHumidity": {"value": 65, "unitCode": "wmoUnit:percent"},
                 "dewpoint": {"value": 10, "unitCode": "wmoUnit:degC"}}
        value.update(properties or {})
        with patch.object(server, "fetch", return_value=json_response({"properties": value})):
            self.dashboard.refresh_weather()

    def one_failed_worker_iteration(self, kind, camera_id=None, response=b"<html>Error</html>"):
        self.dashboard.stop = Mock()
        self.dashboard.stop.is_set.side_effect = [False, True]
        with patch.object(server, "fetch", return_value=(response, "text/html")), \
             patch.object(server.LOG, "warning"):
            self.dashboard._worker(kind, camera_id)

    def test_live_camera_is_optional_and_null_when_unconfigured(self):
        self.assertIsNone(self.dashboard.snapshot()["live_camera"])
        self.cfg["live_camera"] = None
        optional = server.Dashboard(self.cfg, self.temp.name)
        self.assertIsNone(optional.snapshot()["live_camera"])

    def test_live_camera_snapshot_cannot_mutate_accepted_config(self):
        live = live_camera_config()
        live["metadata"] = {"tags": ["skyline"]}
        self.cfg["live_camera"] = live
        dashboard = server.Dashboard(self.cfg, self.temp.name)
        accepted = copy.deepcopy(live)
        live["name"] = "Changed externally"
        live["metadata"]["tags"].append("changed externally")
        first = dashboard.snapshot()["live_camera"]
        self.assertEqual(first, accepted)
        first["name"] = "Changed snapshot"
        first["metadata"]["tags"].append("changed snapshot")
        self.assertEqual(dashboard.snapshot()["live_camera"], accepted)

    def test_live_camera_rejects_non_objects_and_non_string_or_invalid_ids(self):
        for value in ([], "Big Pink", 123, True):
            with self.subTest(config=value):
                self.cfg["live_camera"] = value
                with self.assertRaises(ValueError):
                    server.Dashboard(self.cfg, self.temp.name)
        for camera_id in (None, 123, "", "Big-Pink", "big_pink", "../pink", "pink room"):
            with self.subTest(camera_id=camera_id):
                live = live_camera_config()
                live["id"] = camera_id
                self.cfg["live_camera"] = live
                with self.assertRaises(ValueError):
                    server.Dashboard(self.cfg, self.temp.name)

    def test_live_url_requires_exact_https_playlist_host_and_valid_string_type(self):
        host = "d237lhmlzpreh2.cloudfront.net"
        invalid = (f"http://{host}/index.m3u8", "https://other.example/index.m3u8",
                   f"https://{host}.evil.example/index.m3u8", f"https://user@{host}/index.m3u8",
                   f"https://{host}:443/index.m3u8", f"https://{host}/index.m3u8#fragment",
                   f"https://{host}/image.jpg", f"//{host}/index.m3u8", None, 123, [], {})
        for url in invalid:
            with self.subTest(url=url):
                live = live_camera_config()
                live["url"] = url
                self.cfg["live_camera"] = live
                with self.assertRaises(ValueError):
                    server.Dashboard(self.cfg, self.temp.name)
        live = live_camera_config()
        live["url"] += "?stream=portland"
        self.cfg["live_camera"] = live
        self.assertEqual(server.Dashboard(self.cfg, self.temp.name).snapshot()["live_camera"]["url"], live["url"])

    def test_live_camera_requires_usable_attribution_and_label_strings(self):
        for key in ("name", "region", "attribution", "source_page"):
            for value in (None, "", "  ", 123):
                with self.subTest(key=key, value=value):
                    live = live_camera_config()
                    live[key] = value
                    self.cfg["live_camera"] = live
                    with self.assertRaises(ValueError):
                        server.Dashboard(self.cfg, self.temp.name)
        for page in ("http://katu.com/weather/cameras", "javascript:alert(1)", "https:",
                     "https:///weather/cameras", "https://user@katu.com/weather/cameras"):
            with self.subTest(page=page):
                live = live_camera_config()
                live["source_page"] = page
                self.cfg["live_camera"] = live
                with self.assertRaises(ValueError):
                    server.Dashboard(self.cfg, self.temp.name)

    def test_live_camera_has_no_server_polling_or_claimed_playback_status(self):
        self.cfg["live_camera"] = live_camera_config()
        with patch.object(server, "fetch") as fetch_mock, patch.object(server.threading, "Thread") as thread_mock:
            dashboard = server.Dashboard(self.cfg, self.temp.name)
            state = dashboard.snapshot()
            dashboard.start()
        fetch_mock.assert_not_called()
        self.assertEqual(len(state["cameras"]), 1)
        for key in ("available", "healthy", "status", "last_fetched_at"):
            self.assertNotIn(key, state["live_camera"])
        for call in thread_mock.call_args_list:
            self.assertNotIn("big-pink", call.kwargs.get("args", ()))
            self.assertNotIn("live", call.kwargs.get("args", ()))

    def test_html_does_not_replace_last_good_camera_or_persisted_image(self):
        self.refresh_camera()
        previous = copy.deepcopy(self.dashboard.cameras["portland"])
        self.one_failed_worker_iteration("camera", "portland")
        state = self.dashboard.cameras["portland"]
        for key in ("body", "version", "last_fetched_at", "last_changed_at", "fetch_count"):
            self.assertEqual(state[key], previous[key])
        self.assertTrue(state["available"])
        self.assertEqual(state["failures"], 1)
        self.assertIsNotNone(state["error"])
        self.assertEqual((Path(self.temp.name) / "portland.image").read_bytes(), PNG)
        self.dashboard.stop.wait.assert_called_once_with(60)

    def test_html_is_rejected_even_when_provider_labels_it_as_an_image(self):
        with patch.object(server, "fetch", return_value=(b"<html>Unavailable</html>", "image/jpeg")):
            with self.assertRaises(ValueError):
                self.dashboard.refresh_camera("portland")
        self.assertFalse(self.dashboard.cameras["portland"]["available"])
        self.assertFalse((Path(self.temp.name) / "portland.image").exists())

    def test_incomplete_image_is_rejected(self):
        for body in (PNG[:-12], b"\xff\xd8\xfftruncated"):
            with self.subTest(body=body[:8]), self.assertRaises(ValueError):
                server.image_type(body)

    def test_known_placeholder_preserves_last_good_camera_and_disk_cache(self):
        self.cfg["known_invalid_image_hashes"] = [hashlib.sha256(PLACEHOLDER_PNG).hexdigest()]
        self.refresh_camera()
        previous = copy.deepcopy(self.dashboard.cameras["portland"])
        disk_image = (Path(self.temp.name) / "portland.image").read_bytes()
        disk_metadata = (Path(self.temp.name) / "portland.json").read_bytes()
        self.one_failed_worker_iteration("camera", "portland", response=PLACEHOLDER_PNG)
        state = self.dashboard.cameras["portland"]
        for key in ("body", "version", "last_fetched_at", "last_changed_at", "fetch_count"):
            self.assertEqual(state[key], previous[key])
        self.assertTrue(state["available"])
        self.assertEqual(state["failures"], 1)
        self.assertIsNotNone(state["error"])
        self.assertEqual((Path(self.temp.name) / "portland.image").read_bytes(), disk_image)
        self.assertEqual((Path(self.temp.name) / "portland.json").read_bytes(), disk_metadata)

    def test_known_placeholder_in_existing_cache_is_not_restored(self):
        # A provider placeholder cached before its hash became known must stay hidden on restart.
        self.refresh_camera(body=PLACEHOLDER_PNG)
        self.assertTrue(self.dashboard.cameras["portland"]["available"])
        self.cfg["known_invalid_image_hashes"] = [hashlib.sha256(PLACEHOLDER_PNG).hexdigest()]
        restored = server.Dashboard(self.cfg, self.temp.name)
        state = restored.snapshot()["cameras"][0]
        self.assertFalse(state["available"])
        self.assertTrue(state["stale"])
        self.assertIsNone(state["image_url"])
        self.assertIsNone(restored.image("portland"))

    def test_scene_crop_excludes_all_metadata_strips_and_keeps_raw_cache(self):
        raw = camera_with_metadata()
        self.dashboard.cameras["portland"]["photo_crop"] = scene_crop()
        self.refresh_camera(body=raw)
        rendered, content_type, version = self.dashboard.image("portland")
        self.assertEqual(content_type, "image/jpeg")
        with Image.open(io.BytesIO(rendered)) as image:
            self.assertEqual(image.format, "JPEG")
            self.assertEqual(image.size, (64, 48))
            # Every decoded scene pixel has green; red/blue/purple metadata strips do not.
            self.assertTrue(all(green > 150 and blue < 20 for _, green, blue in rgb_pixels(image)))
        self.assertEqual((Path(self.temp.name) / "portland.image").read_bytes(), raw)
        self.assertEqual(self.dashboard.cameras["portland"]["body"], raw)
        state = self.dashboard.snapshot()["cameras"][0]
        self.assertEqual(state["version"], version)
        self.assertIn(version, state["image_url"])
        self.assertNotEqual(version, self.dashboard.cameras["portland"]["version"])
        self.assertNotIn("display_body", state)

    def test_restoring_raw_cache_recomputes_scene_for_changed_crop(self):
        raw = camera_with_metadata()
        self.cfg["cameras"][0]["photo_crop"] = scene_crop()
        original = server.Dashboard(self.cfg, self.temp.name)
        with patch.object(server, "fetch", return_value=(raw, "image/png")):
            original.refresh_camera("portland")
        original_version = original.image("portland")[2]
        changed = copy.deepcopy(self.cfg)
        changed["cameras"][0]["photo_crop"] = scene_crop([40, 16, 72, 64])
        restored = server.Dashboard(changed, self.temp.name)
        rendered, content_type, version = restored.image("portland")
        self.assertEqual(content_type, "image/jpeg")
        self.assertNotEqual(version, original_version)
        with Image.open(io.BytesIO(rendered)) as image:
            self.assertEqual(image.size, (32, 48))
            self.assertTrue(all(red > 150 and green > 150 and blue < 20
                                for red, green, blue in rgb_pixels(image)))
        self.assertEqual(restored.cameras["portland"]["last_changed_at"], original.cameras["portland"]["last_changed_at"])
        self.assertEqual((Path(self.temp.name) / "portland.image").read_bytes(), raw)

    def test_unexpected_dimensions_preserve_last_good_scene_and_raw_cache(self):
        self.dashboard.cameras["portland"]["photo_crop"] = scene_crop()
        self.refresh_camera(body=camera_with_metadata())
        previous = copy.deepcopy(self.dashboard.cameras["portland"])
        disk = (Path(self.temp.name) / "portland.image").read_bytes()
        metadata = (Path(self.temp.name) / "portland.json").read_bytes()
        self.one_failed_worker_iteration("camera", "portland", response=camera_with_metadata((80, 81)))
        for key in ("body", "version", "display_body", "display_version", "last_fetched_at", "fetch_count"):
            self.assertEqual(self.dashboard.cameras["portland"][key], previous[key])
        self.assertTrue(self.dashboard.cameras["portland"]["available"])
        self.assertIsNotNone(self.dashboard.cameras["portland"]["error"])
        self.assertEqual((Path(self.temp.name) / "portland.image").read_bytes(), disk)
        self.assertEqual((Path(self.temp.name) / "portland.json").read_bytes(), metadata)

    def test_invalid_crop_preserves_last_good_scene_and_raw_cache(self):
        self.dashboard.cameras["portland"]["photo_crop"] = scene_crop()
        raw = camera_with_metadata()
        self.refresh_camera(body=raw)
        previous_image = self.dashboard.image("portland")
        metadata = (Path(self.temp.name) / "portland.json").read_bytes()
        self.dashboard.cameras["portland"]["photo_crop"] = scene_crop([-1, 16, 72, 64])
        self.one_failed_worker_iteration("camera", "portland", response=raw)
        self.assertEqual(self.dashboard.image("portland"), previous_image)
        self.assertEqual((Path(self.temp.name) / "portland.image").read_bytes(), raw)
        self.assertEqual((Path(self.temp.name) / "portland.json").read_bytes(), metadata)
        self.assertIsNotNone(self.dashboard.cameras["portland"]["error"])

    def test_identical_bytes_advance_fetch_time_without_claiming_a_new_image(self):
        self.refresh_camera(when=self.at(-1200))
        version = self.dashboard.cameras["portland"]["version"]
        self.refresh_camera(when=self.at())
        state = self.dashboard.snapshot()["cameras"][0]
        self.assertEqual(state["version"], version)
        self.assertEqual(state["last_fetched_at"], self.at())
        self.assertEqual(state["last_changed_at"], self.at(-1200))
        self.assertGreaterEqual(state["unchanged_seconds"], 1200)
        self.assertFalse(state["stale"])
        self.assertEqual(state["fetch_count"], 2)

    def test_fetch_staleness_does_not_destroy_last_good_image(self):
        self.refresh_camera(when=self.at(-1000))
        state = self.dashboard.snapshot()["cameras"][0]
        self.assertTrue(state["stale"])
        self.assertTrue(state["available"])
        self.assertIsNotNone(state["image_url"])
        self.assertEqual(self.dashboard.image("portland")[0], PNG)

    def test_cache_restores_image_only_for_same_source(self):
        self.refresh_camera(when=self.at(-600))
        restored = server.Dashboard(self.cfg, self.temp.name)
        self.assertEqual(restored.image("portland"), self.dashboard.image("portland"))
        self.assertEqual(restored.cameras["portland"]["last_changed_at"], self.at(-600))
        changed = copy.deepcopy(self.cfg)
        changed["cameras"][0]["url"] = "https://other.example/image.png"
        unrelated = server.Dashboard(changed, self.temp.name)
        self.assertFalse(unrelated.cameras["portland"]["available"])
        self.assertIsNone(unrelated.image("portland"))

    def test_changed_cache_bytes_are_not_restored_under_old_metadata(self):
        self.refresh_camera()
        (Path(self.temp.name) / "portland.image").write_bytes(b"\xff\xd8\xffdifferent\xff\xd9")
        restored = server.Dashboard(self.cfg, self.temp.name)
        self.assertIsNone(restored.image("portland"))

    def test_malformed_json_cache_does_not_prevent_startup(self):
        for name, content in (("weather", "[1, 2]"), ("alerts", "broken JSON")):
            (Path(self.temp.name) / f"{name}.json").write_text(content, encoding="utf-8")
        restored = server.Dashboard(self.cfg, self.temp.name)
        self.assertFalse(restored.weather["available"])
        self.assertFalse(restored.alerts["available"])

    def test_weather_converts_units_and_compass_direction(self):
        self.refresh_weather()
        weather = self.dashboard.snapshot()["weather"]
        self.assertEqual(weather["temperature_f"], 68)
        self.assertEqual(weather["wind_mph"], 22)
        self.assertEqual(weather["wind_direction"], "W")
        self.assertFalse(weather["stale"])

    def test_weather_includes_humidity_and_converted_dewpoint(self):
        self.refresh_weather()
        weather = self.dashboard.snapshot()["weather"]
        self.assertEqual(weather["relative_humidity_percent"], 65)
        self.assertEqual(weather["dewpoint_f"], 50)
        self.assertEqual(weather["temperature_f"], 68)
        self.assertEqual(weather["station"], "KPDX")

    def test_humidity_accepts_finite_values_including_zero_and_one_hundred(self):
        for value in (0, 42, 100):
            with self.subTest(value=value):
                self.refresh_weather({"relativeHumidity": {"value": value, "unitCode": "wmoUnit:percent"}})
                self.assertEqual(self.dashboard.weather["relative_humidity_percent"], value)
                self.assertTrue(self.dashboard.weather["available"])

    def test_invalid_humidity_is_unknown_without_discarding_other_observation_fields(self):
        for value in (None, -1, 101, float("nan"), float("inf"), -float("inf"), "65", True):
            with self.subTest(value=value):
                self.refresh_weather({"relativeHumidity": {"value": value, "unitCode": "wmoUnit:percent"}})
                weather = self.dashboard.weather
                self.assertIsNone(weather["relative_humidity_percent"])
                self.assertEqual(weather["temperature_f"], 68)
                self.assertEqual(weather["dewpoint_f"], 50)
                self.assertTrue(weather["available"])
                self.assertIsNone(weather["error"])

    def test_missing_humidity_and_dewpoint_remain_unknown(self):
        for item in (None, {}, {"value": None, "unitCode": "wmoUnit:percent"}):
            with self.subTest(item=item):
                self.refresh_weather({"relativeHumidity": item, "dewpoint": None})
                self.assertIsNone(self.dashboard.weather["relative_humidity_percent"])
                self.assertIsNone(self.dashboard.weather["dewpoint_f"])
                self.assertEqual(self.dashboard.weather["temperature_f"], 68)
        self.refresh_weather({"dewpoint": {"value": None, "unitCode": "wmoUnit:degC"}})
        self.assertIsNone(self.dashboard.weather["dewpoint_f"])

    def test_dewpoint_converts_both_temperature_units_and_rejects_unknown_measurements(self):
        for unit, value, expected in (("degC", -10, 14), ("degC", 0, 32), ("degF", 45, 45),
                                      ("unknown", 10, None), ("degC", float("nan"), None),
                                      ("degC", float("inf"), None)):
            with self.subTest(unit=unit, value=value):
                self.refresh_weather({"dewpoint": {"value": value, "unitCode": f"wmoUnit:{unit}"}})
                self.assertEqual(self.dashboard.weather["dewpoint_f"], expected)
                self.assertEqual(self.dashboard.weather["relative_humidity_percent"], 65)

    def test_missing_observation_fields_remain_unknown(self):
        self.refresh_weather({"temperature": {"value": None, "unitCode": "wmoUnit:degC"},
                              "windSpeed": None, "windDirection": {"value": None},
                              "textDescription": None})
        weather = self.dashboard.snapshot()["weather"]
        self.assertIsNone(weather["temperature_f"])
        self.assertIsNone(weather["wind_mph"])
        self.assertIsNone(weather["wind_direction"])
        self.assertTrue(weather["available"])
        self.assertEqual(weather["description"], "Conditions unavailable")

    def test_unknown_units_and_nonfinite_values_do_not_become_zero(self):
        for value in (None, float("nan"), float("inf"), "12"):
            with self.subTest(value=value):
                self.assertIsNone(server.quantity({"value": value, "unitCode": "wmoUnit:degC"}, "fahrenheit"))
        self.assertIsNone(server.quantity({"value": 20, "unitCode": "unrecognized"}, "mph"))
        for unit, value, expected in (("degF", 72, 72), ("km_h-1", 100, 62), ("kn", 10, 12),
                                      ("mi_h-1", 10, 10)):
            with self.subTest(unit=unit):
                target = "fahrenheit" if unit == "degF" else "mph"
                self.assertEqual(server.quantity({"value": value, "unitCode": f"wmoUnit:{unit}"}, target), expected)

    def test_fresh_download_with_old_observation_is_stale(self):
        self.refresh_weather({"timestamp": self.at(-10800)})
        self.assertTrue(self.dashboard.snapshot()["weather"]["stale"])

    def test_weather_is_stale_when_polling_stops(self):
        self.refresh_weather()
        self.dashboard.weather["last_fetched_at"] = self.at(-1200)
        self.assertTrue(self.dashboard.snapshot()["weather"]["stale"])

    def test_invalid_weather_response_preserves_last_good_values(self):
        self.refresh_weather()
        previous = copy.deepcopy(self.dashboard.weather)
        self.one_failed_worker_iteration("weather", response=json.dumps({"properties": {"timestamp": "invalid"}}).encode())
        for key in ("temperature_f", "wind_mph", "relative_humidity_percent", "dewpoint_f",
                    "observed_at", "last_fetched_at", "fetch_count"):
            self.assertEqual(self.dashboard.weather[key], previous[key])
        self.assertTrue(self.dashboard.weather["available"])
        self.assertEqual(self.dashboard.weather["failures"], 1)

    def test_cached_weather_is_not_reused_for_a_different_station(self):
        self.refresh_weather()
        same = server.Dashboard(self.cfg, self.temp.name)
        self.assertTrue(same.weather["available"])
        changed = copy.deepcopy(self.cfg)
        changed["weather_station"] = "KHIO"
        restored = server.Dashboard(changed, self.temp.name)
        self.assertFalse(restored.weather["available"])

    def test_unknown_alert_state_is_distinct_from_confirmed_empty(self):
        alerts = self.dashboard.snapshot()["alerts"]
        self.assertFalse(alerts["available"])
        self.assertTrue(alerts["stale"])
        self.one_failed_worker_iteration("alerts", response=b"{}")
        self.assertFalse(self.dashboard.snapshot()["alerts"]["available"])
        with patch.object(server, "fetch", return_value=json_response({"features": []})):
            self.dashboard.refresh_alerts()
        alerts = self.dashboard.snapshot()["alerts"]
        self.assertTrue(alerts["available"])
        self.assertFalse(alerts["stale"])
        self.assertEqual(alerts["items"], [])

    def test_expired_or_ended_alerts_are_removed_without_mutating_cache(self):
        self.dashboard.alerts = {"available": True, "last_fetched_at": self.at(), "items": [
            {"id": "expired", "expires": self.at(-300), "ends": None},
            {"id": "ended", "expires": self.at(300), "ends": self.at(-60)},
            {"id": "active", "expires": self.at(300), "ends": self.at(120)},
        ]}
        visible = self.dashboard.snapshot()["alerts"]["items"]
        self.assertEqual([item["id"] for item in visible], ["active"])
        self.assertEqual(len(self.dashboard.alerts["items"]), 3)

    def test_invalid_alert_response_preserves_previous_alerts(self):
        feature = {"id": "warning", "properties": {"event": "Wind Advisory", "severity": "Moderate",
                   "expires": self.at(3600), "headline": "Wind Advisory"}}
        with patch.object(server, "fetch", return_value=json_response({"features": [feature]})):
            self.dashboard.refresh_alerts()
        previous = copy.deepcopy(self.dashboard.alerts)
        self.one_failed_worker_iteration("alerts", response=b'{"features": null}')
        self.assertEqual(self.dashboard.alerts["items"], previous["items"])
        self.assertEqual(self.dashboard.alerts["last_fetched_at"], previous["last_fetched_at"])
        self.assertEqual(self.dashboard.alerts["fetch_count"], previous["fetch_count"])

    def test_alert_cache_is_restored_only_for_the_same_location(self):
        feature = {"id": "warning", "properties": {"event": "Wind Advisory", "severity": "Moderate",
                   "expires": self.at(3600), "headline": "Wind Advisory"}}
        with patch.object(server, "fetch", return_value=json_response({"features": [feature]})):
            self.dashboard.refresh_alerts()
        cached = json.loads((Path(self.temp.name) / "alerts.json").read_text("utf-8"))
        self.assertEqual(cached["source_point"], "45.52,-122.68")
        restored = server.Dashboard(self.cfg, self.temp.name)
        self.assertTrue(restored.alerts["available"])
        self.assertEqual(restored.alerts["items"], self.dashboard.alerts["items"])
        for coordinate in ("latitude", "longitude"):
            with self.subTest(coordinate=coordinate):
                changed = copy.deepcopy(self.cfg)
                changed["location"][coordinate] += 1
                unrelated = server.Dashboard(changed, self.temp.name)
                self.assertFalse(unrelated.alerts["available"])
                self.assertEqual(unrelated.alerts["items"], [])
                self.assertTrue(unrelated.snapshot()["alerts"]["stale"])

    def test_alert_cache_without_source_identity_is_unknown(self):
        # Older caches cannot establish which coordinates their empty result describes.
        cached = {"available": True, "items": [], "last_fetched_at": self.at()}
        (Path(self.temp.name) / "alerts.json").write_text(json.dumps(cached), encoding="utf-8")
        restored = server.Dashboard(self.cfg, self.temp.name)
        self.assertFalse(restored.alerts["available"])
        self.assertTrue(restored.snapshot()["alerts"]["stale"])

    def test_malformed_alert_times_preserve_last_good_alerts_and_disk_cache(self):
        good = {"id": "warning", "properties": {"event": "Wind Advisory", "severity": "Moderate",
                "expires": self.at(3600), "ends": self.at(1800), "headline": "Wind Advisory"}}
        with patch.object(server, "fetch", return_value=json_response({"features": [good]})):
            self.dashboard.refresh_alerts()
        previous = copy.deepcopy(self.dashboard.alerts)
        disk = (Path(self.temp.name) / "alerts.json").read_bytes()
        for field in ("ends", "expires"):
            for malformed in ("not-a-timestamp", "2026-10-01T12:00:00", 12345):
                with self.subTest(field=field, malformed=malformed):
                    bad = copy.deepcopy(good)
                    bad["properties"][field] = malformed
                    body, _ = json_response({"features": [bad]})
                    self.one_failed_worker_iteration("alerts", response=body)
                    self.assertEqual(self.dashboard.alerts["items"], previous["items"])
                    self.assertEqual(self.dashboard.alerts["last_fetched_at"], previous["last_fetched_at"])
                    self.assertEqual(self.dashboard.alerts["fetch_count"], previous["fetch_count"])
                    self.assertIsNotNone(self.dashboard.alerts["error"])
                    self.assertEqual((Path(self.temp.name) / "alerts.json").read_bytes(), disk)
                    self.assertEqual([item["id"] for item in self.dashboard.snapshot()["alerts"]["items"]], ["warning"])

    def test_nullable_alert_times_do_not_discard_an_active_alert(self):
        feature = {"id": "warning", "properties": {"event": "Wind Advisory", "severity": "Moderate",
                   "expires": self.at(3600), "ends": None, "headline": "Wind Advisory"}}
        with patch.object(server, "fetch", return_value=json_response({"features": [feature]})):
            self.dashboard.refresh_alerts()
        self.assertTrue(self.dashboard.alerts["available"])
        self.assertEqual([item["id"] for item in self.dashboard.snapshot()["alerts"]["items"]], ["warning"])


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        web = self.root / "web"
        web.mkdir()
        (web / "index.html").write_text("<h1>Test kiosk</h1>", encoding="utf-8")
        (web / "styles.css").write_text("body{}", encoding="utf-8")
        (web / "app.js").write_text("void 0;", encoding="utf-8")
        (self.root / "cameras.json").write_text("private camera config", encoding="utf-8")
        (web / "private.txt").write_text("private web file", encoding="utf-8")
        self.root_patch = patch.object(server, "ROOT", self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)
        self.dashboard = server.Dashboard(config(), self.root / "cache")
        with patch.object(server, "fetch", return_value=(PNG, "image/png")):
            self.dashboard.refresh_camera("portland")
        self.httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        self.httpd.daemon_threads = True
        self.httpd.dashboard = self.dashboard
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.close_server)

    def close_server(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=3)

    def get(self, path, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.httpd.server_port, timeout=3)
        try:
            connection.request("GET", path, headers=headers or {})
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()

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
        with patch.object(server, "fetch", return_value=(raw, "image/png")):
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
        with patch.object(server, "fetch", return_value=(raw, "image/png")):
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


if __name__ == "__main__":
    unittest.main()
