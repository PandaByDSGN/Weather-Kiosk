import http.client
from datetime import datetime, timedelta, timezone
import errno
import io
import json
import os
import socket
from unittest.mock import patch
from PIL import Image
import server
import feeds
import snapshots
from kiosk_fixtures import (config, live_camera_config, snapshot_jpeg, HTTPTestCase, PNG, PLACEHOLDER_PNG)


class GalleryTests(HTTPTestCase):
    def test_manual_snapshot_saves_exact_still_or_live_jpeg_and_downloads_attachment(self):
        self.dashboard.live_camera = live_camera_config()
        self.assertEqual(self.dashboard.snapshot_dir, self.root / "snapshots")
        self.assertFalse(self.dashboard.snapshot_dir.exists())
        jpeg = snapshot_jpeg()
        filenames = set()
        for camera_id in ("portland", self.dashboard.live_camera["id"], "downtown-live"):
            with self.subTest(camera_id=camera_id):
                status, headers, body = self.post_snapshot(jpeg, {"X-Camera-Id": camera_id})
                self.assertEqual(status, 201, body)
                self.assertEqual(headers["Content-Type"], "application/json")
                saved = json.loads(body)
                self.assertEqual(set(saved), {"filename", "url"})
                self.assertTrue(snapshots.SNAPSHOT_FILENAME.fullmatch(saved["filename"]))
                self.assertIn(f"-{camera_id}-", saved["filename"])
                self.assertEqual(saved["url"], f"/api/snapshots/{saved['filename']}")
                self.assertEqual((self.dashboard.snapshot_dir / saved["filename"]).read_bytes(), jpeg)
                self.assertNotIn(saved["filename"], filenames)
                filenames.add(saved["filename"])
                download_status, download_headers, downloaded = self.get(saved["url"])
                self.assertEqual((download_status, downloaded), (200, jpeg))
                self.assertEqual(download_headers["Content-Type"], "image/jpeg")
                self.assertEqual(download_headers["Cache-Control"], "no-store")
                self.assertEqual(download_headers["Content-Disposition"], f'attachment; filename="{saved["filename"]}"')

    def test_snapshot_requires_same_origin_and_explicit_snapshot_header(self):
        jpeg = snapshot_jpeg()
        for changes in ({"Origin": None}, {"Origin": "https://other.example"}, {"X-Kiosk-Snapshot": None},
                        {"Origin": f"http://127.0.0.1:{self.httpd.server_port}.evil.example"},
                        {"Sec-Fetch-Site": "cross-site"}):
            with self.subTest(changes=changes):
                status, _, body = self.post_snapshot(jpeg, changes)
                self.assertEqual(status, 403)
                self.assertIn("error", json.loads(body))
        self.assertFalse(self.dashboard.snapshot_dir.exists())

    def test_snapshot_rejects_unknown_camera_or_live_alias_without_a_live_camera(self):
        jpeg = snapshot_jpeg()
        for camera_id in ("downtown-live", "big-pink", "unknown", "../portland", "", None):
            with self.subTest(camera_id=camera_id):
                self.assertEqual(self.post_snapshot(jpeg, {"X-Camera-Id": camera_id})[0], 400)
        self.assertFalse(self.dashboard.snapshot_dir.exists())

    def test_snapshot_validates_headers_and_size_before_reading_or_decoding_body(self):
        jpeg = snapshot_jpeg()
        changes = (({"Content-Type": "image/png"}, 415), ({"Content-Type": None}, 415),
                   ({"Content-Length": None}, 411), ({"Content-Length": "-1"}, 400),
                   ({"Content-Length": "not a number"}, 400), ({"Content-Length": "0"}, 400),
                   ({"Content-Length": str(snapshots.SNAPSHOT_MAX_BYTES + 1)}, 413),
                   ({"Transfer-Encoding": "chunked"}, 400))
        with patch.object(snapshots, "validate_snapshot_jpeg", side_effect=AssertionError("header rejection must happen before decode")):
            for headers, expected in changes:
                with self.subTest(headers=headers):
                    self.assertEqual(self.post_snapshot(jpeg, headers)[0], expected)
            self.assertEqual(self.post_snapshot(jpeg, extra_headers=(("Content-Length", str(len(jpeg))),))[0], 400)
        self.assertFalse(self.dashboard.snapshot_dir.exists())

    def test_snapshot_rejects_incomplete_or_non_jpeg_payloads_and_oversized_dimensions(self):
        jpeg = snapshot_jpeg()
        for body in (PNG, jpeg[:-2], b"\xff\xd8\xffinvalid image\xff\xd9", b""):
            with self.subTest(body=body[:12]):
                self.assertEqual(self.post_snapshot(body)[0], 400)
        too_wide = snapshot_jpeg((snapshots.SNAPSHOT_MAX_WIDTH + 1, 1))
        with patch.object(Image.Image, "load", side_effect=AssertionError("oversized pixels must never be decoded")):
            self.assertEqual(self.post_snapshot(too_wide)[0], 413)
        self.assertFalse(self.dashboard.snapshot_dir.exists())

    def test_snapshot_rejects_short_request_body_instead_of_archiving_partial_bytes(self):
        jpeg = snapshot_jpeg()
        port = self.httpd.server_port
        request = (f"POST /api/snapshots HTTP/1.0\r\nHost: 127.0.0.1:{port}\r\n"
                   f"Origin: http://127.0.0.1:{port}\r\nX-Kiosk-Snapshot: 1\r\nX-Camera-Id: portland\r\n"
                   f"Content-Type: image/jpeg\r\nContent-Length: {len(jpeg) + 100}\r\n\r\n").encode()
        with socket.create_connection(("127.0.0.1", port), timeout=3) as connection:
            connection.sendall(request + jpeg)
            connection.shutdown(socket.SHUT_WR)
            response = http.client.HTTPResponse(connection)
            response.begin()
            self.assertEqual(response.status, 400)
            self.assertIn("Content-Length", json.loads(response.read())["error"])
        self.assertFalse(self.dashboard.snapshot_dir.exists())

    def test_snapshot_budget_preserves_existing_photos_and_stops_new_saves(self):
        jpeg = snapshot_jpeg()
        saved = json.loads(self.post_snapshot(jpeg)[2])
        before = {path.name: path.read_bytes() for path in self.dashboard.snapshot_dir.iterdir()}
        with patch.object(snapshots, "SNAPSHOT_ARCHIVE_BUDGET", len(jpeg) * 2 - 1):
            status, _, body = self.post_snapshot(jpeg)
        self.assertEqual(status, 507)
        self.assertIn("preserved", json.loads(body)["error"])
        self.assertEqual({path.name: path.read_bytes() for path in self.dashboard.snapshot_dir.iterdir()}, before)
        self.assertEqual(self.get(saved["url"])[2], jpeg)

    def test_snapshot_disk_failure_removes_only_its_incomplete_new_file(self):
        jpeg = snapshot_jpeg()
        saved = json.loads(self.post_snapshot(jpeg)[2])
        with patch.object(snapshots.os, "fsync", side_effect=OSError(errno.ENOSPC, "disk full")):
            status, _, body = self.post_snapshot(jpeg)
        self.assertEqual(status, 507)
        self.assertIn("preserved", json.loads(body)["error"])
        self.assertEqual([path.name for path in self.dashboard.snapshot_dir.iterdir()], [saved["filename"]])
        self.assertEqual(self.get(saved["url"])[2], jpeg)

    def test_snapshot_filename_collision_never_overwrites_an_existing_photo(self):
        first = snapshot_jpeg(color=(100, 30, 20))
        second = snapshot_jpeg(color=(20, 30, 100))
        with patch.object(snapshots, "datetime") as clock, patch.object(snapshots.secrets, "token_hex", return_value="012345abcdef"):
            clock.now.return_value = datetime(2026, 11, 21, 12, 34, 56, 123456, tzinfo=timezone.utc)
            status, _, body = self.post_snapshot(first)
            self.assertEqual(status, 201)
            saved = json.loads(body)
            status, _, body = self.post_snapshot(second)
            self.assertEqual(status, 503)
            self.assertIn("unique", json.loads(body)["error"])
        self.assertEqual([path.name for path in self.dashboard.snapshot_dir.iterdir()], [saved["filename"]])
        self.assertEqual(self.get(saved["url"])[2], first)

    def test_snapshot_upload_capacity_is_bounded_without_a_refresh_cooldown(self):
        jpeg = snapshot_jpeg()
        self.dashboard.snapshot_uploads.acquire()
        try:
            self.assertEqual(self.post_snapshot(jpeg)[0], 429)
        finally:
            self.dashboard.snapshot_uploads.release()
        reply_slots = []
        original_respond = server.Handler.respond

        def respond(handler, *args, **kwargs):
            slot = handler.server.dashboard.snapshot_uploads
            acquired = slot.acquire(blocking=False)
            reply_slots.append(acquired)
            if acquired:
                slot.release()
            return original_respond(handler, *args, **kwargs)

        with patch.object(server.Handler, "respond", respond):
            for _ in range(3):
                self.assertEqual(self.post_snapshot(jpeg)[0], 201)
        self.assertEqual(reply_slots, [True] * 3)
        self.assertEqual(len(list(self.dashboard.snapshot_dir.iterdir())), 3)

    def test_saved_snapshots_survive_camera_refresh_and_a_new_dashboard_instance(self):
        jpeg = snapshot_jpeg()
        saved = json.loads(self.post_snapshot(jpeg)[2])
        with patch.object(feeds, "fetch", return_value=(PLACEHOLDER_PNG, "image/png")):
            self.dashboard.refresh_camera("portland")
        self.dashboard.request_refresh()
        restored = server.Dashboard(config(), self.root / "separate-cache")
        self.assertEqual(restored.snapshot_dir, self.root / "snapshots")
        self.assertEqual(restored.saved_snapshot(saved["filename"]), jpeg)
        self.assertEqual(self.get(saved["url"])[2], jpeg)
        self.assertFalse((self.root / "cache" / saved["filename"]).exists())

    def test_snapshot_archive_has_no_directory_browse_or_arbitrary_file_download(self):
        jpeg = snapshot_jpeg()
        saved = json.loads(self.post_snapshot(jpeg)[2])
        (self.dashboard.snapshot_dir / "private.txt").write_text("not a snapshot", encoding="utf-8")
        invalid_date = "20261399T250000000000Z-portland-012345abcdef.jpg"
        (self.dashboard.snapshot_dir / invalid_date).write_bytes(jpeg)
        incomplete = "20261121T120000000000Z-portland-012345abcdef.jpg"
        (self.dashboard.snapshot_dir / incomplete).write_bytes(jpeg[:-2])
        for path in ("/api/snapshots/", "/snapshots/", f"/snapshots/{saved['filename']}",
                     "/api/snapshots/private.txt", "/api/snapshots/../cameras.json",
                     "/api/snapshots/%2e%2e/cameras.json", f"/api/snapshots/{saved['filename']}/extra",
                     f"/api/snapshots/{invalid_date}", f"/api/snapshots/{incomplete}",
                     "/api/snapshots/20261121T000000000000Z-unknown-000000000000.jpg"):
            with self.subTest(path=path):
                self.assertEqual(self.get(path)[0], 404)

    def seed_archived_snapshots(self, count, camera_ids=("portland",), size=(640, 360)):
        self.dashboard.snapshot_dir.mkdir(exist_ok=True)
        jpeg = snapshot_jpeg(size)
        filenames = []
        for index in range(count):
            captured = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc) + timedelta(seconds=index)
            camera_id = camera_ids[index % len(camera_ids)]
            filename = f"{captured.strftime('%Y%m%dT%H%M%S%fZ')}-{camera_id}-{index:012x}.jpg"
            target = self.dashboard.snapshot_dir / filename
            target.write_bytes(jpeg)
            # Gallery order must follow capture time rather than import/download time.
            os.utime(target, (2000000000 - index, 2000000000 - index))
            filenames.append(filename)
        return filenames, jpeg

    def test_snapshot_gallery_empty_archive_is_lazy_and_has_a_fixed_page_contract(self):
        status, headers, body = self.get("/api/snapshots")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "application/json")
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(json.loads(body), {"items": [], "next_cursor": None})
        self.assertFalse(self.dashboard.snapshot_dir.exists())
        self.assertFalse(self.dashboard.snapshot_thumbnail_dir.exists())

    def test_snapshot_gallery_paginates_existing_photos_by_capture_time_without_decoding(self):
        filenames, _ = self.seed_archived_snapshots(25)
        expected = list(reversed(filenames))
        observed = []
        url = "/api/snapshots?limit=12"
        with patch.object(Image, "open", side_effect=AssertionError("Listing must never decode photos")):
            for count in (12, 12, 1):
                status, _, body = self.get(url)
                self.assertEqual(status, 200)
                page = json.loads(body)
                self.assertEqual(len(page["items"]), count)
                observed.extend(item["filename"] for item in page["items"])
                if count == 12:
                    self.assertEqual(page["next_cursor"], page["items"][-1]["filename"])
                    url = f"/api/snapshots?before={page['next_cursor']}"
                else:
                    self.assertIsNone(page["next_cursor"])
        self.assertEqual(observed, expected)
        self.assertEqual(len(set(observed)), 25)
        self.assertFalse(self.dashboard.snapshot_thumbnail_dir.exists())

    def test_snapshot_gallery_labels_known_and_retired_cameras_and_exposes_only_safe_fields(self):
        self.dashboard.live_camera = live_camera_config()
        filenames, _ = self.seed_archived_snapshots(4, ("portland", "big-pink", "downtown-live", "retired-camera"))
        status, _, body = self.get("/api/snapshots")
        self.assertEqual(status, 200)
        items = json.loads(body)["items"]
        labels = {item["camera_id"]: item["camera_name"] for item in items}
        self.assertEqual(labels, {"portland": "Portland", "big-pink": "Big Pink", "downtown-live": "Big Pink",
                                  "retired-camera": "Retired Camera"})
        for item in items:
            self.assertEqual(set(item), {"filename", "camera_id", "camera_name", "captured_at", "url", "thumbnail_url", "view_url"})
            self.assertIn(item["filename"], filenames)
            self.assertEqual(datetime.fromisoformat(item["captured_at"]).utcoffset(), timedelta(0))
            self.assertEqual(item["url"], f"/api/snapshots/{item['filename']}")
            self.assertEqual(item["thumbnail_url"], f"{item['url']}/thumbnail")
            self.assertEqual(item["view_url"], f"{item['url']}/view")
            self.assertNotIn(str(self.root), json.dumps(item))
            self.assertNotIn("camera.example", json.dumps(item))

    def test_snapshot_gallery_rejects_invalid_queries_and_skips_non_archive_or_incomplete_files(self):
        filenames, jpeg = self.seed_archived_snapshots(2)
        bad_files = {"private.txt": b"private", "20261399T250000000000Z-portland-012345abcdef.jpg": jpeg,
                     "20261205T120000000000Z-portland-012345abcdef.jpg": jpeg[:-2],
                     "20261205T120001000000Z-portland-012345abcdef.jpg": PNG}
        for filename, body in bad_files.items():
            (self.dashboard.snapshot_dir / filename).write_bytes(body)
        (self.dashboard.snapshot_dir / "20261206T120000000000Z-portland-012345abcdef.jpg").mkdir()
        page = json.loads(self.get("/api/snapshots")[2])
        self.assertEqual([item["filename"] for item in page["items"]], list(reversed(filenames)))
        self.assertIsNone(page["next_cursor"])
        for query in ("before=../cameras.json", "before=", "before=bad&before=bad", "offset=0", "limit=10000",
                      "limit=12&limit=12", "limit=0", "private=file", "x=1&y=2&z=3&a=4&b=5"):
            with self.subTest(query=query):
                status, _, body = self.get(f"/api/snapshots?{query}")
                self.assertEqual(status, 400)
                self.assertIn("error", json.loads(body))

    def test_snapshot_thumbnail_is_small_cached_inline_and_does_not_change_original(self):
        filenames, original = self.seed_archived_snapshots(1, size=(1920, 1080))
        url = f"/api/snapshots/{filenames[0]}"
        status, headers, thumbnail = self.get(f"{url}/thumbnail")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "image/jpeg")
        self.assertNotIn("Content-Disposition", headers)
        self.assertEqual(headers["Cache-Control"], "private, max-age=86400")
        with Image.open(io.BytesIO(thumbnail)) as image:
            self.assertEqual(image.size, (320, 180))
        self.assertLess(len(thumbnail), len(original))
        self.assertEqual((self.dashboard.snapshot_dir / filenames[0]).read_bytes(), original)
        self.assertEqual(len(list(self.dashboard.snapshot_thumbnail_dir.iterdir())), 1)
        with patch.object(Image, "open", side_effect=AssertionError("Cache hit must not decode original again")):
            self.assertEqual(self.get(f"{url}/thumbnail")[2], thumbnail)
            status, cached_headers, cached_body = self.get(f"{url}/thumbnail", {"If-None-Match": headers["ETag"]})
        self.assertEqual((status, cached_body), (304, b""))
        self.assertEqual(cached_headers["ETag"], headers["ETag"])
        status, view_headers, viewed = self.get(f"{url}/view")
        self.assertEqual((status, viewed), (200, original))
        self.assertNotIn("Content-Disposition", view_headers)
        self.assertIn("attachment", self.get(url)[1]["Content-Disposition"])

    def test_snapshot_thumbnail_cache_is_bounded_separate_and_disposable(self):
        filenames, original = self.seed_archived_snapshots(3)
        with patch.object(snapshots, "SNAPSHOT_THUMBNAIL_CACHE_FILES", 2), \
             patch.object(snapshots, "SNAPSHOT_THUMBNAIL_CACHE_BYTES", 5000):
            for filename in filenames:
                self.assertEqual(self.get(f"/api/snapshots/{filename}/thumbnail")[0], 200)
        cached = list(self.dashboard.snapshot_thumbnail_dir.iterdir())
        self.assertLessEqual(len(cached), 2)
        self.assertLessEqual(sum(path.stat().st_size for path in cached), 5000)
        self.assertEqual(len(list(self.dashboard.snapshot_dir.iterdir())), 3)
        for filename in filenames:
            self.assertEqual((self.dashboard.snapshot_dir / filename).read_bytes(), original)
        # Original quota ignores regenerable cache in the separate cache directory.
        with patch.object(snapshots, "SNAPSHOT_ARCHIVE_BUDGET", len(original) * 4):
            self.assertEqual(self.post_snapshot(original)[0], 201)

    def test_snapshot_thumbnail_still_works_when_cache_cannot_be_created(self):
        filenames, original = self.seed_archived_snapshots(1)
        self.dashboard.snapshot_thumbnail_dir.write_text("cache path is occupied", encoding="utf-8")
        status, _, body = self.get(f"/api/snapshots/{filenames[0]}/thumbnail")
        self.assertEqual(status, 200)
        with Image.open(io.BytesIO(body)) as image:
            self.assertLessEqual(image.width, 320)
            self.assertLessEqual(image.height, 180)
        self.assertEqual((self.dashboard.snapshot_dir / filenames[0]).read_bytes(), original)

    def test_snapshot_preview_routes_reject_unknown_or_unsafe_paths(self):
        filenames, _ = self.seed_archived_snapshots(1)
        for path in ("/api/snapshots/private.txt/thumbnail", "/api/snapshots/../cameras.json/view",
                     "/api/snapshots/%2e%2e/cameras.json/thumbnail", f"/api/snapshots/{filenames[0]}/thumbnail/extra",
                     "/api/snapshots/20261204T120000000000Z-portland-ffffffffffff.jpg/thumbnail",
                     "/api/snapshots/20261204T120000000000Z-portland-ffffffffffff.jpg/view"):
            with self.subTest(path=path):
                self.assertEqual(self.get(path)[0], 404)
