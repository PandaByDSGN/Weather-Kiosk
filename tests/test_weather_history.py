"""Offline tests for report validity, fallback, and bounded station history."""

from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import URLError

from kiosk_fixtures import config, json_response
import server
import feeds
import weather


class WeatherHistoryTests(unittest.TestCase):
    def setUp(self):
        cache = tempfile.TemporaryDirectory()
        self.addCleanup(cache.cleanup)
        self.cache = Path(cache.name)
        self.cfg = config()
        self.dashboard = server.Dashboard(self.cfg, self.cache)
        self.now = datetime.now(timezone.utc)
        logs = patch.object(server.LOG, "warning")
        logs.start()
        self.addCleanup(logs.stop)

    def at(self, minutes):
        return (self.now + timedelta(minutes=minutes)).isoformat()

    def nws(self, minutes=0, temp=52, humidity=45, dewpoint=40, **changes):
        properties = {"timestamp": self.at(minutes), "textDescription": "Cloudy",
                      "temperature": {"unitCode": "wmoUnit:degF", "value": temp},
                      "relativeHumidity": {"unitCode": "wmoUnit:percent", "value": humidity},
                      "dewpoint": {"unitCode": "wmoUnit:degF", "value": dewpoint}}
        return json_response({"properties": {**properties, **changes}})

    def refresh(self, *args, **kwargs):
        with patch.object(feeds, "fetch", return_value=self.nws(*args, **kwargs)):
            self.dashboard.refresh_weather()
        return self.dashboard.snapshot()["weather"]

    def one_failed_poll(self, source, responses):
        event = self.dashboard.source_events[source]
        with patch.object(feeds, "fetch", side_effect=responses), \
             patch.object(event, "wait", side_effect=lambda delay: self.dashboard.stop.set()):
            self.dashboard._worker(source)
        self.dashboard.stop.clear()

    def test_one_hour_changes_use_nearest_report_not_fetch_time_and_survive_restart(self):
        self.refresh(-74, 40, 66, 35)
        self.refresh(-58, 45, 63, 37)
        self.refresh(-30, 50, 50, 42)
        self.refresh(0, 49, 51, 37)
        report = server.Dashboard(self.cfg, self.cache).snapshot()["weather"]
        self.assertEqual(report["temperature_change_1h_f"], 4)
        self.assertEqual(report["humidity_change_1h_pct"], -12)
        self.assertEqual(report["dewpoint_change_1h_f"], 0)
        self.assertEqual(report["temperature_high_24h_f"], 50)
        self.assertEqual(report["temperature_low_24h_f"], 40)
        self.assertEqual(report["history_samples_24h"], 4)
        self.assertNotIn("samples", report)

    def test_no_fabricated_trend_when_missing_or_stale(self):
        first = self.refresh(-80, 44)
        self.assertIsNone(first["temperature_high_24h_f"])
        self.assertIsNone(first["temperature_low_24h_f"])
        self.assertEqual(self.refresh(-20)["temperature_change_1h_f"], 8)
        self.dashboard.weather["last_fetched_at"] = self.at(-16)
        self.assertTrue(self.dashboard.snapshot()["weather"]["stale"])
        self.assertIsNone(self.dashboard.snapshot()["weather"]["temperature_change_1h_f"])
        self.assertIsNone(self.refresh(0)["temperature_change_1h_f"])

    def test_change_tolerance_includes_both_boundaries(self):
        for minutes, expected in ((-76, None), (-75, 2), (-45, 2), (-44, None)):
            with self.subTest(minutes=minutes):
                row = {"observed_at": self.at(minutes), "station": "KPDX", "temperature_f": 0}
                history = weather.WeatherHistory({"KPDX"}, {"samples": [row]})
                report = {**row, "observed_at": self.at(0), "temperature_f": 2, "stale": False}
                self.assertEqual(history.summary(report)["temperature_change_1h_f"], expected)

    def test_identical_times_are_deduplicated_and_corrections_replace_previous_value(self):
        self.refresh(-60, 44)
        self.assertEqual(self.refresh(-60, 44)["history_samples_24h"], 1)
        with patch.object(self.dashboard, "_write_json", wraps=self.dashboard._write_json) as writes:
            self.refresh(timestamp=self.at(-60).replace("+00:00", "Z"), temp=44)
        self.assertEqual([call.args[0] for call in writes.call_args_list], ["weather"])
        self.refresh(-60, 46)
        report = self.refresh(0, 50)
        self.assertEqual(report["history_samples_24h"], 2)
        self.assertEqual(report["temperature_low_24h_f"], 46)
        self.assertEqual(report["temperature_change_1h_f"], 4)

    def test_only_current_station_and_valid_recent_history_contribute(self):
        cfg = {**self.cfg, "weather_primary_source": "odot-fremont"}
        row = {"station": "KPDX", "observed_at": self.at(-60), "temperature_f": 55}
        invalid = [{"station": weather.ODOT_STATION, "temperature_f": 70}, {"observed_at": self.at(-1445)},
                   {"observed_at": self.at(8)}, {"temperature_f": "90"}, {"station": []},
                   {"temperature_f": float("nan")}, {"observed_at": "invalid"}]
        saved = [None, row, *({**row, **change} for change in invalid)]
        self.dashboard._write_json("weather-history", {"samples": saved})
        self.dashboard = server.Dashboard(cfg, self.cache)
        with patch.object(feeds, "fetch", side_effect=[URLError("offline"), self.nws()]):
            self.dashboard.refresh_weather()
        report = self.dashboard.snapshot()["weather"]
        self.assertEqual((report["temperature_high_24h_f"], report["temperature_change_1h_f"]), (55, -3))
        self.assertEqual(report["history_samples_24h"], 2)
        self.assertIsNone(report["humidity_change_1h_pct"])
        self.assertIsNone(report["dewpoint_change_1h_f"])

    def test_history_is_capped_and_pruned_by_time(self):
        rows = [{"station": "KPDX", "observed_at": self.at(-minute), "temperature_f": 50}
                for minute in range(7, 0, -1)]
        with patch.object(weather, "HISTORY_LIMIT", 4):
            history = weather.WeatherHistory({"KPDX"}, {"samples": rows})
            history.record({"station": "KPDX", "observed_at": self.at(0), "temperature_f": 51})
        self.assertEqual([row["observed_at"] for row in history.export()["samples"]],
                         [self.at(-3), self.at(-2), self.at(-1), self.at(0)])
        later = self.now + timedelta(hours=25)
        with patch.object(weather, "datetime", wraps=datetime) as clock:
            clock.now.return_value = later
            self.assertEqual(history.summary({"station": "KPDX", "stale": True})["history_samples_24h"], 0)

    def test_history_write_failure_does_not_hide_weather_and_is_retried(self):
        save = self.dashboard._write_json

        def fail_history(name, value):
            if name == "weather-history":
                raise OSError("disk full")
            save(name, value)

        with patch.object(self.dashboard, "_write_json", side_effect=fail_history):
            self.assertEqual(self.refresh()["temperature_f"], 52)
        self.assertTrue((self.cache / "weather.json").is_file())
        self.assertFalse((self.cache / "weather-history.json").exists())
        self.refresh()
        history = json.loads((self.cache / "weather-history.json").read_text(encoding="utf-8"))
        self.assertEqual(len(history["samples"]), 1)

    def test_future_and_wrong_station_nws_readings_are_rejected_before_cache_selection(self):
        self.refresh(-15, 44)
        for bad in (self.nws(1440), self.nws(station="https://api.weather.gov/stations/KHIO")):
            self.one_failed_poll("weather", [bad, URLError("METAR offline")])
            self.assertEqual(self.dashboard.weather["temperature_f"], 44)
        self.assertEqual(self.refresh(0, 48)["temperature_f"], 48)

    def test_invalid_cached_weather_and_alerts_do_not_block_recovery(self):
        self.refresh()
        for field, value in (("observed_at", self.at(1440)), ("station", []), ("last_fetched_at", 9),
                             ("source_label", "ODOT"), ("temperature_f", "NaN")):
            with self.subTest(field=field):
                self.dashboard._write_json("weather", {**self.dashboard.weather, field: value})
                self.dashboard._write_json("alerts", {"available": True, "source_point": self.dashboard.source_point,
                                                       "last_fetched_at": self.at(0), "items": [{"ends": 20}]})
                self.dashboard = server.Dashboard(self.cfg, self.cache)
                state = self.dashboard.snapshot()
                self.assertFalse(state["weather"]["available"])
                self.assertFalse(state["alerts"]["available"])
                self.assertEqual(self.refresh()["temperature_f"], 52)

    def test_failed_alert_poll_immediately_invalidates_a_recent_clear_or_active_result(self):
        for items in ([], [{"id": "active", "properties": {"headline": "Rain", "expires": self.at(30)}}]):
            with patch.object(feeds, "fetch", return_value=json_response({"features": items})):
                self.dashboard.refresh_alerts()
            self.assertFalse(self.dashboard.snapshot()["alerts"]["stale"])
            self.one_failed_poll("alerts", [URLError("offline")])
            alerts = self.dashboard.snapshot()["alerts"]
            self.assertTrue(alerts["stale"])
            self.assertEqual(len(alerts["items"]), len(items))

    def test_stale_or_incomplete_pdx_cannot_evict_a_current_fremont_report(self):
        self.dashboard = server.Dashboard({**self.cfg, "weather_primary_source": "odot-fremont"}, self.cache)
        bridge = {"temperature_f": 40, "dewpoint_f": 33, "relative_humidity_percent": 71,
                  "station": weather.ODOT_STATION, "source_label": "ODOT", "observed_at": self.at(-1)}
        with patch.object(feeds, "fetch", return_value=(b"", "")), \
             patch.object(weather, "parse_odot_observation", return_value=bridge):
            self.dashboard.refresh_weather()
        original = (self.cache / "weather.json").read_bytes()
        for response in (self.nws(-720), self.nws(0, humidity=None)):
            self.one_failed_poll("weather", [URLError("ODOT offline"), response, URLError("METAR offline")])
            report = self.dashboard.snapshot()["weather"]
            self.assertTrue(report["stale"])
            self.assertEqual(report["station"], weather.ODOT_STATION)
            self.assertEqual((self.cache / "weather.json").read_bytes(), original)

    def test_simultaneous_pdx_workers_share_raw_bytes_and_parse_independently(self):
        barrier = threading.Barrier(2)

        def run(task):
            barrier.wait(timeout=5)
            task()

        with patch.object(feeds, "fetch", return_value=self.nws()) as fetch, ThreadPoolExecutor(2) as pool:
            list(pool.map(run, [self.dashboard.refresh_weather, self.dashboard.refresh_conditions]))
            self.assertEqual(fetch.call_count, 1)
            self.dashboard.refresh_weather()
            self.assertEqual(fetch.call_count, 2)
        self.assertEqual(self.dashboard.weather["temperature_f"], 52)
        self.assertEqual(self.dashboard.conditions["description"], "Cloudy")
        self.assertNotIn("temperature_f", self.dashboard.conditions)

    def test_sky_and_measurements_share_metar_but_only_sky_accepts_missing_readings(self):
        observed = self.now.strftime("%Y.%m.%d %H%M")
        metar = f"Portland (KPDX) 45-35N\nDate / {observed} UTC\nSky conditions: clear\n"
        with patch.object(feeds, "fetch", side_effect=[self.nws(humidity=None, textDescription=None),
                                                       (metar.encode(), "text/plain")]) as fetch:
            self.dashboard.refresh_conditions()
            self.dashboard.refresh_weather()
            self.assertEqual(fetch.call_count, 2)
        self.assertEqual(self.dashboard.conditions["description"], "clear")
        self.assertEqual(self.dashboard.weather["source_label"], "NWS")
        self.assertIsNone(self.dashboard.weather["relative_humidity_percent"])

    def test_shared_download_expires_in_five_seconds(self):
        with patch.object(feeds, "fetch", side_effect=[self.nws(), self.nws(textDescription="Fog")]) as fetch, \
             patch.object(weather.time, "monotonic", side_effect=[0, 6, 6]):
            self.dashboard.refresh_weather()
            self.dashboard.refresh_conditions()
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(self.dashboard.conditions["description"], "Fog")

    def test_inflight_failure_is_shared_once_and_a_new_attempt_can_recover(self):
        started = threading.Event()
        waiting = threading.Event()

        class SignalWait(Future):
            def result(self):
                waiting.set()
                return super().result(timeout=5)

        def offline(*_):
            started.set()
            self.assertTrue(waiting.wait(5))
            raise URLError("offline")

        request = ("https://example.invalid/KPDX", "application/geo+json")
        with patch.object(weather, "Future", SignalWait), patch.object(feeds, "fetch", side_effect=offline) as fetch, \
             ThreadPoolExecutor(1) as pool:
            reading = pool.submit(self.dashboard._fetch_measurements, *request)
            self.assertTrue(started.wait(5))
            with self.assertRaises(URLError):
                self.dashboard._fetch_sky(*request)
            with self.assertRaises(URLError):
                reading.result(timeout=5)
            self.assertEqual(fetch.call_count, 1)
            fetch.side_effect = None
            fetch.return_value = self.nws()
            self.assertEqual(self.dashboard._fetch_sky(*request), self.nws())
            self.assertEqual(fetch.call_count, 2)


if __name__ == "__main__":
    unittest.main()
