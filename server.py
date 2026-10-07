#!/usr/bin/env python3
"""Small camera and NWS cache for a Raspberry Pi kiosk."""

import argparse
import copy
import hashlib
import io
import json
import logging
from logging.handlers import RotatingFileHandler
import math
import re
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
MAX_DOWNLOAD = 8 * 1024 * 1024
LIVE_HOST = "d237lhmlzpreh2.cloudfront.net"
USER_AGENT = "WeatherKiosk/0.1 (personal Portland-area weather display)"
LOG = logging.getLogger("weather-kiosk")


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def age(value):
    if not value:
        return math.inf
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return max(0, (datetime.now(timezone.utc) - parsed).total_seconds())
    except (ValueError, TypeError):
        return math.inf


def fetch(url, accept="*/*"):
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    with urlopen(request, timeout=20) as response:
        body = response.read(MAX_DOWNLOAD + 1)
        if len(body) > MAX_DOWNLOAD:
            raise ValueError("Source response exceeds the download limit")
        return body, response.headers.get_content_type()


def image_type(body):
    # Do not replace a cached photograph with an HTML provider error page.
    if body.startswith(b"\xff\xd8\xff") and body.endswith(b"\xff\xd9"):
        return "image/jpeg"
    if body.startswith(b"\x89PNG\r\n\x1a\n") and b"IEND" in body[-20:]:
        return "image/png"
    raise ValueError("Source did not return a complete JPEG or PNG")


def quantity(item, target):
    value = (item or {}).get("value")
    unit = (item or {}).get("unitCode", "")
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    if target == "fahrenheit":
        if unit.endswith("degC"):
            return round(value * 9 / 5 + 32)
        if unit.endswith("degF"):
            return round(value)
    if target == "mph":
        conversions = {"km_h-1": 0.621371, "m_s-1": 2.236936, "kn": 1.150779, "mi_h-1": 1}
        for suffix, multiplier in conversions.items():
            if unit.endswith(suffix):
                return round(value * multiplier)
    if target == "percent" and unit.endswith(":percent") and 0 <= value <= 100:
        return round(value)
    return None


def wind_direction(item):
    value = (item or {}).get("value")
    if value is None:
        return None
    return ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"][int((value % 360) / 22.5 + 0.5) % 16]


class Dashboard:
    def __init__(self, config, cache_dir):
        self.config = config
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.stop = threading.Event()
        self.started_at = timestamp()
        self.started_monotonic = time.monotonic()
        self.live_camera = copy.deepcopy(config.get("live_camera"))
        if self.live_camera is not None:
            live = self.live_camera
            if not isinstance(live, dict) or not isinstance(live.get("id"), str) or not re.fullmatch(r"[a-z0-9-]+", live["id"]):
                raise ValueError("Live camera must have a lowercase camera ID")
            if not isinstance(live.get("url"), str):
                raise ValueError("Live camera URL must be a string")
            source = urlsplit(live.get("url", ""))
            if source.scheme != "https" or source.netloc != LIVE_HOST or not source.path.endswith(".m3u8") or source.fragment:
                raise ValueError("Live camera must use an HTTPS HLS playlist on the approved Sinclair host")
            for key in ("name", "region", "attribution", "source_page"):
                if not isinstance(live.get(key), str) or not live[key].strip():
                    raise ValueError(f"Live camera requires {key}")
            attribution_page = urlsplit(live["source_page"])
            if attribution_page.scheme != "https" or not attribution_page.hostname or attribution_page.username or attribution_page.password:
                raise ValueError("Live camera attribution page must use HTTPS")
        self.cameras = {}
        for camera in config["cameras"]:
            camera_id = camera["id"]
            if not re.fullmatch(r"[a-z0-9-]+", camera_id) or camera_id in self.cameras:
                raise ValueError("Camera IDs must be unique lowercase letters, digits and hyphens")
            if urlsplit(camera["url"]).scheme != "https":
                raise ValueError("Camera source URLs must use HTTPS")
            if camera["refresh_seconds"] < 60:
                raise ValueError("Camera refresh intervals must be at least 60 seconds")
            state = {**camera, "available": False, "version": None, "last_fetched_at": None,
                     "last_changed_at": None, "error": None, "failures": 0, "fetch_count": 0,
                     "body": None, "content_type": None, "display_body": None, "display_version": None}
            self._restore_camera(state)
            self.cameras[camera_id] = state
        self.weather = self._restore_json("weather", {"available": False})
        if self.weather.get("station") != config.get("weather_station", "KPDX"):
            self.weather = {"available": False}
        self.alerts = self._restore_json("alerts", {"available": False, "items": []})
        self.source_point = f"{config['location']['latitude']},{config['location']['longitude']}"
        if self.alerts.get("source_point") != self.source_point:
            self.alerts = {"available": False, "items": []}
        for state in (self.weather, self.alerts):
            state.update(error=None, failures=0, fetch_count=0)

    def _restore_json(self, name, default):
        try:
            value = json.loads((self.cache_dir / f"{name}.json").read_text("utf-8"))
            return value if isinstance(value, dict) else default
        except (OSError, ValueError):
            return default

    def _write_json(self, name, value):
        target = self.cache_dir / f"{name}.json"
        temporary = target.with_suffix(".tmp")
        temporary.write_text(json.dumps(value), "utf-8")
        temporary.replace(target)

    def _restore_camera(self, state):
        try:
            metadata = self._restore_json(state["id"], {})
            if metadata.get("source_url") != state["url"]:
                return
            body = (self.cache_dir / f"{state['id']}.image").read_bytes()
            content_type = image_type(body)
            self._check_placeholder(body)
            if hashlib.sha256(body).hexdigest()[:16] != metadata.get("version"):
                return
            for key in ("version", "last_fetched_at", "last_changed_at"):
                state[key] = metadata[key]
            display_body = self._photo(body, state)
            state.update(body=body, available=True, content_type="image/jpeg" if state.get("photo_crop") else content_type, display_body=display_body,
                         display_version=hashlib.sha256(display_body).hexdigest()[:16])
        except (OSError, ValueError, KeyError):
            pass

    def _check_placeholder(self, body):
        if hashlib.sha256(body).hexdigest() in self.config.get("known_invalid_image_hashes", []):
            raise ValueError("Provider returned a known camera-unavailable placeholder")

    def _photo(self, body, camera):
        crop = camera.get("photo_crop")
        if not crop:
            return body
        # Camera providers add fixed metadata strips around the actual 320x240 scene.
        # Preserve the raw image on disk; serve only the scene in the kiosk.
        from PIL import Image
        with Image.open(io.BytesIO(body)) as image:
            if list(image.size) != crop["expected_size"]:
                raise ValueError("Camera image dimensions changed; the scene crop needs review")
            left, top, right, bottom = crop["box"]
            if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height):
                raise ValueError("Camera scene crop is outside the source image")
            photo = image.crop((left, top, right, bottom)).convert("RGB")
            output = io.BytesIO()
            photo.save(output, format="JPEG", quality=92)
            return output.getvalue()

    def refresh_camera(self, camera_id):
        camera = self.cameras[camera_id]
        source_url = camera["url"]
        if camera.get("cache_bust"):
            separator = "&" if "?" in source_url else "?"
            source_url += f"{separator}nocache={int(time.time() // camera['refresh_seconds'])}"
        body, _ = fetch(source_url, "image/jpeg,image/png")
        content_type = image_type(body)
        self._check_placeholder(body)
        display_body = self._photo(body, camera)
        version = hashlib.sha256(body).hexdigest()[:16]
        checked_at = timestamp()
        with self.lock:
            changed_at = checked_at if version != camera["version"] else camera["last_changed_at"]
        target = self.cache_dir / f"{camera_id}.image"
        temporary = target.with_suffix(".tmp")
        temporary.write_bytes(body)
        temporary.replace(target)
        self._write_json(camera_id, {"source_url": camera["url"], "version": version,
                                    "last_fetched_at": checked_at, "last_changed_at": changed_at})
        with self.lock:
            camera.update(body=body, version=version, content_type="image/jpeg" if camera.get("photo_crop") else content_type, available=True,
                          display_body=display_body, display_version=hashlib.sha256(display_body).hexdigest()[:16],
                          last_fetched_at=checked_at, last_changed_at=changed_at, error=None, failures=0)
            camera["fetch_count"] += 1

    def refresh_weather(self):
        station = self.config.get("weather_station", "KPDX")
        body, _ = fetch(f"https://api.weather.gov/stations/{station}/observations/latest", "application/geo+json")
        properties = json.loads(body)["properties"]
        observation_time = properties.get("timestamp")
        if not observation_time or not math.isfinite(age(observation_time)):
            raise ValueError("Weather source returned an invalid observation timestamp")
        value = {"available": True, "temperature_f": quantity(properties.get("temperature"), "fahrenheit"),
                 "relative_humidity_percent": quantity(properties.get("relativeHumidity"), "percent"),
                 "dewpoint_f": quantity(properties.get("dewpoint"), "fahrenheit"),
                 "wind_mph": quantity(properties.get("windSpeed"), "mph"),
                 "wind_direction": wind_direction(properties.get("windDirection")),
                 "description": properties.get("textDescription") or "Conditions unavailable",
                 "observed_at": observation_time, "last_fetched_at": timestamp(),
                 "station": station, "station_label": self.config.get("weather_station_label", station),
                 "source_label": "NWS", "attribution": "National Weather Service · " + self.config.get("weather_station_label", station),
                 "error": None, "failures": 0}
        self._write_json("weather", value)
        with self.lock:
            value["fetch_count"] = self.weather.get("fetch_count", 0) + 1
            self.weather = value

    def refresh_alerts(self):
        url = f"https://api.weather.gov/alerts/active?point={self.source_point}"
        body, _ = fetch(url, "application/geo+json")
        data = json.loads(body)
        if not isinstance(data.get("features"), list):
            raise ValueError("Alert source returned an invalid response")
        items = []
        for feature in data["features"]:
            p = feature["properties"]
            if any(p.get(key) and not math.isfinite(age(p[key])) for key in ("ends", "expires")):
                raise ValueError("Alert source returned an invalid expiration timestamp")
            items.append({"id": feature.get("id"), "event": p.get("event"), "severity": p.get("severity"),
                          "headline": p.get("headline"), "expires": p.get("expires"),
                          "ends": p.get("ends"), "description": p.get("description")})
        order = {"Extreme": 0, "Severe": 1, "Moderate": 2, "Minor": 3, "Unknown": 4}
        items.sort(key=lambda item: order.get(item["severity"], 4))
        value = {"available": True, "items": items, "source_point": self.source_point,
                 "last_fetched_at": timestamp(), "error": None, "failures": 0}
        self._write_json("alerts", value)
        with self.lock:
            value["fetch_count"] = self.alerts.get("fetch_count", 0) + 1
            self.alerts = value

    def _worker(self, kind, camera_id=None):
        interval = self.cameras[camera_id]["refresh_seconds"] if camera_id else 300
        while not self.stop.is_set():
            try:
                if kind == "camera":
                    self.refresh_camera(camera_id)
                elif kind == "weather":
                    self.refresh_weather()
                else:
                    self.refresh_alerts()
                delay = interval
            except Exception as error:
                with self.lock:
                    state = self.cameras[camera_id] if camera_id else getattr(self, kind)
                    state["error"] = "Source temporarily unavailable"
                    state["failures"] += 1
                    delay = min(1800, 60 * 2 ** min(state["failures"] - 1, 5))
                LOG.warning("%s fetch failed (%s): %s", camera_id or kind, type(error).__name__, error)
            self.stop.wait(delay)

    def start(self):
        for camera_id in self.cameras:
            threading.Thread(target=self._worker, args=("camera", camera_id), daemon=True).start()
        for kind in ("weather", "alerts"):
            threading.Thread(target=self._worker, args=(kind,), daemon=True).start()

    def snapshot(self):
        with self.lock:
            cameras = []
            for state in self.cameras.values():
                value = {k: v for k, v in state.items() if k not in ("body", "display_body", "display_version", "content_type", "url", "photo_crop")}
                value["version"] = state.get("display_version") or state["version"]
                value["stale"] = age(state["last_fetched_at"]) > max(180, state["refresh_seconds"] * 3)
                value["image_url"] = f"/api/cameras/{state['id']}/image?v={value['version']}" if state["available"] else None
                # Byte changes are evidence of a changed image, not an authoritative capture time.
                value["unchanged_seconds"] = round(age(state["last_changed_at"])) if state["last_changed_at"] else None
                cameras.append(value)
            weather = copy.deepcopy(self.weather)
            weather["stale"] = age(weather.get("last_fetched_at")) > 900 or age(weather.get("observed_at")) > 7200
            alerts = copy.deepcopy(self.alerts)
            alerts["stale"] = age(alerts.get("last_fetched_at")) > 900
            # Keep expired alerts out of an offline cached display.
            alerts["items"] = [item for item in alerts.get("items", [])
                               if all(not item.get(key) or age(item[key]) == 0 for key in ("ends", "expires"))]
            return {"generated_at": timestamp(), "location": self.config["location"], "cameras": cameras,
                    "live_camera": copy.deepcopy(self.live_camera),
                    "weather": weather, "alerts": alerts,
                    "system": {"started_at": self.started_at, "uptime_seconds": round(time.monotonic() - self.started_monotonic)}}

    def image(self, camera_id):
        with self.lock:
            state = self.cameras.get(camera_id)
            if not state or not state["available"]:
                return None
            return state.get("display_body") or state["body"], state["content_type"], state.get("display_version") or state["version"]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = unquote(urlsplit(self.path).path)
        if path in ("/api/dashboard", "/api/health"):
            state = self.server.dashboard.snapshot()
            if path == "/api/health":
                state = {"ok": True, "generated_at": state["generated_at"], "system": state["system"],
                         "camera_count": len(state["cameras"]),
                         "available_cameras": sum(camera["available"] for camera in state["cameras"])}
            return self.respond(json.dumps(state).encode(), "application/json", cache="no-store")
        match = re.fullmatch(r"/api/cameras/([a-z0-9-]+)/image", path)
        if match:
            result = self.server.dashboard.image(match[1])
            if result is None:
                return self.respond(b"Image is not available yet", "text/plain", status=503, cache="no-store")
            body, content_type, version = result
            etag = f'"{version}"'
            if self.headers.get("If-None-Match") == etag:
                return self.respond(b"", content_type, status=304, etag=etag, cache="no-cache")
            return self.respond(body, content_type, etag=etag, cache="no-cache")
        files = {"/": ("index.html", "text/html; charset=utf-8"),
                 "/index.html": ("index.html", "text/html; charset=utf-8"),
                 "/styles.css": ("styles.css", "text/css; charset=utf-8"),
                 "/app.js": ("app.js", "text/javascript; charset=utf-8"),
                 "/vendor/hls.light.min.js": ("vendor/hls.light.min.js", "text/javascript; charset=utf-8")}
        if path in files:
            filename, content_type = files[path]
            try:
                return self.respond((ROOT / "web" / filename).read_bytes(), content_type, cache="no-cache")
            except OSError:
                return self.respond(b"Dashboard asset unavailable", "text/plain", status=503)
        return self.respond(b"Not found", "text/plain", status=404)

    def respond(self, body, content_type, status=200, cache="no-store", etag=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", f"default-src 'self'; img-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self' https://{LIVE_HOST}; media-src 'self' blob: https://{LIVE_HOST}; worker-src 'none'; object-src 'none'; frame-ancestors 'self'")
        if etag:
            self.send_header("ETag", etag)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, format_string, *args):
        # Polling and image requests are frequent; log only HTTP errors.
        if len(args) > 1 and str(args[1]).startswith(("4", "5")):
            LOG.info("HTTP %s", format_string % args)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8765, type=int)
    parser.add_argument("--config", default=str(ROOT / "cameras.json"))
    parser.add_argument("--cache-dir", default=str(ROOT / "cache"))
    args = parser.parse_args()
    log_dir = ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    handler = RotatingFileHandler(log_dir / "server.log", maxBytes=512 * 1024, backupCount=2)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    LOG.addHandler(handler)
    LOG.setLevel(logging.INFO)
    config = json.loads(Path(args.config).read_text("utf-8"))
    dashboard = Dashboard(config, args.cache_dir)
    httpd = ThreadingHTTPServer((args.host, args.port), Handler)
    httpd.daemon_threads = True
    httpd.dashboard = dashboard
    dashboard.start()
    LOG.info("Dashboard listening on %s:%s", args.host, args.port)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        dashboard.stop.set()
        httpd.server_close()


if __name__ == "__main__":
    main()
