#!/usr/bin/env python3
"""Small camera and NWS cache for a Raspberry Pi kiosk."""

import argparse
import copy
import json
import logging
from logging.handlers import RotatingFileHandler
import math
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
from urllib.error import HTTPError, URLError

from camera_feeds import CameraMixin, LIVE_HOST, ProviderUnavailableError
from diagnostics import Diagnostics
from feeds import LOG, timestamp
from snapshots import SnapshotMixin, SnapshotError, SNAPSHOT_PAGE_SIZE, SNAPSHOT_MAX_BYTES
from weather import WeatherMixin

ROOT = Path(__file__).resolve().parent
REFRESH_COOLDOWN = 30


def retry_delay(error, failures):
    if isinstance(error, ProviderUnavailableError):
        return 60
    # A restored hotspot should recover promptly even after a long DNS outage.
    if isinstance(error, (URLError, TimeoutError, ConnectionError)) and not isinstance(error, HTTPError):
        return 60
    return min(1800, 60 * 2 ** min(failures - 1, 5))


class Dashboard(CameraMixin, SnapshotMixin, WeatherMixin):
    def __init__(self, config, cache_dir):
        self.config = config
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.stop = threading.Event()
        self.started_at = timestamp()
        self.started_monotonic = time.monotonic()
        self._init_cameras(config)
        self._init_weather(config)
        self._init_snapshots(ROOT)
        self.diagnostics = Diagnostics()
        self.source_events = {f"camera:{camera_id}": threading.Event() for camera_id in self.cameras}
        self.source_events.update({kind: threading.Event() for kind in ("weather", "conditions", "alerts")})
        self.refresh_generation = 0
        self.refresh_pending = set()
        self.last_refresh_request = None
        self.refresh_status = {"requested_at": None, "completed_at": None, "in_progress": False}

    def request_refresh(self):
        with self.lock:
            now = time.monotonic()
            remaining = (REFRESH_COOLDOWN - (now - self.last_refresh_request)
                         if self.last_refresh_request is not None else 0)
            if self.refresh_pending or remaining > 0:
                return {"accepted": False, "retry_after_seconds": max(1, math.ceil(remaining))}
            self.last_refresh_request = now
            self.refresh_generation += 1
            self.refresh_pending = set(self.source_events)
            self.refresh_status = {"requested_at": timestamp(), "completed_at": None, "in_progress": True}
            for event in self.source_events.values():
                event.set()
            return {"accepted": True, "requested_at": self.refresh_status["requested_at"],
                    "cooldown_seconds": REFRESH_COOLDOWN}

    def close(self):
        self.stop.set()
        for event in self.source_events.values():
            event.set()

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

    def _worker(self, kind, camera_id=None):
        interval = self.cameras[camera_id]["refresh_seconds"] if camera_id else 300
        key = f"camera:{camera_id}" if camera_id else kind
        wake = self.source_events[key]
        while not self.stop.is_set():
            with self.lock:
                wake.clear()
                generation = self.refresh_generation
            try:
                if kind == "camera":
                    self.refresh_camera(camera_id)
                elif kind == "weather":
                    self.refresh_weather()
                elif kind == "conditions":
                    self.refresh_conditions()
                else:
                    self.refresh_alerts()
                delay = interval
            except Exception as error:
                with self.lock:
                    state = self.cameras[camera_id] if camera_id else getattr(self, kind)
                    state["error"] = "Camera temporarily unavailable" if state.get("display_unavailable") else "Source temporarily unavailable"
                    state["failures"] += 1
                    delay = 60 if camera_id and state.get("display_unavailable") else retry_delay(error, state["failures"])
                LOG.warning("%s fetch failed (%s): %s", camera_id or kind, type(error).__name__, error)
            finally:
                with self.lock:
                    if generation == self.refresh_generation and key in self.refresh_pending:
                        self.refresh_pending.remove(key)
                        if not self.refresh_pending:
                            self.refresh_status.update(in_progress=False, completed_at=timestamp())
            if not self.stop.is_set():
                wake.wait(delay)

    def start(self):
        for camera_id in self.cameras:
            threading.Thread(target=self._worker, args=("camera", camera_id), daemon=True).start()
        for kind in ("weather", "conditions", "alerts"):
            threading.Thread(target=self._worker, args=(kind,), daemon=True).start()

    def snapshot(self):
        with self.lock:
            return {"generated_at": timestamp(), "location": self.config["location"], "cameras": self._camera_snapshot(),
                    "live_camera": copy.deepcopy(self.live_camera), **self._weather_snapshot(),
                    "refresh": copy.deepcopy(self.refresh_status),
                    "system": {"started_at": self.started_at, "uptime_seconds": round(time.monotonic() - self.started_monotonic)}}


def web_files():
    files = {"/": ("index.html", "text/html; charset=utf-8"),
             "/index.html": ("index.html", "text/html; charset=utf-8"),
             "/styles.css": ("styles.css", "text/css; charset=utf-8"),
             "/app.js": ("app.js", "text/javascript; charset=utf-8"),
             "/vendor/hls.light.min.js": ("vendor/hls.light.min.js", "text/javascript; charset=utf-8")}
    for name in ("ui", "playback", "gallery", "refresh", "cameras", "weather", "insights"):
        files[f"/{name}.js"] = (f"{name}.js", "text/javascript; charset=utf-8")
    files["/insights.css"] = ("insights.css", "text/css; charset=utf-8")
    conditions = ("clear", "partly-cloudy", "cloudy", "rain", "snow", "fog", "storm")
    for condition in conditions:
        for period in ("day", "night"):
            for folder in ("weather-scenes", "weather-backgrounds"):
                filename = f"{folder}/{condition}-{period}.webp"
                files[f"/{filename}"] = (filename, "image/webp")
    for condition in (*conditions, "haze"):
        for season in ("spring", "summer", "fall", "winter"):
            for period in ("day", "night"):
                filename = f"weather-backgrounds/{condition}-{season}-{period}.webp"
                files[f"/{filename}"] = (filename, "image/webp")
    return files


WEB_FILES = web_files()


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        path = urlsplit(self.path).path
        if path == "/api/snapshots":
            return self.receive_snapshot()
        if path != "/api/refresh":
            return self.respond(b"Not found", "text/plain", status=404)
        origin = self.headers.get("Origin")
        host = self.headers.get("Host")
        if (not host or origin != f"http://{host}" or self.headers.get("X-Kiosk-Refresh") != "1"
                or self.headers.get("Sec-Fetch-Site") not in (None, "same-origin")):
            return self.respond(b"Refresh must be requested from this dashboard", "text/plain", status=403)
        if self.headers.get("Content-Length", "0") != "0" or self.headers.get("Transfer-Encoding"):
            return self.respond(b"Refresh requests must have an empty body", "text/plain", status=400)
        result = self.server.dashboard.request_refresh()
        return self.respond(json.dumps(result).encode(), "application/json", status=202 if result["accepted"] else 429)

    def snapshot_error(self, status, message):
        self.close_connection = True
        return self.respond(json.dumps({"error": message}).encode(), "application/json", status=status)

    def receive_snapshot(self):
        origin = self.headers.get("Origin")
        host = self.headers.get("Host")
        if (not host or origin != f"http://{host}" or self.headers.get("X-Kiosk-Snapshot") != "1"
                or self.headers.get("Sec-Fetch-Site") not in (None, "same-origin")):
            return self.snapshot_error(403, "Snapshots must be saved from this dashboard")
        if self.headers.get("Content-Type", "").strip().lower() != "image/jpeg":
            return self.snapshot_error(415, "Snapshot Content-Type must be image/jpeg")
        lengths = self.headers.get_all("Content-Length", [])
        if self.headers.get("Transfer-Encoding") or len(lengths) > 1:
            return self.snapshot_error(400, "Snapshot requires one exact Content-Length")
        if not lengths:
            return self.snapshot_error(411, "Snapshot Content-Length is required")
        if not re.fullmatch(r"[0-9]+", lengths[0]) or len(lengths[0]) > 10:
            return self.snapshot_error(400, "Snapshot Content-Length is invalid")
        length = int(lengths[0])
        if length <= 0:
            return self.snapshot_error(400, "Snapshot JPEG is empty")
        if length > SNAPSHOT_MAX_BYTES:
            return self.snapshot_error(413, "Snapshot must be no larger than 4 MiB")
        camera_id = self.headers.get("X-Camera-Id", "")
        dashboard = self.server.dashboard
        if not dashboard.snapshot_camera_exists(camera_id):
            return self.snapshot_error(400, "Snapshot camera is not configured on this kiosk")
        if not dashboard.snapshot_uploads.acquire(blocking=False):
            return self.snapshot_error(429, "Another snapshot is being saved; please try again")
        previous_timeout = self.connection.gettimeout()
        failure = None
        try:
            self.connection.settimeout(10)
            body = self.rfile.read(length)
            if len(body) != length:
                raise SnapshotError(400, "Snapshot body does not match its Content-Length")
            result = dashboard.save_snapshot(camera_id, body)
        except TimeoutError:
            failure = SnapshotError(408, "Snapshot upload timed out; please try again")
        except OSError:
            failure = SnapshotError(400, "Snapshot upload was interrupted; please try again")
        except SnapshotError as error:
            failure = error
        finally:
            dashboard.snapshot_uploads.release()
            self.connection.settimeout(previous_timeout)
        if failure is not None:
            return self.snapshot_error(failure.status, str(failure))
        return self.respond(json.dumps(result).encode(), "application/json", status=201)

    def do_GET(self):
        request = urlsplit(self.path)
        path = unquote(request.path)
        if path == "/api/diagnostics":
            report = self.server.dashboard.diagnostics.read()
            if report is None:
                return self.respond(b'{"error":"Check pending"}', "application/json", status=503)
            return self.respond(json.dumps(report).encode(), "application/json")
        if path == "/api/storage":
            try:
                usage = self.server.dashboard.archive_usage()
            except SnapshotError as error:
                return self.snapshot_error(error.status, str(error))
            return self.respond(json.dumps(usage).encode(), "application/json")
        if path == "/api/snapshots":
            try:
                if len(request.query) > 2048:
                    raise ValueError("Query is too long")
                query = parse_qs(request.query, keep_blank_values=True, max_num_fields=4)
                if (set(query) - {"before", "limit"} or len(query.get("before", [])) > 1
                        or ("limit" in query and query["limit"] != [str(SNAPSHOT_PAGE_SIZE)])):
                    raise ValueError("Unknown snapshot page options")
                result = self.server.dashboard.list_snapshots(query.get("before", [None])[0])
                return self.respond(json.dumps(result).encode(), "application/json")
            except ValueError:
                return self.snapshot_error(400, "Snapshot page options are invalid")
            except SnapshotError as error:
                return self.snapshot_error(error.status, str(error))
        if path.startswith("/api/snapshots/"):
            filename, separator, view = path.removeprefix("/api/snapshots/").partition("/")
            if separator and view not in ("view", "thumbnail"):
                return self.respond(b"Snapshot not found", "text/plain", status=404)
            if view == "thumbnail":
                try:
                    result = self.server.dashboard.snapshot_thumbnail(filename)
                except SnapshotError as error:
                    return self.snapshot_error(error.status, str(error))
                if result is None:
                    return self.respond(b"Snapshot preview not found", "text/plain", status=404)
                body, version = result
                etag = f'"{version}"'
                if self.headers.get("If-None-Match") == etag:
                    return self.respond(b"", "image/jpeg", status=304, etag=etag, cache="private, max-age=86400")
                return self.respond(body, "image/jpeg", etag=etag, cache="private, max-age=86400")
            body = self.server.dashboard.saved_snapshot(filename)
            if body is None:
                return self.respond(b"Snapshot not found", "text/plain", status=404)
            return self.respond(body, "image/jpeg", attachment=filename if not view else None)
        if path in ("/api/dashboard", "/api/health"):
            state = self.server.dashboard.snapshot()
            if path == "/api/health":
                state = {"ok": True, "generated_at": state["generated_at"], "system": state["system"],
                         "camera_count": len(state["cameras"]),
                         "available_cameras": sum(camera["available"] and not camera.get("display_unavailable")
                                                  for camera in state["cameras"])}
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
        if path in WEB_FILES:
            filename, content_type = WEB_FILES[path]
            try:
                return self.respond((ROOT / "web" / filename).read_bytes(), content_type, cache="no-cache")
            except OSError:
                return self.respond(b"Dashboard asset unavailable", "text/plain", status=503)
        return self.respond(b"Not found", "text/plain", status=404)

    def respond(self, body, content_type, status=200, cache="no-store", etag=None, attachment=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", f"default-src 'self'; img-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self' https://{LIVE_HOST}; media-src 'self' blob: https://{LIVE_HOST}; worker-src 'none'; object-src 'none'; frame-ancestors 'self'")
        if etag:
            self.send_header("ETag", etag)
        if attachment:
            self.send_header("Content-Disposition", f'attachment; filename="{attachment}"')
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
        dashboard.close()
        httpd.server_close()


if __name__ == "__main__":
    main()
