"""Primary station selection, complete PDX fallback, recovery and cache identity."""

import copy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import URLError
from zoneinfo import ZoneInfo

import server
import feeds
import weather as reports
from kiosk_fixtures import config, json_response


class WeatherSourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cfg = {**config(), "weather_primary_source": "odot-fremont", "weather_station_label": "PDX airport"}
        self.dashboard = server.Dashboard(self.cfg, self.temp.name)
        self.now = datetime.now(timezone.utc)
        self.log_patch = patch.object(server.LOG, "warning")
        self.log_patch.start()
        self.addCleanup(self.log_patch.stop)

    def odot(self, minutes=5, **changes):
        observed = (self.now - timedelta(minutes=minutes)).astimezone(ZoneInfo("America/Los_Angeles"))
        attributes = {"roadWeatherReportID": 161, "station-code": "2RW005", "opStatus": "Active",
                      "updateTime": observed.strftime("%m/%d/%Y %I:%M %p").lower(),
                      "currTemp": "52.3F", "dewPoint": "47.3F", "humidity": "83%",
                      "latitude": 45.53685, "longitude": -122.68444, "windDirection": "S", "windSpeed": "6 mph"}
        attributes.update(changes)
        return json.dumps({"features": [{"attributes": attributes}]}).encode(), "application/json"

    def pdx(self, minutes=5, **changes):
        properties = {"timestamp": (self.now - timedelta(minutes=minutes)).isoformat(),
                      "temperature": {"value": 20, "unitCode": "wmoUnit:degC"},
                      "dewpoint": {"value": 10, "unitCode": "wmoUnit:degC"},
                      "relativeHumidity": {"value": 65, "unitCode": "wmoUnit:percent"}}
        properties.update(changes)
        return json_response({"properties": properties})

    def test_complete_current_odot_is_primary_and_does_not_fetch_airport(self):
        with patch.object(feeds, "fetch", return_value=self.odot()) as fetch:
            self.dashboard.refresh_weather()
        fetch.assert_called_once_with(reports.ODOT_WEATHER_URL)
        weather = self.dashboard.snapshot()["weather"]
        self.assertEqual((weather["temperature_f"], weather["relative_humidity_percent"], weather["dewpoint_f"]), (52, 83, 47))
        self.assertEqual((weather["station"], weather["source_label"]), ("2RW005", "ODOT"))
        self.assertEqual(weather["station_label"], "Fremont Bridge")
        self.assertFalse(weather["fallback_active"])
        self.assertFalse(weather["stale"])

    def test_failed_inactive_stale_incomplete_and_future_primary_use_pdx(self):
        bad_responses = (URLError("DNS unavailable"), (b"<html>bad gateway</html>", "text/html"),
                         self.odot(minutes=40), self.odot(humidity=None), self.odot(opStatus="Inactive"),
                         self.odot(minutes=-60))
        for response in bad_responses:
            with self.subTest(response=response), patch.object(feeds, "fetch", side_effect=[response, self.pdx()]) as fetch:
                self.dashboard.refresh_weather()
            weather = self.dashboard.snapshot()["weather"]
            self.assertEqual((weather["temperature_f"], weather["relative_humidity_percent"], weather["dewpoint_f"]), (68, 65, 50))
            self.assertEqual((weather["station"], weather["station_label"], weather["source_label"]), ("KPDX", "PDX airport", "NWS"))
            self.assertTrue(weather["fallback_active"])
            self.assertEqual(weather["primary_station_label"], "Fremont Bridge")
            self.assertFalse(weather["stale"])
            self.assertEqual(fetch.call_count, 2)

    def test_recent_odot_cache_does_not_prevent_explicit_pdx_failover(self):
        with patch.object(feeds, "fetch", return_value=self.odot(minutes=1)):
            self.dashboard.refresh_weather()
        with patch.object(feeds, "fetch", side_effect=[URLError("ODOT unavailable"), self.pdx(minutes=60)]):
            self.dashboard.refresh_weather()
        self.assertEqual(self.dashboard.weather["station"], "KPDX")
        self.assertEqual(self.dashboard.weather["temperature_f"], 68)
        self.assertTrue(self.dashboard.weather["fallback_active"])

    def test_recovered_primary_wins_even_when_cached_pdx_report_is_newer(self):
        with patch.object(feeds, "fetch", side_effect=[URLError("ODOT unavailable"), self.pdx(minutes=1)]):
            self.dashboard.refresh_weather()
        with patch.object(feeds, "fetch", return_value=self.odot(minutes=10)) as fetch:
            self.dashboard.refresh_weather()
        self.assertEqual(self.dashboard.weather["station"], "2RW005")
        self.assertEqual(self.dashboard.weather["temperature_f"], 52)
        self.assertFalse(self.dashboard.weather["fallback_active"])
        self.assertEqual(fetch.call_count, 1)

    def test_pdx_fallback_still_uses_decoded_metar_for_missing_measurements(self):
        observed = (self.now - timedelta(minutes=10)).strftime("%Y.%m.%d %H%M")
        metar = (f"PORTLAND INTERNATIONAL AIRPORT (KPDX) 45-35N\nDate / {observed} UTC\n"
                 "Temperature: 60.1 F\nDew Point: 48.9 F\nRelative Humidity: 66%\n")
        with patch.object(feeds, "fetch", side_effect=[URLError("ODOT unavailable"),
                self.pdx(dewpoint=None, relativeHumidity=None), (metar.encode(), "text/plain")]):
            self.dashboard.refresh_weather()
        self.assertEqual((self.dashboard.weather["temperature_f"], self.dashboard.weather["relative_humidity_percent"],
                          self.dashboard.weather["dewpoint_f"]), (60, 66, 49))
        self.assertEqual(self.dashboard.weather["source_label"], "NWS METAR")
        self.assertTrue(self.dashboard.weather["fallback_active"])

    def test_all_sources_failing_preserves_last_good_data_and_its_actual_time(self):
        with patch.object(feeds, "fetch", return_value=self.odot()):
            self.dashboard.refresh_weather()
        previous = copy.deepcopy(self.dashboard.weather)
        self.dashboard.request_refresh()
        wake = self.dashboard.source_events["weather"]
        with patch.object(feeds, "fetch", side_effect=URLError("offline")), \
             patch.object(wake, "wait", side_effect=lambda delay: self.dashboard.stop.set()):
            self.dashboard._worker("weather")
        for key in ("temperature_f", "relative_humidity_percent", "dewpoint_f", "station", "observed_at", "last_fetched_at", "fetch_count"):
            self.assertEqual(self.dashboard.weather[key], previous[key])
        self.assertIsNotNone(self.dashboard.weather["error"])
        self.assertEqual(self.dashboard.weather["failures"], 1)

    def test_primary_freshness_expires_after_30_minutes_even_after_a_new_download(self):
        with patch.object(feeds, "fetch", return_value=self.odot()):
            self.dashboard.refresh_weather()
        self.dashboard.weather["observed_at"] = (self.now - timedelta(minutes=31)).isoformat()
        self.assertTrue(self.dashboard.snapshot()["weather"]["stale"])

    def test_cache_restores_correct_source_labels_and_rejects_unrelated_stations(self):
        with patch.object(feeds, "fetch", return_value=self.odot()):
            self.dashboard.refresh_weather()
        restored = server.Dashboard(self.cfg, self.temp.name)
        self.assertEqual(restored.weather["station"], "2RW005")
        self.assertFalse(restored.weather["fallback_active"])
        legacy = server.Dashboard(config(), self.temp.name)
        self.assertFalse(legacy.weather["available"])
        with patch.object(feeds, "fetch", side_effect=[URLError("ODOT unavailable"), self.pdx()]):
            restored.refresh_weather()
        fallback = server.Dashboard(self.cfg, self.temp.name)
        self.assertEqual(fallback.weather["station"], "KPDX")
        self.assertTrue(fallback.weather["fallback_active"])

    def test_unknown_primary_configuration_is_rejected(self):
        with self.assertRaises(ValueError):
            server.Dashboard({**self.cfg, "weather_primary_source": "other"}, Path(self.temp.name) / "unknown")
