"""Camera configuration, validated image caching and provider outage detection."""
import copy
import hashlib
import io
import logging
import math
import re
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from PIL import Image

import feeds

LOG = logging.getLogger("weather-kiosk")
LIVE_HOST = "d237lhmlzpreh2.cloudfront.net"

MAX_CAMERA_PIXELS = 4096 * 2304


def cache_time(value):
    if not isinstance(value, str):
        return None
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.tzinfo is not None and stamp <= datetime.now(timezone.utc) + timedelta(minutes=5):
            return value
    except (ValueError, OverflowError):
        pass
    return None


def image_type(body):
    # Do not replace a cached photograph with an HTML provider error page.
    if body.startswith(b"\xff\xd8\xff") and body.endswith(b"\xff\xd9"):
        return "image/jpeg"
    if body.startswith(b"\x89PNG\r\n\x1a\n") and b"IEND" in body[-20:]:
        return "image/png"
    raise ValueError("Source did not return a complete JPEG or PNG")


class ProviderUnavailableError(ValueError):
    """A valid image file containing a provider's unavailable-camera card."""


def tripcheck_scene_unavailable(scene):
    """Recognize provider cards by their layout, never by darkness alone."""
    from PIL import ImageStat
    width, height = scene.size
    if width < 160 or height < 120:
        return False
    gray = scene.convert("L")
    histogram = gray.histogram()
    total = width * height
    channels = ImageStat.Stat(scene)
    mean = sum(value * count for value, count in enumerate(histogram)) / total
    if (mean <= 3 or mean >= 252) and max(channels.mean) - min(channels.mean) <= 2 and max(channels.stddev) <= 0.75:
        return True
    # The PBOT outage card is white paper with two dark, centrally placed lines.
    # Require the text layout as well as white margins so snow/whiteout is not
    # classified merely because the scene is bright.
    if sum(histogram[242:]) / total >= 0.94 and 0.003 <= sum(histogram[:80]) / total <= 0.06:
        ink = gray.point(lambda value: 255 if value < 80 else 0)
        bounds = ink.getbbox()
        if bounds and (bounds[0] >= width * 0.12 and bounds[2] <= width * 0.88
                       and bounds[1] >= height * 0.22 and bounds[3] <= height * 0.72):
            rows = ink.getprojection()[1]
            bands = []
            start = None
            for index, present in enumerate([*rows, 0]):
                if present and start is None:
                    start = index
                elif not present and start is not None:
                    if bands and start - bands[-1][1] <= 2:
                        bands[-1] = (bands[-1][0], index)
                    else:
                        bands.append((start, index))
                    start = None
            if (len(bands) == 2 and all(height * 0.02 <= end - start <= height * 0.12 for start, end in bands)
                    and height * 0.01 <= bands[1][0] - bands[0][1] <= height * 0.1):
                return True
    # ODOT's blank pane retains its logo and lower label. Inspect the interior,
    # excluding those overlays; actual dark roads still contain texture/lights.
    core = scene.crop((width // 10, int(height * 0.13), width - width // 10, height - int(height * 0.13)))
    core_histogram = core.convert("L").histogram()
    mode = max(range(256), key=core_histogram.__getitem__)
    uniform = sum(core_histogram[max(0, mode - 3):min(256, mode + 4)]) / (core.width * core.height)
    if not 32 <= mode <= 224 or uniform < 0.995:
        return False
    channels = ImageStat.Stat(core).mean
    if max(channels) - min(channels) > 3:
        return False
    # Require the provider-overlay pattern too. An unlit black view, or a flat
    # natural view without these overlays, is kept instead of guessing an outage.
    logo = gray.crop((0, 0, width // 4, height // 4)).histogram()
    label = gray.crop((width // 2, int(height * 0.85), width, height)).histogram()
    return (sum(logo[min(256, mode + 40):]) > width * height * 0.001
            and sum(label[min(256, mode + 25):]) > width * height * 0.0005)



class CameraMixin:
    def _init_cameras(self, config):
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
            if not re.fullmatch(r"[a-z0-9-]+", camera_id) or camera_id in self.cameras or camera_id in ("weather", "conditions", "alerts", "weather-history"):
                raise ValueError("Camera IDs must be unique lowercase letters, digits and hyphens")
            if urlsplit(camera["url"]).scheme != "https":
                raise ValueError("Camera source URLs must use HTTPS")
            if camera["refresh_seconds"] < 60:
                raise ValueError("Camera refresh intervals must be at least 60 seconds")
            state = {**camera, "display_changed_at": None, "processed_crop": None, "available": False, "version": None, "last_fetched_at": None,
                     "last_changed_at": None, "error": None, "failures": 0, "fetch_count": 0,
                     "display_unavailable": False, "error_kind": None,
                     "body": None, "content_type": None, "display_body": None, "display_version": None}
            self._restore_camera(state)
            self.cameras[camera_id] = state

    def _restore_camera(self, state):
        try:
            meta = self._restore_json(state["id"], {})
            if meta.get("source_url") != state["url"]:
                return
            path = self.cache_dir / f"{state['id']}.image"
            if path.stat().st_size > feeds.MAX_DOWNLOAD:
                return
            body = path.read_bytes()
            content_type = image_type(body)
            digest = hashlib.sha256(body).hexdigest()
            self._check_placeholder(digest)
            if digest[:16] != meta.get("version"):
                return
            display = self._photo(body, state)
            display_version = hashlib.sha256(display).hexdigest()[:16]
            fetched = cache_time(meta.get("last_fetched_at"))
            changed = cache_time(meta.get("last_changed_at")) or fetched
            scene_changed = changed
            if meta.get("display_version") == display_version:
                scene_changed = cache_time(meta.get("display_changed_at")) or changed
            state.update(body=body, available=True, version=digest[:16], last_fetched_at=fetched,
                         last_changed_at=changed, display_changed_at=scene_changed,
                         content_type="image/jpeg" if state.get("photo_crop") else content_type,
                         processed_crop=copy.deepcopy(state.get("photo_crop")),
                         display_body=display, display_version=display_version)
            if meta.get("display_unavailable") is True:
                self._mark_camera_unavailable(state, persist=False)
        except ProviderUnavailableError:
            self._mark_camera_unavailable(state, persist=False)
        except (OSError, ValueError, KeyError, SyntaxError, Image.DecompressionBombError):
            # A damaged record must not prevent an unattended offline boot.
            pass

    def _check_placeholder(self, digest):
        if digest in self.config.get("known_invalid_image_hashes", []):
            raise ProviderUnavailableError("Provider returned a known camera-unavailable placeholder")

    def _mark_camera_unavailable(self, camera, persist=True):
        with self.lock:
            camera.update(display_unavailable=True, error_kind="provider-unavailable", error="Camera temporarily unavailable")
        if persist and camera.get("body") is not None:
            metadata = self._restore_json(camera["id"], {})
            if (metadata.get("source_url") == camera["url"] and metadata.get("version") == camera["version"]
                    and not metadata.get("display_unavailable")):
                metadata["display_unavailable"] = True
                try:
                    self._write_json(camera["id"], metadata)
                except OSError:
                    LOG.warning("Could not persist %s unavailable status; last good image retained", camera["id"])

    def _photo(self, body, camera):
        crop = camera.get("photo_crop")
        # Even uncropped sources must decode before replacing the last good photo.
        with Image.open(io.BytesIO(body)) as image:
            if image.format not in ("JPEG", "PNG") or image.width * image.height > MAX_CAMERA_PIXELS:
                raise ValueError("Invalid or oversized camera image")
            if not crop:
                image.load()
                return body
            if list(image.size) != crop["expected_size"]:
                raise ValueError("Camera image dimensions changed; the scene crop needs review")
            left, top, right, bottom = crop["box"]
            if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height):
                raise ValueError("Camera scene crop is outside the source image")
            photo = image.crop((left, top, right, bottom)).convert("RGB")
            if urlsplit(camera["url"]).hostname == "tripcheck.com" and tripcheck_scene_unavailable(photo):
                raise ProviderUnavailableError("Provider returned an unavailable or blank camera scene")
            output = io.BytesIO()
            photo.save(output, format="JPEG", quality=92)
            return output.getvalue()

    def refresh_camera(self, camera_id):
        camera = self.cameras[camera_id]
        source_url = camera["url"]
        if camera.get("cache_bust"):
            separator = "&" if "?" in source_url else "?"
            bucket = 60 if camera.get("display_unavailable") else camera["refresh_seconds"]
            source_url += f"{separator}nocache={int(time.time() // bucket)}"
        body, _ = feeds.fetch(source_url, "image/jpeg,image/png")
        digest = hashlib.sha256(body).hexdigest()
        version = digest[:16]
        same_raw = body == camera["body"]
        crop = camera.get("photo_crop")
        same_crop = camera["processed_crop"] == crop
        try:
            self._check_placeholder(digest)
            if same_raw and same_crop:
                display_body, display_version = camera["display_body"], camera["display_version"]
                content_type = camera["content_type"]
            else:
                content_type = image_type(body)
                display_body = self._photo(body, camera)
                display_version = hashlib.sha256(display_body).hexdigest()[:16] if crop else version
                if crop:
                    content_type = "image/jpeg"
        except ProviderUnavailableError:
            self._mark_camera_unavailable(camera)
            raise
        checked_at = feeds.timestamp()
        changed_at = (camera["last_changed_at"] if same_raw else None) or checked_at
        scene_changed = (camera["display_changed_at"] if display_version == camera["display_version"] else None) or checked_at
        target = self.cache_dir / f"{camera_id}.image"
        if not same_raw or not target.is_file():
            temporary = target.with_suffix(".image.tmp")
            temporary.write_bytes(body)
            temporary.replace(target)
        metadata = {"source_url": camera["url"], "version": version, "last_fetched_at": checked_at,
                    "last_changed_at": changed_at, "display_unavailable": False,
                    "display_version": display_version, "display_changed_at": scene_changed}
        self._write_json(camera_id, metadata)
        with self.lock:
            camera.update(body=body, version=version, content_type=content_type, available=True,
                          display_body=display_body, display_version=display_version,
                          processed_crop=copy.deepcopy(crop), display_changed_at=scene_changed,
                          display_unavailable=False, error_kind=None,
                          last_fetched_at=checked_at, last_changed_at=changed_at, error=None, failures=0)
            camera["fetch_count"] += 1

    def _camera_snapshot(self):
        cameras = []
        for state in self.cameras.values():
            value = {k: v for k, v in state.items() if k not in (
                "body", "display_body", "display_version", "content_type", "url", "photo_crop", "processed_crop")}
            value["version"] = state["display_version"] or state["version"]
            value["stale"] = feeds.age(state["last_fetched_at"]) > max(180, state["refresh_seconds"] * 3)
            value["image_url"] = (f"/api/cameras/{state['id']}/image?v={value['version']}"
                                  if state["available"] and not state.get("display_unavailable") else None)
            elapsed = feeds.age(state["display_changed_at"])
            value["unchanged_seconds"] = round(elapsed) if math.isfinite(elapsed) else None
            cameras.append(value)
        return cameras

    def image(self, camera_id):
        with self.lock:
            state = self.cameras.get(camera_id)
            if not state or not state["available"] or state.get("display_unavailable"):
                return None
            return state.get("display_body") or state["body"], state["content_type"], state.get("display_version") or state["version"]
