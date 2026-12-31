import copy
import hashlib
import io
import json
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import server
from camera_feeds import image_type
import feeds
from kiosk_fixtures import (live_camera_config, camera_with_metadata, tripcheck_response, scene_crop, rgb_pixels, DashboardTestCase, PNG, PLACEHOLDER_PNG)


class CameraTests(DashboardTestCase):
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
        with patch.object(feeds, "fetch") as fetch_mock, patch.object(server.threading, "Thread") as thread_mock:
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
        self.worker_wait.assert_called_once_with(60)

    def test_html_is_rejected_even_when_provider_labels_it_as_an_image(self):
        with patch.object(feeds, "fetch", return_value=(b"<html>Unavailable</html>", "image/jpeg")):
            with self.assertRaises(ValueError):
                self.dashboard.refresh_camera("portland")
        self.assertFalse(self.dashboard.cameras["portland"]["available"])
        self.assertFalse((Path(self.temp.name) / "portland.image").exists())

    def test_incomplete_image_is_rejected(self):
        for body in (PNG[:-12], b"\xff\xd8\xfftruncated"):
            with self.subTest(body=body[:8]), self.assertRaises(ValueError):
                image_type(body)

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
        metadata = json.loads((Path(self.temp.name) / "portland.json").read_bytes())
        self.assertEqual(metadata, {**json.loads(disk_metadata), "display_unavailable": True})
        self.assertTrue(state["display_unavailable"])
        self.assertIsNone(self.dashboard.image("portland"))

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

    def use_tripcheck_camera(self):
        self.cfg["cameras"][0].update(url="https://tripcheck.com/roadcams/cams/Test.jpg", cache_bust=True,
                                       photo_crop={"expected_size": [328, 314], "box": [4, 34, 324, 274]})
        self.dashboard = server.Dashboard(self.cfg, self.temp.name)

    def test_tripcheck_error_cards_are_detected_despite_new_timestamps_and_jpeg_bytes(self):
        self.use_tripcheck_camera()
        for kind in ("unavailable", "blank-gray", "black", "white"):
            for stamp, quality in (("8:05 PM", 90), ("9:24 PM", 60)):
                body = tripcheck_response(kind, stamp=stamp, quality=quality)
                with self.subTest(kind=kind, stamp=stamp), patch.object(feeds, "fetch", return_value=(body, "image/jpeg")):
                    with self.assertRaises(server.ProviderUnavailableError):
                        self.dashboard.refresh_camera("portland")
                state = self.dashboard.snapshot()["cameras"][0]
                self.assertTrue(state["display_unavailable"])
                self.assertEqual(state["error_kind"], "provider-unavailable")
                self.assertEqual(state["error"], "Camera temporarily unavailable")
                self.assertIsNone(state["image_url"])
        self.assertFalse((Path(self.temp.name) / "portland.image").exists())

    def test_tripcheck_dark_night_roads_and_bright_snow_are_kept(self):
        self.use_tripcheck_camera()
        for kind in ("night", "near-black", "snow"):
            for quality in (90, 60):
                body = tripcheck_response(kind, quality=quality)
                with self.subTest(kind=kind, quality=quality), patch.object(feeds, "fetch", return_value=(body, "image/jpeg")):
                    self.dashboard.refresh_camera("portland")
                state = self.dashboard.snapshot()["cameras"][0]
                self.assertTrue(state["available"])
                self.assertFalse(state["display_unavailable"])
                self.assertIsNotNone(state["image_url"])

    def test_provider_scene_detection_is_scoped_to_tripcheck_not_other_photo_sources(self):
        self.dashboard.cameras["portland"]["photo_crop"] = {"expected_size": [328, 314], "box": [4, 34, 324, 274]}
        for kind in ("unavailable", "blank-gray", "black", "white"):
            body = tripcheck_response(kind)
            with self.subTest(kind=kind), patch.object(feeds, "fetch", return_value=(body, "image/jpeg")):
                self.dashboard.refresh_camera("portland")
            self.assertFalse(self.dashboard.snapshot()["cameras"][0]["display_unavailable"])

    def test_provider_outage_hides_current_view_preserves_good_cache_and_recovers(self):
        self.use_tripcheck_camera()
        good = tripcheck_response("night")
        with patch.object(feeds, "fetch", return_value=(good, "image/jpeg")):
            self.dashboard.refresh_camera("portland")
        previous = copy.deepcopy(self.dashboard.cameras["portland"])
        metadata_before = self.dashboard._restore_json("portland", {})
        with patch.object(feeds, "fetch", return_value=(tripcheck_response("blank-gray"), "image/jpeg")):
            with self.assertRaises(server.ProviderUnavailableError):
                self.dashboard.refresh_camera("portland")
        camera = self.dashboard.snapshot()["cameras"][0]
        self.assertTrue(camera["available"], "Last-good frame is retained internally")
        self.assertTrue(camera["display_unavailable"])
        self.assertIsNone(camera["image_url"])
        self.assertIsNone(self.dashboard.image("portland"))
        for key in ("body", "display_body", "version", "display_version", "last_fetched_at", "last_changed_at", "fetch_count"):
            self.assertEqual(self.dashboard.cameras["portland"][key], previous[key])
        self.assertEqual((Path(self.temp.name) / "portland.image").read_bytes(), good)
        self.assertEqual(self.dashboard._restore_json("portland", {}), {**metadata_before, "display_unavailable": True})
        restored = server.Dashboard(self.cfg, self.temp.name)
        self.assertEqual(restored.cameras["portland"]["body"], good)
        self.assertTrue(restored.snapshot()["cameras"][0]["display_unavailable"])
        recovered = tripcheck_response("snow")
        with patch.object(feeds, "fetch", return_value=(recovered, "image/jpeg")):
            restored.refresh_camera("portland")
        camera = restored.snapshot()["cameras"][0]
        self.assertFalse(camera["display_unavailable"])
        self.assertIsNone(camera["error_kind"])
        self.assertIsNone(camera["error"])
        self.assertIsNotNone(restored.image("portland"))
        self.assertEqual((Path(self.temp.name) / "portland.image").read_bytes(), recovered)

    def test_provider_outage_previously_cached_as_a_photo_is_rejected_during_startup(self):
        self.use_tripcheck_camera()
        for kind in ("unavailable", "blank-gray", "black", "white"):
            body = tripcheck_response(kind)
            (Path(self.temp.name) / "portland.image").write_bytes(body)
            self.dashboard._write_json("portland", {"source_url": self.cfg["cameras"][0]["url"],
                  "version": hashlib.sha256(body).hexdigest()[:16], "last_fetched_at": self.at(), "last_changed_at": self.at()})
            with self.subTest(kind=kind):
                restored = server.Dashboard(self.cfg, self.temp.name)
                camera = restored.snapshot()["cameras"][0]
                self.assertFalse(camera["available"])
                self.assertTrue(camera["display_unavailable"])
                self.assertIsNone(restored.image("portland"))
                self.assertEqual((Path(self.temp.name) / "portland.image").read_bytes(), body)

    def test_confirmed_provider_outage_retries_and_cache_busts_each_minute_after_many_failures(self):
        self.use_tripcheck_camera()
        self.dashboard.cameras["portland"]["failures"] = 100
        self.one_failed_worker_iteration("camera", "portland", response=tripcheck_response("blank-gray"))
        self.worker_wait.assert_called_once_with(60)
        self.assertTrue(self.dashboard.cameras["portland"]["display_unavailable"])
        self.one_failed_worker_iteration("camera", "portland", response=server.HTTPError("https://tripcheck.com/test.jpg", 503, "unavailable", {}, None))
        self.worker_wait.assert_called_once_with(60)
        for now in (3600, 3660):
            with patch.object(server.time, "time", return_value=now), \
                 patch.object(feeds, "fetch", return_value=(tripcheck_response("blank-gray"), "image/jpeg")) as fetch:
                with self.assertRaises(server.ProviderUnavailableError):
                    self.dashboard.refresh_camera("portland")
            self.assertTrue(fetch.call_args[0][0].endswith(f"nocache={now // 60}"))

    def test_ordinary_camera_transport_failure_keeps_last_good_image_eligible(self):
        self.use_tripcheck_camera()
        with patch.object(feeds, "fetch", return_value=(tripcheck_response("near-black"), "image/jpeg")):
            self.dashboard.refresh_camera("portland")
        self.one_failed_worker_iteration("camera", "portland")
        camera = self.dashboard.snapshot()["cameras"][0]
        self.assertTrue(camera["available"])
        self.assertFalse(camera["display_unavailable"])
        self.assertIsNone(camera["error_kind"])
        self.assertIsNotNone(camera["image_url"])
        self.assertIsNotNone(self.dashboard.image("portland"))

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
        with patch.object(feeds, "fetch", return_value=(raw, "image/png")):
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
