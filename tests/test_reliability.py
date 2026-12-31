"""Cache recovery, camera freshness and on-demand diagnostics."""
import io
import json
import socket
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import diagnostics
import server
from kiosk_fixtures import DashboardTestCase, HTTPTestCase, PNG, camera_with_metadata, scene_crop


class CameraReliabilityTests(DashboardTestCase):
    def test_metadata_only_change_does_not_reset_scene_age_after_reboot(self):
        self.cfg["cameras"][0]["photo_crop"] = scene_crop()
        self.dashboard = server.Dashboard(self.cfg, self.temp.name)
        raw = camera_with_metadata()
        self.refresh_camera(raw, self.at(-3600))
        original = self.dashboard.image("portland")
        out = io.BytesIO()
        with Image.open(io.BytesIO(raw)) as im:
            im.paste("white", (0, 0, 80, 10))
            im.save(out, "PNG")
        self.refresh_camera(out.getvalue())
        for dashboard in (self.dashboard, server.Dashboard(self.cfg, self.temp.name)):
            self.assertEqual(dashboard.image("portland"), original)
            camera = dashboard.snapshot()["cameras"][0]
            self.assertEqual(camera["last_fetched_at"], self.at())
            self.assertGreaterEqual(camera["unchanged_seconds"], 3600)

    def test_duplicate_skips_conversion_and_image_write_but_refreshes_timestamp(self):
        self.refresh_camera(when=self.at(-3600))
        with patch.object(self.dashboard, "_photo", side_effect=AssertionError("extra decode")), \
             patch.object(Path, "write_bytes", side_effect=AssertionError("extra write")):
            self.refresh_camera()
        cached = server.Dashboard(self.cfg, self.temp.name).snapshot()["cameras"][0]
        self.assertEqual(cached["last_fetched_at"], self.at())
        self.assertGreaterEqual(cached["unchanged_seconds"], 3600)

    def test_bad_timestamps_preserve_the_image_and_cannot_break_health(self):
        self.refresh_camera()
        meta = Path(self.temp.name, "portland.json")
        data = json.loads(meta.read_text())
        data.update(last_changed_at="invalid", last_fetched_at=123, display_changed_at={})
        meta.write_text(json.dumps(data))
        self.dashboard = server.Dashboard(self.cfg, self.temp.name)
        cam = self.dashboard.snapshot()["cameras"][0]
        self.assertTrue(cam["available"])
        self.assertTrue(cam["stale"])
        self.assertIsNone(cam["unchanged_seconds"])
        self.refresh_camera()
        self.assertFalse(self.dashboard.snapshot()["cameras"][0]["stale"])

    def test_uncropped_undecodable_jpeg_cannot_replace_a_good_cache(self):
        self.refresh_camera()
        self.one_failed_worker_iteration("camera", "portland", response=b"\xff\xd8\xffbroken\xff\xd9")
        self.assertEqual(self.dashboard.image("portland")[0], PNG)
        self.assertEqual(server.Dashboard(self.cfg, self.temp.name).image("portland")[0], PNG)


class DiagnosticsTests(HTTPTestCase):
    def test_diagnostics_on_demand_and_cached_independently_from_health(self):
        with patch.object(diagnostics, "system_metrics", return_value={"cpu_c": 42}), \
                patch.object(diagnostics, "socket") as resolver:
            lookup = resolver.getaddrinfo
            lookup.side_effect = socket.gaierror()
            self.assertEqual(self.get("/api/health")[0], 200)
            lookup.assert_not_called()
            for _ in range(2):
                code, headers, body = self.get("/api/diagnostics")
                self.assertEqual(code, 200)
                self.assertEqual(headers["Cache-Control"], "no-store")
                report = json.loads(body)
                self.assertFalse(report["network"]["dns"])
                self.assertIsNone(report["network"]["connected"])
                self.assertEqual(report["cpu_c"], 42)
            lookup.assert_called_once()

    def test_storage_usage_matches_upload_budget(self):
        before = json.loads(self.get("/api/storage")[2])
        self.assertEqual(before["used_bytes"], 0)
        self.dashboard.snapshot_dir.mkdir()
        (self.dashboard.snapshot_dir / "other.file").write_bytes(b"1234")
        after = json.loads(self.get("/api/storage")[2])
        self.assertEqual(after["used_bytes"], 4)
        self.assertEqual(after["remaining_bytes"], before["limit_bytes"] - 4)
        self.assertEqual(self.get("/api/storage/other.file")[0], 404)

    def test_storage_failure_returns_a_message_without_affecting_the_dashboard(self):
        with patch.object(self.dashboard, "archive_usage", side_effect=server.SnapshotError(503, "Archive unavailable")):
            status, _, body = self.get("/api/storage")
            self.assertEqual(status, 503)
            self.assertEqual(json.loads(body), {"error": "Archive unavailable"})
            self.assertEqual(self.get("/api/health")[0], 200)


class ReleaseTests(unittest.TestCase):
    def test_real_web_files_and_all_seasonal_images(self):
        root = server.ROOT / "web"
        for filename, _ in server.WEB_FILES.values():
            self.assertTrue((root / filename).is_file(), filename)
        for condition in ("clear", "partly-cloudy", "cloudy", "rain", "snow", "fog", "storm", "haze"):
            for season in ("spring", "summer", "fall", "winter"):
                for period in ("day", "night"):
                    path = root / "weather-backgrounds" / f"{condition}-{season}-{period}.webp"
                    with Image.open(path) as img:
                        self.assertEqual(img.size, (1920, 1080))
                        self.assertEqual(img.format, "WEBP")
                        img.load()
