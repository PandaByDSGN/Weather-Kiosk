"""Original snapshot archive and bounded thumbnail cache."""
import errno
import hashlib
import heapq
import io
import os
import re
import secrets
import threading
from datetime import datetime, timezone

SNAPSHOT_MAX_BYTES = 4 * 1024 * 1024
SNAPSHOT_MAX_WIDTH = 4096
SNAPSHOT_MAX_HEIGHT = 2304
SNAPSHOT_MAX_PIXELS = SNAPSHOT_MAX_WIDTH * SNAPSHOT_MAX_HEIGHT
SNAPSHOT_ARCHIVE_BUDGET = 512 * 1024 * 1024
SNAPSHOT_FILENAME = re.compile(r"(?P<captured>[0-9]{8}T[0-9]{12}Z)-(?P<camera_id>[a-z0-9-]+)-[0-9a-f]{12}\.jpg")
SNAPSHOT_PAGE_SIZE = 12
SNAPSHOT_THUMBNAIL_SIZE = (320, 180)
SNAPSHOT_THUMBNAIL_MAX_BYTES = 128 * 1024
SNAPSHOT_THUMBNAIL_CACHE_BYTES = 16 * 1024 * 1024
SNAPSHOT_THUMBNAIL_CACHE_FILES = 256
SNAPSHOT_THUMBNAIL_FILENAME = re.compile(r"[0-9a-f]{64}\.jpg")


class SnapshotError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def snapshot_filename_details(filename):
    match = SNAPSHOT_FILENAME.fullmatch(filename) if isinstance(filename, str) else None
    if not match:
        return None
    try:
        captured = datetime.strptime(match["captured"], "%Y%m%dT%H%M%S%fZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return None
    return {"camera_id": match["camera_id"], "captured_at": captured.isoformat()}


def validate_snapshot_jpeg(body):
    if not body or len(body) > SNAPSHOT_MAX_BYTES:
        raise SnapshotError(413, "Snapshot must be a JPEG no larger than 4 MiB")
    if not body.startswith(b"\xff\xd8\xff") or not body.endswith(b"\xff\xd9"):
        raise SnapshotError(400, "Snapshot is not a complete JPEG")
    from PIL import Image, UnidentifiedImageError
    try:
        with Image.open(io.BytesIO(body)) as image:
            if image.format != "JPEG":
                raise SnapshotError(400, "Snapshot must contain a JPEG image")
            width, height = image.size
            # Opening reads headers; enforce decoded-memory limits before loading pixels.
            if (width <= 0 or height <= 0 or width > SNAPSHOT_MAX_WIDTH or height > SNAPSHOT_MAX_HEIGHT
                    or width * height > SNAPSHOT_MAX_PIXELS):
                raise SnapshotError(413, "Snapshot dimensions exceed the kiosk limit of 4096 by 2304 pixels")
            image.load()
    except Image.DecompressionBombError:
        raise SnapshotError(413, "Snapshot dimensions exceed the kiosk limit") from None
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        raise SnapshotError(400, "Snapshot is not a valid complete JPEG") from None



class SnapshotMixin:
    def _init_snapshots(self, root):
        self.snapshot_dir = root / "snapshots"
        self.snapshot_lock = threading.Lock()
        self.snapshot_uploads = threading.BoundedSemaphore(1)
        self.snapshot_thumbnail_dir = self.cache_dir / "snapshot-thumbnails"
        self.snapshot_thumbnail_lock = threading.Lock()


    def archive_usage(self):
        """Use the same accounting for the Gallery meter and the save limit."""
        with self.snapshot_lock:
            if self.snapshot_dir.is_symlink():
                raise SnapshotError(503, "Snapshot archive is unavailable")
            try:
                used = self._archive_bytes()
            except FileNotFoundError:
                used = 0
            except OSError:
                raise SnapshotError(503, "Cannot read snapshot storage") from None
            return {"used_bytes": used, "limit_bytes": SNAPSHOT_ARCHIVE_BUDGET,
                    "remaining_bytes": max(0, SNAPSHOT_ARCHIVE_BUDGET - used)}

    def _archive_bytes(self):
        with os.scandir(self.snapshot_dir) as entries:
            return sum(entry.stat(follow_symlinks=False).st_size for entry in entries
                       if entry.is_file(follow_symlinks=False))

    def snapshot_camera_exists(self, camera_id):
        return (camera_id in self.cameras or bool(self.live_camera and
                camera_id in (self.live_camera["id"], "downtown-live")))

    def save_snapshot(self, camera_id, body):
        if not isinstance(camera_id, str) or not self.snapshot_camera_exists(camera_id):
            raise SnapshotError(400, "Snapshot camera is not configured on this kiosk")
        validate_snapshot_jpeg(body)
        with self.snapshot_lock:
            target = None
            created = False
            try:
                if self.snapshot_dir.is_symlink():
                    raise SnapshotError(503, "Snapshot archive is unavailable")
                self.snapshot_dir.mkdir(parents=True, exist_ok=True)
                used = self._archive_bytes()
                if used + len(body) > SNAPSHOT_ARCHIVE_BUDGET:
                    raise SnapshotError(507, "Snapshot archive is full; existing snapshots have been preserved")
                for _ in range(5):
                    captured = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
                    filename = f"{captured}-{camera_id}-{secrets.token_hex(6)}.jpg"
                    target = self.snapshot_dir / filename
                    try:
                        with target.open("xb") as output:
                            created = True
                            output.write(body)
                            output.flush()
                            os.fsync(output.fileno())
                        return {"filename": filename, "url": f"/api/snapshots/{filename}"}
                    except FileExistsError:
                        continue
                raise SnapshotError(503, "Could not allocate a unique snapshot filename; please try again")
            except OSError as error:
                if created and target is not None:
                    try:
                        target.unlink()
                    except OSError:
                        pass
                if error.errno in (errno.ENOSPC, errno.EDQUOT):
                    raise SnapshotError(507, "Snapshot archive has no free space; existing snapshots have been preserved") from None
                raise SnapshotError(503, "Snapshot could not be saved to the kiosk archive") from None

    def _snapshot_file_info(self, filename):
        if not snapshot_filename_details(filename) or self.snapshot_dir.is_symlink():
            return None
        try:
            target = self.snapshot_dir / filename
            if target.is_symlink() or not target.is_file():
                return None
            metadata = target.stat()
            if not 5 <= metadata.st_size <= SNAPSHOT_MAX_BYTES:
                return None
            with target.open("rb") as source:
                if source.read(3) != b"\xff\xd8\xff":
                    return None
                source.seek(-2, os.SEEK_END)
                if source.read(2) != b"\xff\xd9":
                    return None
            return target, metadata
        except OSError:
            return None

    def saved_snapshot(self, filename):
        with self.snapshot_lock:
            info = self._snapshot_file_info(filename)
            if info is None:
                return None
            try:
                with info[0].open("rb") as source:
                    body = source.read(SNAPSHOT_MAX_BYTES + 1)
                return (body if len(body) <= SNAPSHOT_MAX_BYTES and body.startswith(b"\xff\xd8\xff")
                        and body.endswith(b"\xff\xd9") else None)
            except OSError:
                return None

    def list_snapshots(self, before=None):
        if before is not None and not snapshot_filename_details(before):
            raise SnapshotError(400, "Snapshot page cursor is invalid")
        items = []
        cursor = before
        with self.snapshot_lock:
            if self.snapshot_dir.is_symlink():
                raise SnapshotError(503, "Snapshot archive is unavailable")
            try:
                # Keep only the next page of names in memory. Read JPEG markers only
                # for those candidates, never decode the archive during a listing.
                while len(items) <= SNAPSHOT_PAGE_SIZE:
                    with os.scandir(self.snapshot_dir) as entries:
                        names = heapq.nlargest(SNAPSHOT_PAGE_SIZE + 1 - len(items),
                            (entry.name for entry in entries if SNAPSHOT_FILENAME.fullmatch(entry.name)
                             and (cursor is None or entry.name < cursor) and entry.is_file(follow_symlinks=False)))
                    if not names:
                        break
                    for filename in names:
                        if self._snapshot_file_info(filename) is None:
                            continue
                        details = snapshot_filename_details(filename)
                        camera_id = details["camera_id"]
                        camera = self.cameras.get(camera_id)
                        if camera is None and self.live_camera and camera_id in (self.live_camera["id"], "downtown-live"):
                            camera = self.live_camera
                        name = (camera or {}).get("name")
                        if not isinstance(name, str) or not name.strip():
                            name = camera_id.replace("-", " ").title()
                        url = f"/api/snapshots/{filename}"
                        items.append({"filename": filename, **details, "camera_name": name,
                                      "url": url, "thumbnail_url": f"{url}/thumbnail", "view_url": f"{url}/view"})
                    cursor = names[-1]
            except FileNotFoundError:
                pass
            except OSError:
                raise SnapshotError(503, "Snapshot archive could not be read; please try again") from None
        more = len(items) > SNAPSHOT_PAGE_SIZE
        items = items[:SNAPSHOT_PAGE_SIZE]
        return {"items": items, "next_cursor": items[-1]["filename"] if more else None}

    def _cache_snapshot_thumbnail(self, target, body):
        temporary = None
        try:
            if self.snapshot_thumbnail_dir.is_symlink() or target.is_symlink():
                return
            self.snapshot_thumbnail_dir.mkdir(parents=True, exist_ok=True)
            # This is disposable cache only; originals in snapshots/ are never removed.
            if target.exists():
                target.unlink()
            files = [path for path in self.snapshot_thumbnail_dir.iterdir() if path.is_file() and not path.is_symlink()]
            used = sum(path.stat().st_size for path in files)
            count = len(files)
            disposable = sorted((path for path in files if SNAPSHOT_THUMBNAIL_FILENAME.fullmatch(path.name)),
                                key=lambda path: path.stat().st_mtime_ns)
            for path in disposable:
                if used + len(body) <= SNAPSHOT_THUMBNAIL_CACHE_BYTES and count < SNAPSHOT_THUMBNAIL_CACHE_FILES:
                    break
                size = path.stat().st_size
                path.unlink()
                used -= size
                count -= 1
            if used + len(body) > SNAPSHOT_THUMBNAIL_CACHE_BYTES or count >= SNAPSHOT_THUMBNAIL_CACHE_FILES:
                return
            temporary = self.snapshot_thumbnail_dir / f".{target.stem}-{secrets.token_hex(4)}.tmp"
            temporary.write_bytes(body)
            temporary.replace(target)
        except OSError:
            # Viewing still works if the regenerable thumbnail cache cannot be written.
            pass
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass

    def snapshot_thumbnail(self, filename):
        if not self.snapshot_thumbnail_lock.acquire(timeout=2):
            raise SnapshotError(503, "Snapshot previews are busy; please try again")
        try:
            with self.snapshot_lock:
                info = self._snapshot_file_info(filename)
                if info is None:
                    return None
                _, metadata = info
            fingerprint = f"thumbnail-v1:{filename}:{metadata.st_size}:{metadata.st_mtime_ns}"
            version = hashlib.sha256(fingerprint.encode()).hexdigest()
            target = self.snapshot_thumbnail_dir / f"{version}.jpg"
            if not self.snapshot_thumbnail_dir.is_symlink() and not target.is_symlink():
                try:
                    with target.open("rb") as source:
                        body = source.read(SNAPSHOT_THUMBNAIL_MAX_BYTES + 1)
                    if (len(body) <= SNAPSHOT_THUMBNAIL_MAX_BYTES and body.startswith(b"\xff\xd8\xff")
                            and body.endswith(b"\xff\xd9")):
                        return body, version
                except OSError:
                    pass
            # Share the upload's decoder slot so viewing and saving cannot cause
            # several full-size JPEG decoders to run together on the 1 GB Pi.
            if not self.snapshot_uploads.acquire(timeout=2):
                raise SnapshotError(503, "A snapshot is being saved; please try the preview again")
            try:
                original = self.saved_snapshot(filename)
                if original is None:
                    return None
                from PIL import Image, UnidentifiedImageError
                try:
                    with Image.open(io.BytesIO(original)) as image:
                        width, height = image.size
                        if (image.format != "JPEG" or width > SNAPSHOT_MAX_WIDTH or height > SNAPSHOT_MAX_HEIGHT
                                or width * height > SNAPSHOT_MAX_PIXELS):
                            return None
                        # JPEG draft mode decodes a reduced-resolution image first.
                        image.draft("RGB", SNAPSHOT_THUMBNAIL_SIZE)
                        image.thumbnail(SNAPSHOT_THUMBNAIL_SIZE, Image.Resampling.LANCZOS)
                        output = io.BytesIO()
                        image.convert("RGB").save(output, format="JPEG", quality=78)
                        body = output.getvalue()
                except (Image.DecompressionBombError, UnidentifiedImageError, OSError, SyntaxError, ValueError):
                    return None
                self._cache_snapshot_thumbnail(target, body)
                return body, version
            finally:
                self.snapshot_uploads.release()
        finally:
            self.snapshot_thumbnail_lock.release()
