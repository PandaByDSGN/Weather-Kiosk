"""Read Fremont Bridge air measurements from ODOT's public RWIS map data."""

import json
import math
import re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo


ODOT_WEATHER_URL = "https://tripcheck.com/Scripts/map/data/RWIS.js"
STATION_CODE = "2RW005"
REPORT_ID = 161
STATION_LATITUDE = 45.53685
STATION_LONGITUDE = -122.68444


def _number_with_unit(value, unit):
    if not isinstance(value, str):
        raise ValueError(f"ODOT measurement must include {unit} units")
    match = re.fullmatch(r"\s*([+-]?\d+(?:\.\d+)?)\s*" + re.escape(unit) + r"\s*", value)
    if not match:
        raise ValueError(f"ODOT measurement has invalid {unit} units")
    number = float(match[1])
    if not math.isfinite(number):
        raise ValueError("ODOT measurement is not finite")
    return number


def _observation_time(value, now):
    if not isinstance(value, str):
        raise ValueError("ODOT observation timestamp is missing")
    match = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4}) (\d{1,2}):(\d{2}) (am|pm)\s*", value, re.IGNORECASE)
    if not match:
        raise ValueError("ODOT observation timestamp is invalid")
    month, day, year, hour, minute = map(int, match.groups()[:5])
    if not 1 <= hour <= 12:
        raise ValueError("ODOT observation timestamp has an invalid hour")
    hour = hour % 12 + (12 if match[6].lower() == "pm" else 0)
    local = datetime(year, month, day, hour, minute)
    zone = ZoneInfo("America/Los_Angeles")
    candidates = set()
    for fold in (0, 1):
        utc = local.replace(tzinfo=zone, fold=fold).astimezone(timezone.utc)
        # Round-tripping rejects the skipped local hour during spring DST changes.
        if utc.astimezone(zone).replace(tzinfo=None) == local:
            candidates.add(utc)
    if not candidates:
        raise ValueError("ODOT observation timestamp falls in a skipped local hour")
    possible = [candidate for candidate in candidates if candidate <= now + timedelta(minutes=5)]
    if not possible:
        raise ValueError("ODOT source returned a future observation timestamp")
    # This feed omits the UTC offset. Once both occurrences of fall's repeated
    # hour are plausible, do not make an old first-hour report look an hour newer.
    # The caller can use its timestamped airport fallback until reports are clear.
    if len(possible) > 1:
        raise ValueError("ODOT observation timestamp is ambiguous during the repeated local hour")
    return possible[0].isoformat()


def parse_odot_observation(body, now=None):
    """Return one complete Fremont Bridge observation, keeping its source time.

    The .js URL currently serves plain JSON. Deliberately do not evaluate or
    salvage JavaScript/HTML error responses if the public feed changes format.
    """
    if now is None:
        now = datetime.now(timezone.utc)
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("ODOT parsing requires a timezone-aware current time")
    now = now.astimezone(timezone.utc)
    try:
        data = json.loads(body)
    except (ValueError, TypeError, UnicodeError) as error:
        raise ValueError("ODOT source did not return valid JSON") from error
    if not isinstance(data, dict) or not isinstance(data.get("features"), list):
        raise ValueError("ODOT source did not return a weather feature list")
    matches = []
    for feature in data["features"]:
        attributes = feature.get("attributes") if isinstance(feature, dict) else None
        if (isinstance(attributes, dict) and attributes.get("station-code") == STATION_CODE
                and type(attributes.get("roadWeatherReportID")) is int
                and attributes["roadWeatherReportID"] == REPORT_ID):
            matches.append(attributes)
    if len(matches) != 1:
        raise ValueError("ODOT Fremont Bridge station is missing or ambiguous")
    station = matches[0]
    if station.get("opStatus") != "Active":
        raise ValueError("ODOT Fremont Bridge station is inactive")
    for key, expected in (("latitude", STATION_LATITUDE), ("longitude", STATION_LONGITUDE)):
        value = station.get(key)
        if (isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or abs(value - expected) > 0.0002):
            raise ValueError("ODOT Fremont Bridge station location changed")
    temperature = _number_with_unit(station.get("currTemp"), "F")
    dewpoint = _number_with_unit(station.get("dewPoint"), "F")
    humidity = _number_with_unit(station.get("humidity"), "%")
    if not 0 <= humidity <= 100:
        raise ValueError("ODOT relative humidity is outside 0–100 percent")
    speed = None
    if station.get("windSpeed"):
        try:
            speed = _number_with_unit(station["windSpeed"], "mph")
            speed = round(speed) if speed >= 0 else None
        except ValueError:
            pass
    direction = station.get("windDirection")
    direction = direction.strip().upper() if isinstance(direction, str) else None
    if direction not in ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"):
        direction = None
    return {"temperature_f": round(temperature), "relative_humidity_percent": round(humidity),
            "dewpoint_f": round(dewpoint), "wind_mph": speed, "wind_direction": direction,
            "description": "Local observations", "observed_at": _observation_time(station.get("updateTime"), now),
            "station": STATION_CODE, "station_label": "Fremont Bridge", "source_label": "ODOT",
            "attribution": "ODOT · Fremont Bridge West"}
