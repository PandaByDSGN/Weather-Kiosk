"""Shared transport limits, cache timestamps and logging for kiosk feeds."""
import logging
import math
from datetime import datetime, timezone
from urllib.request import Request, urlopen


MAX_DOWNLOAD = 8 * 1024 * 1024
USER_AGENT = "WeatherKiosk/0.1 (personal Portland-area weather display)"
LOG = logging.getLogger("weather-kiosk")


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def age(value):
    if not isinstance(value, str) or not value:
        return math.inf
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return max(0, (datetime.now(timezone.utc) - parsed).total_seconds())
    except (ValueError, TypeError, OverflowError):
        return math.inf


def fetch(url, accept="*/*"):
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    with urlopen(request, timeout=20) as response:
        body = response.read(MAX_DOWNLOAD + 1)
        if len(body) > MAX_DOWNLOAD:
            raise ValueError("Source response exceeds the download limit")
        return body, response.headers.get_content_type()
