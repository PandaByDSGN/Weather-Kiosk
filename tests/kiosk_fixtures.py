"""Offline regression tests for provider failure, freshness, cache and HTTP behavior."""

from datetime import datetime, timedelta, timezone
import http.client
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server
import feeds


def small_png(color):
    out = io.BytesIO()
    Image.new("RGB", (1, 1), color).save(out, "PNG")
    return out.getvalue()


PNG = small_png("black")
PLACEHOLDER_PNG = small_png("white")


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


def snapshot_jpeg(size=(160, 90), color=(40, 100, 70)):
    output = io.BytesIO()
    Image.new("RGB", size, color).save(output, format="JPEG", quality=90)
    return output.getvalue()


def tripcheck_response(kind, stamp="8:05 PM", quality=90):
    """Synthetic provider layout; no live camera photos belong in test source."""
    image = Image.new("RGB", (328, 314), "white")
    background = {"unavailable": "white", "blank-gray": (48, 48, 48), "night": (48, 48, 48),
                  "near-black": (2, 2, 2), "snow": (250, 250, 250), "black": "black", "white": "white"}[kind]
    scene = Image.new("RGB", (320, 240), background)
    draw = ImageDraw.Draw(scene)
    if kind == "unavailable":
        font = ImageFont.load_default()
        for text, y in (("This image is", 90), ("currently unavailable.", 106)):
            bounds = draw.textbbox((0, 0), text, font=font)
            draw.text(((320 - bounds[2]) // 2, y), text, font=font, fill="black")
    elif kind in ("blank-gray", "night", "near-black"):
        draw.rectangle((10, 8, 25, 29), fill=(190, 190, 190))
        draw.rectangle((228, 221, 303, 224), fill=(130, 130, 130))
        if kind in ("night", "near-black"):
            road = (61, 61, 61) if kind == "night" else (9, 9, 9)
            draw.line((65, 205, 155, 70), fill=road, width=6)
            draw.line((240, 205, 165, 70), fill=road, width=6)
            draw.rectangle((153, 120, 158, 124), fill=(230, 230, 230))
    elif kind == "snow":
        draw.line((0, 180, 319, 120), fill=(90, 90, 90), width=5)
        draw.line((30, 0, 40, 200), fill=(70, 70, 70), width=4)
    image.paste(scene, (4, 34))
    ImageDraw.Draw(image).text((8, 8), f"Updated {stamp}", fill="black")
    output = io.BytesIO()
    image.save(output, format="JPEG", quality=quality)
    return output.getvalue()


def scene_crop(box=None):
    return {"expected_size": [80, 80], "box": box or [8, 16, 72, 64]}


def rgb_pixels(image):
    image = image.convert("RGB")
    return (image.getpixel((x, y)) for y in range(image.height) for x in range(image.width))


class DashboardTestCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cfg = config()
        self.dashboard = server.Dashboard(self.cfg, self.temp.name)
        self.now = datetime.now(timezone.utc)

    def at(self, seconds=0):
        return (self.now + timedelta(seconds=seconds)).isoformat()

    def refresh_camera(self, body=PNG, when=None):
        with patch.object(feeds, "fetch", return_value=(body, "image/png")), \
             patch.object(feeds, "timestamp", return_value=when or self.at()):
            self.dashboard.refresh_camera("portland")

    def refresh_weather(self, properties=None):
        value = {"timestamp": self.at(), "temperature": {"value": 20, "unitCode": "wmoUnit:degC"},
                 "windSpeed": {"value": 10, "unitCode": "wmoUnit:m_s-1"},
                 "windDirection": {"value": 270}, "textDescription": "Partly cloudy",
                 "relativeHumidity": {"value": 65, "unitCode": "wmoUnit:percent"},
                 "dewpoint": {"value": 10, "unitCode": "wmoUnit:degC"}}
        value.update(properties or {})
        with patch.object(feeds, "fetch", return_value=json_response({"properties": value})):
            self.dashboard.refresh_weather()

    def one_failed_worker_iteration(self, kind, camera_id=None, response=b"<html>Error</html>"):
        self.dashboard.stop.clear()
        key = f"camera:{camera_id}" if camera_id else kind
        self.worker_wait = Mock(side_effect=lambda delay: self.dashboard.stop.set())
        fetch_result = {"side_effect": response} if isinstance(response, Exception) else {"return_value": (response, "text/html")}
        with patch.object(feeds, "fetch", **fetch_result), \
             patch.object(server.LOG, "warning"), \
             patch.object(self.dashboard.source_events[key], "wait", self.worker_wait):
            self.dashboard._worker(kind, camera_id)
        self.dashboard.stop.clear()

class HTTPTestCase(unittest.TestCase):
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
        with patch.object(feeds, "fetch", return_value=(PNG, "image/png")):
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

    def post_snapshot(self, body, changes=None, path="/api/snapshots", extra_headers=()):
        headers = {"Origin": f"http://127.0.0.1:{self.httpd.server_port}", "X-Kiosk-Snapshot": "1",
                   "X-Camera-Id": "portland", "Content-Type": "image/jpeg", "Content-Length": str(len(body))}
        for key, value in (changes or {}).items():
            if value is None:
                headers.pop(key, None)
            else:
                headers[key] = value
        connection = http.client.HTTPConnection("127.0.0.1", self.httpd.server_port, timeout=3)
        try:
            connection.putrequest("POST", path)
            for key, value in (*headers.items(), *extra_headers):
                connection.putheader(key, value)
            connection.endheaders(body)
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()
