"""Weather station selection, independent airport sky reports, and NWS alerts."""

import copy
import json
import math
import re
import threading
import time
from concurrent.futures import Future
from datetime import datetime, timedelta, timezone

import feeds
from odot_weather import ODOT_WEATHER_URL, STATION_CODE as ODOT_STATION, parse_odot_observation


MAX_OBSERVATION_AGE = 7200
ODOT_MAX_OBSERVATION_AGE = 1800
CLOCK_SKEW = timedelta(minutes=5)
HISTORY_WINDOW = timedelta(hours=24)
HISTORY_LIMIT = 1440  # One report per minute per station.
TREND_TOLERANCE = timedelta(minutes=15)
MEASUREMENTS = ("temperature_f", "relative_humidity_percent", "dewpoint_f")


def _time(value):
    if not isinstance(value, str):
        raise ValueError("Missing timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Timestamp must include a time zone")
    return parsed.astimezone(timezone.utc)


def _report_time(value):
    observed = _time(value)
    if observed > datetime.now(timezone.utc) + CLOCK_SKEW:
        raise ValueError("Report time is in the future")
    return observed


def _valid_time(value):
    try:
        _report_time(value)
        return True
    except (ValueError, OverflowError):
        return False


def _number(value):
    try:
        return type(value) in (float, int) and math.isfinite(value)
    except OverflowError:
        return False


def quantity(item, target):
    if not isinstance(item, dict):
        return None
    value = item.get("value")
    unit = item.get("unitCode")
    if not _number(value) or not isinstance(unit, str):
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
    value = item.get("value") if isinstance(item, dict) else None
    if not _number(value):
        return None
    return ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"][int((value % 360) / 22.5 + 0.5) % 16]


def complete_observation(value):
    return all(_number(value.get(key)) for key in MEASUREMENTS)


def observation_priority(value):
    observed = _report_time(value.get("observed_at"))
    recent = (datetime.now(timezone.utc) - observed).total_seconds() <= MAX_OBSERVATION_AGE
    # Prefer a recent complete report over a newer report with missing readings.
    # Once a complete report is stale, prefer the freshest available observation.
    return recent, recent and complete_observation(value), observed


def nws_observation(station, include_measurements=True, *, fetch=None):
    """Parse one NWS station report for either measurements or sky conditions."""
    if fetch is None:
        fetch = feeds.fetch
    body, _ = fetch(f"https://api.weather.gov/stations/{station}/observations/latest", "application/geo+json")
    properties = json.loads(body)["properties"]
    observation_time = properties.get("timestamp")
    _report_time(observation_time)
    site = properties.get("stationId") or properties.get("station")
    if site and (not isinstance(site, str) or site.rstrip("/").split("/")[-1].upper() != station.upper()):
        raise ValueError("Weather source returned a different station")
    description = properties.get("textDescription")
    value = {"description": description if isinstance(description, str) and description else "Conditions unavailable",
             "observed_at": observation_time, "source_label": "NWS"}
    if include_measurements:
        value.update(temperature_f=quantity(properties.get("temperature"), "fahrenheit"),
                     relative_humidity_percent=quantity(properties.get("relativeHumidity"), "percent"),
                     dewpoint_f=quantity(properties.get("dewpoint"), "fahrenheit"),
                     wind_mph=quantity(properties.get("windSpeed"), "mph"),
                     wind_direction=wind_direction(properties.get("windDirection")))
    return value


def condition_observation_time(value):
    description = value.get("description")
    if (not isinstance(description, str) or not description.strip()
            or description.strip().lower() in ("conditions unavailable", "unknown", "local conditions", "local observations")):
        raise ValueError("Weather source returned no sky conditions")
    return _report_time(value["observed_at"])


def metar_observation(station, require_measurements=True, *, fetch=None):
    """Read the independent NWS decoded METAR feed for the same airport."""
    if fetch is None:
        fetch = feeds.fetch
    body, _ = fetch(f"https://tgftp.nws.noaa.gov/data/observations/metar/decoded/{station}.TXT", "text/plain")
    text = body.decode("utf-8")
    if not re.search(r"\(" + re.escape(station) + r"\)\s", text.partition("\n")[0]):
        raise ValueError("METAR source returned a different station")
    match = re.search(r"/ (\d{4}\.\d{2}\.\d{2} \d{4}) UTC", text)
    if not match:
        raise ValueError("METAR source returned no observation timestamp")
    observed = datetime.strptime(match[1], "%Y.%m.%d %H%M").replace(tzinfo=timezone.utc)
    if observed > datetime.now(timezone.utc) + CLOCK_SKEW:
        raise ValueError("METAR source returned a future observation timestamp")
    descriptions = re.findall(r"^(?:Sky conditions|Weather): (.+)", text, re.MULTILINE)
    conditions = {"description": ", ".join(item.strip() for item in descriptions) or "Conditions unavailable",
                  "observed_at": observed.isoformat(), "source_label": "NWS METAR"}
    if not require_measurements:
        return conditions

    def reading(pattern):
        match = re.search(pattern, text, re.MULTILINE)
        return float(match[1]) if match else None

    temperature = reading(r"^Temperature: (-?\d+(?:\.\d+)?) F\b")
    dewpoint = reading(r"^Dew Point: (-?\d+(?:\.\d+)?) F\b")
    humidity = reading(r"^Relative Humidity: (\d+(?:\.\d+)?)%")
    if temperature is None or dewpoint is None or humidity is None or not 0 <= humidity <= 100:
        raise ValueError("METAR source returned incomplete weather readings")
    speed = reading(r"^Wind: .*?at (\d+(?:\.\d+)?) MPH\b")
    if re.search(r"^Wind: Calm\b", text, re.MULTILINE | re.IGNORECASE):
        speed = 0
    direction = reading(r"^Wind: .*?\((\d+(?:\.\d+)?) degrees\)")
    return {**conditions, "temperature_f": round(temperature), "dewpoint_f": round(dewpoint),
            "relative_humidity_percent": round(humidity), "wind_mph": round(speed) if speed is not None else None,
            "wind_direction": wind_direction({"value": direction})}


def _measurements_valid(sample):
    if any(sample.get(key) is not None and not _number(sample[key]) for key in MEASUREMENTS):
        return False
    humidity = sample.get("relative_humidity_percent")
    return humidity is None or 0 <= humidity <= 100


class WeatherHistory:
    """Keep one set of measurements per station and UTC observation time."""

    def __init__(self, stations, saved):
        self.stations = {station: {} for station in stations}
        now = datetime.now(timezone.utc)
        rows = saved.get("samples")
        if isinstance(rows, list):
            for row in rows[-HISTORY_LIMIT * len(stations):]:
                self._insert(row, now)
        self._prune(now)

    def _insert(self, row, now):
        if not isinstance(row, dict) or not isinstance(row.get("station"), str):
            return False
        entries = self.stations.get(row["station"])
        if entries is None or not _measurements_valid(row):
            return False
        try:
            observed = _time(row.get("observed_at"))
        except (ValueError, OverflowError):
            return False
        if not now - HISTORY_WINDOW <= observed <= now + CLOCK_SKEW:
            return False
        values = {key: row.get(key) for key in MEASUREMENTS}
        if all(value is None for value in values.values()) or entries.get(observed) == values:
            return False
        entries[observed] = values
        return True

    def _prune(self, now):
        earliest, latest = now - HISTORY_WINDOW, now + CLOCK_SKEW
        for entries in self.stations.values():
            for index, observed in enumerate(sorted(entries, reverse=True)):
                if index >= HISTORY_LIMIT or not earliest <= observed <= latest:
                    del entries[observed]

    def record(self, row):
        now = datetime.now(timezone.utc)
        if not self._insert(row, now):
            return False
        self._prune(now)
        return True

    def export(self):
        return {"samples": [
            {"station": station, "observed_at": observed.isoformat(), **values}
            for station, entries in self.stations.items()
            for observed, values in entries.items()
        ]}

    def summary(self, weather):
        now = datetime.now(timezone.utc)
        entries = self.stations.get(weather.get("station"), {})
        earliest, latest = now - HISTORY_WINDOW, now + CLOCK_SKEW
        target = None if weather["stale"] else _time(weather["observed_at"]) - timedelta(hours=1)
        temperatures = []
        previous = {}
        nearest = TREND_TOLERANCE
        for observed, row in entries.items():
            if not earliest <= observed <= latest:
                continue
            if row["temperature_f"] is not None:
                temperatures.append(row["temperature_f"])
            if target is not None and abs(observed - target) <= nearest:
                nearest = abs(observed - target)
                previous = row

        def change(key):
            if previous.get(key) is not None and weather.get(key) is not None:
                return weather[key] - previous[key]
            return None

        return {"temperature_change_1h_f": change("temperature_f"),
                "humidity_change_1h_pct": change("relative_humidity_percent"),
                "dewpoint_change_1h_f": change("dewpoint_f"),
                "temperature_high_24h_f": max(temperatures) if len(temperatures) > 1 else None,
                "temperature_low_24h_f": min(temperatures) if len(temperatures) > 1 else None,
                "history_samples_24h": len(temperatures)}


class _AirportDownload:
    """Share a single raw response with the other worker for up to five seconds."""

    def __init__(self):
        self.lock = threading.Lock()
        self.pending = None
        self.completed = 0

    def get(self, consumer, fetch, url, accept):
        request = (fetch, url, accept)
        with self.lock:
            other = self.pending
            if (other is not None and self.consumer != consumer and self.request == request
                    and (not other.done() or time.monotonic() - self.completed <= 5)):
                self.pending = None
            else:
                other = None
                self.pending = download = Future()
                self.request, self.consumer = request, consumer
        # Let both workers see the same in-flight failure without caching errors.
        # Never hold the dashboard or download lock while waiting for the network.
        if other is not None:
            return other.result()
        try:
            response = fetch(url, accept)
        except Exception as error:
            with self.lock:
                if self.pending is download:
                    self.pending = None
                download.set_exception(error)
            raise
        with self.lock:
            if self.pending is download:
                if len(response[0]) <= 256 * 1024:
                    self.completed = time.monotonic()
                else:
                    self.pending = None
            download.set_result(response)
        return response


def _valid_alert(item):
    if not isinstance(item, dict):
        return False
    for key in ("event", "headline", "severity", "description", "id"):
        if item.get(key) is not None and not isinstance(item[key], str):
            return False
    try:
        for key in ("ends", "expires"):
            if item.get(key) is not None:
                _time(item[key])  # Expiration can legitimately be far in the future.
    except (ValueError, OverflowError):
        return False
    return True


def _valid_weather_cache(weather, stations):
    station = weather.get("station")
    if (not isinstance(station, str) or station not in stations or weather.get("available") is not True
            or not _valid_time(weather.get("last_fetched_at")) or not _valid_time(weather.get("observed_at"))
            or not _measurements_valid(weather)):
        return False
    if weather.get("wind_mph") is not None and not _number(weather["wind_mph"]):
        return False
    if station == ODOT_STATION:
        return weather.get("source_label") == "ODOT" and complete_observation(weather)
    return weather.get("source_label") in ("NWS", "NWS METAR")


class WeatherMixin:
    """Weather workers and their view of the dashboard's cache and state."""

    def _init_weather(self, config):
        self.weather_primary_source = config.get("weather_primary_source", "nws")
        if self.weather_primary_source not in ("nws", "odot-fremont"):
            raise ValueError("Weather primary source must be nws or odot-fremont")
        self._airport_downloads = {"application/geo+json": _AirportDownload(), "text/plain": _AirportDownload()}
        station = config.get("weather_station", "KPDX")
        odot = self.weather_primary_source == "odot-fremont"
        allowed_stations = {station, ODOT_STATION} if odot else {station}
        self.weather = self._restore_json("weather", {})
        if _valid_weather_cache(self.weather, allowed_stations):
            self.weather["fallback_active"] = odot and self.weather["station"] != ODOT_STATION
            self.weather["primary_station_label"] = "Fremont Bridge" if odot else config.get("weather_station_label", station)
        else:
            self.weather = {"available": False}
        self._history = WeatherHistory(allowed_stations, self._restore_json("weather-history", {}))
        self._history_dirty = self._history.record(self.weather)
        self.conditions = self._restore_json("conditions", {})
        try:
            if (self.conditions.get("available") is not True or self.conditions.get("station") != station
                    or self.conditions.get("source_label") not in ("NWS", "NWS METAR")):
                raise ValueError("Unrecognized sky report")
            _report_time(self.conditions.get("last_fetched_at"))
            condition_observation_time(self.conditions)
        except (KeyError, ValueError, OverflowError):
            self.conditions = {"available": False}
        self.alerts = self._restore_json("alerts", {})
        self.source_point = f"{config['location']['latitude']},{config['location']['longitude']}"
        if (self.alerts.get("available") is not True or self.alerts.get("source_point") != self.source_point
                or not _valid_time(self.alerts.get("last_fetched_at"))
                or not isinstance(self.alerts.get("items"), list)
                or not all(_valid_alert(item) for item in self.alerts["items"])):
            self.alerts = {"available": False, "items": []}
        for state in (self.weather, self.conditions, self.alerts):
            state.update(error=None, failures=0, fetch_count=0)

    def _fetch_measurements(self, url, accept):
        return self._airport_downloads[accept].get("weather", feeds.fetch, url, accept)

    def _fetch_sky(self, url, accept):
        return self._airport_downloads[accept].get("conditions", feeds.fetch, url, accept)

    def refresh_weather(self):
        if self.weather_primary_source == "odot-fremont":
            try:
                # TripCheck serves JSON at a .js URL and rejects Accept:
                # application/json; accept its normal map-asset content type.
                body, _ = feeds.fetch(ODOT_WEATHER_URL)
                value = parse_odot_observation(body)
                if feeds.age(value["observed_at"]) > ODOT_MAX_OBSERVATION_AGE:
                    raise ValueError("Fremont Bridge observation is over 30 minutes old")
                # Preserve a newer report from this station, never compare its
                # timestamp with PDX when deciding to return to the primary.
                with self.lock:
                    if (self.weather.get("available") and self.weather.get("station") == ODOT_STATION
                            and _valid_time(self.weather.get("observed_at"))
                            and _time(self.weather["observed_at"]) > _time(value["observed_at"])):
                        value = copy.deepcopy(self.weather)
                value.update(fallback_active=False, fallback_reason=None)
            except Exception as error:
                feeds.LOG.warning("Fremont Bridge unavailable; trying PDX (%s): %s", type(error).__name__, error)
                value = self._fetch_nws_weather()
                # A failed airport backup must not evict a good bridge reading.
                with self.lock:
                    if (self.weather.get("station") == ODOT_STATION and complete_observation(self.weather)
                            and feeds.age(self.weather.get("observed_at")) <= ODOT_MAX_OBSERVATION_AGE
                            and (feeds.age(value["observed_at"]) > MAX_OBSERVATION_AGE
                                 or not complete_observation(value))):
                        raise ValueError("PDX backup is stale or incomplete; keeping Fremont Bridge report")
                value.update(fallback_active=True, fallback_reason="Fremont Bridge observations unavailable")
            value["primary_station_label"] = "Fremont Bridge"
        else:
            value = self._fetch_nws_weather()
            value.update(fallback_active=False, fallback_reason=None,
                         primary_station_label=value["station_label"])
        value.update(available=True, last_fetched_at=feeds.timestamp(), error=None, failures=0)
        self._write_json("weather", value)
        with self.lock:
            value["fetch_count"] = self.weather.get("fetch_count", 0) + 1
            self.weather = value
            if self._history.record(value):
                self._history_dirty = True
        if self._history_dirty:
            try:
                self._write_json("weather-history", self._history.export())
                self._history_dirty = False
            except OSError as error:
                feeds.LOG.warning("Could not save weather history: %s", error)

    def _fetch_nws_weather(self):
        station = self.config.get("weather_station", "KPDX")
        value = None
        try:
            value = nws_observation(station, fetch=self._fetch_measurements)
        except Exception as error:
            feeds.LOG.warning("NWS observations unavailable; trying METAR (%s): %s", type(error).__name__, error)
        if value is None or feeds.age(value["observed_at"]) > MAX_OBSERVATION_AGE or not complete_observation(value):
            try:
                fallback = metar_observation(station, fetch=self._fetch_measurements)
                if value is None or observation_priority(fallback) > observation_priority(value):
                    value = fallback
            except Exception as error:
                if value is None:
                    raise
                feeds.LOG.warning("METAR fallback unavailable (%s): %s", type(error).__name__, error)
        # Retain a recent complete cached report when a source loses measurements.
        with self.lock:
            previous_time = self.weather.get("observed_at")
            if (self.weather.get("available") and self.weather.get("station") == station and _valid_time(previous_time)
                    and observation_priority(self.weather) > observation_priority(value)):
                value = copy.deepcopy(self.weather)
        value.update(station=station,
                     station_label=self.config.get("weather_station_label", station),
                     attribution="National Weather Service · " + self.config.get("weather_station_label", station))
        return value

    def refresh_conditions(self):
        """Keep the airport's sky report separate from Fremont Bridge measurements."""
        station = self.config.get("weather_station", "KPDX")
        value = None
        try:
            candidate = nws_observation(station, include_measurements=False, fetch=self._fetch_sky)
            condition_observation_time(candidate)
            value = candidate
        except Exception as error:
            feeds.LOG.warning("NWS sky conditions unavailable; trying METAR (%s): %s", type(error).__name__, error)
        if value is None or feeds.age(value["observed_at"]) > MAX_OBSERVATION_AGE:
            try:
                fallback = metar_observation(station, require_measurements=False, fetch=self._fetch_sky)
                fallback_time = condition_observation_time(fallback)
                if value is None or fallback_time > condition_observation_time(value):
                    value = fallback
            except Exception as error:
                if value is None:
                    raise
                feeds.LOG.warning("METAR sky conditions unavailable (%s): %s", type(error).__name__, error)
        with self.lock:
            if (self.conditions.get("available") and self.conditions.get("station") == station
                    and condition_observation_time(self.conditions) > condition_observation_time(value)):
                value = copy.deepcopy(self.conditions)
            fetch_count = self.conditions.get("fetch_count", 0) + 1
        # Do not combine these fields with the primary station's temperature or humidity.
        conditions = {key: value[key] for key in ("description", "observed_at", "source_label")}
        conditions.update(available=True, station=station,
                          station_label=self.config.get("weather_station_label", "PDX airport" if station == "KPDX" else station),
                          last_fetched_at=feeds.timestamp(), error=None, failures=0, fetch_count=fetch_count)
        self._write_json("conditions", conditions)
        with self.lock:
            self.conditions = conditions

    def refresh_alerts(self):
        url = f"https://api.weather.gov/alerts/active?point={self.source_point}"
        body, _ = feeds.fetch(url, "application/geo+json")
        data = json.loads(body)
        if not isinstance(data.get("features"), list):
            raise ValueError("Alert source returned an invalid response")
        items = []
        for feature in data["features"]:
            p = feature["properties"]
            item = {"id": feature.get("id"), "event": p.get("event"), "severity": p.get("severity"),
                    "headline": p.get("headline"), "expires": p.get("expires"),
                    "ends": p.get("ends"), "description": p.get("description")}
            if not _valid_alert(item):
                raise ValueError("Alert source returned invalid details")
            items.append(item)
        order = {"Extreme": 0, "Severe": 1, "Moderate": 2, "Minor": 3, "Unknown": 4}
        items.sort(key=lambda item: order.get(item["severity"], 4))
        value = {"available": True, "items": items, "source_point": self.source_point,
                 "last_fetched_at": feeds.timestamp(), "error": None, "failures": 0}
        self._write_json("alerts", value)
        with self.lock:
            value["fetch_count"] = self.alerts.get("fetch_count", 0) + 1
            self.alerts = value

    def _weather_snapshot(self):
        """Called with the dashboard lock held. Keep history on the server."""
        age = feeds.age
        weather = copy.deepcopy(self.weather)
        observation_limit = ODOT_MAX_OBSERVATION_AGE if weather.get("station") == ODOT_STATION else MAX_OBSERVATION_AGE
        weather["stale"] = (bool(weather.get("error")) or age(weather.get("last_fetched_at")) > 900
                            or age(weather.get("observed_at")) > observation_limit)
        weather.update(self._history.summary(weather))
        conditions = copy.deepcopy(self.conditions)
        conditions["stale"] = (bool(conditions.get("error")) or age(conditions.get("last_fetched_at")) > 900
                               or age(conditions.get("observed_at")) > MAX_OBSERVATION_AGE)
        alerts = copy.deepcopy(self.alerts)
        alerts["stale"] = bool(alerts.get("error")) or age(alerts.get("last_fetched_at")) > 900
        now = datetime.now(timezone.utc)
        alerts["items"] = [item for item in alerts.get("items", [])
                           if all(item.get(key) is None or _time(item[key]) > now for key in ("ends", "expires"))]
        return {"weather": weather, "conditions": conditions, "alerts": alerts}
