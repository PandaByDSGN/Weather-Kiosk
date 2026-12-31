import copy
from datetime import timedelta
import json
from pathlib import Path
from unittest.mock import patch
import server
import feeds
import weather as reports
from kiosk_fixtures import (json_response, DashboardTestCase)


class WeatherTests(DashboardTestCase):
    def test_weather_converts_units_and_compass_direction(self):
        self.refresh_weather()
        weather = self.dashboard.snapshot()["weather"]
        self.assertEqual(weather["temperature_f"], 68)
        self.assertEqual(weather["wind_mph"], 22)
        self.assertEqual(weather["wind_direction"], "W")
        self.assertFalse(weather["stale"])

    def test_weather_includes_humidity_and_converted_dewpoint(self):
        self.refresh_weather()
        weather = self.dashboard.snapshot()["weather"]
        self.assertEqual(weather["relative_humidity_percent"], 65)
        self.assertEqual(weather["dewpoint_f"], 50)
        self.assertEqual(weather["temperature_f"], 68)
        self.assertEqual(weather["station"], "KPDX")

    def test_humidity_accepts_finite_values_including_zero_and_one_hundred(self):
        for value in (0, 42, 100):
            with self.subTest(value=value):
                self.refresh_weather({"relativeHumidity": {"value": value, "unitCode": "wmoUnit:percent"}})
                self.assertEqual(self.dashboard.weather["relative_humidity_percent"], value)
                self.assertTrue(self.dashboard.weather["available"])

    def test_invalid_humidity_is_unknown_without_discarding_other_observation_fields(self):
        for value in (None, -1, 101, float("nan"), float("inf"), -float("inf"), "65", True):
            with self.subTest(value=value):
                self.refresh_weather({"relativeHumidity": {"value": value, "unitCode": "wmoUnit:percent"}})
                weather = self.dashboard.weather
                self.assertIsNone(weather["relative_humidity_percent"])
                self.assertEqual(weather["temperature_f"], 68)
                self.assertEqual(weather["dewpoint_f"], 50)
                self.assertTrue(weather["available"])
                self.assertIsNone(weather["error"])

    def test_missing_humidity_and_dewpoint_remain_unknown(self):
        for item in (None, {}, {"value": None, "unitCode": "wmoUnit:percent"}):
            with self.subTest(item=item):
                self.refresh_weather({"relativeHumidity": item, "dewpoint": None})
                self.assertIsNone(self.dashboard.weather["relative_humidity_percent"])
                self.assertIsNone(self.dashboard.weather["dewpoint_f"])
                self.assertEqual(self.dashboard.weather["temperature_f"], 68)
        self.refresh_weather({"dewpoint": {"value": None, "unitCode": "wmoUnit:degC"}})
        self.assertIsNone(self.dashboard.weather["dewpoint_f"])

    def test_dewpoint_converts_both_temperature_units_and_rejects_unknown_measurements(self):
        for unit, value, expected in (("degC", -10, 14), ("degC", 0, 32), ("degF", 45, 45),
                                      ("unknown", 10, None), ("degC", float("nan"), None),
                                      ("degC", float("inf"), None)):
            with self.subTest(unit=unit, value=value):
                # Exercise missing-field parsing without a previous complete report.
                self.dashboard.weather = {"available": False}
                self.refresh_weather({"dewpoint": {"value": value, "unitCode": f"wmoUnit:{unit}"}})
                self.assertEqual(self.dashboard.weather["dewpoint_f"], expected)
                self.assertEqual(self.dashboard.weather["relative_humidity_percent"], 65)

    def test_missing_observation_fields_remain_unknown(self):
        self.refresh_weather({"temperature": {"value": None, "unitCode": "wmoUnit:degC"},
                              "windSpeed": None, "windDirection": {"value": None},
                              "textDescription": None})
        weather = self.dashboard.snapshot()["weather"]
        self.assertIsNone(weather["temperature_f"])
        self.assertIsNone(weather["wind_mph"])
        self.assertIsNone(weather["wind_direction"])
        self.assertTrue(weather["available"])
        self.assertEqual(weather["description"], "Conditions unavailable")

    def test_unknown_units_and_nonfinite_values_do_not_become_zero(self):
        for value in (None, float("nan"), float("inf"), "12"):
            with self.subTest(value=value):
                self.assertIsNone(reports.quantity({"value": value, "unitCode": "wmoUnit:degC"}, "fahrenheit"))
        self.assertIsNone(reports.quantity({"value": 20, "unitCode": "unrecognized"}, "mph"))
        for unit, value, expected in (("degF", 72, 72), ("km_h-1", 100, 62), ("kn", 10, 12),
                                      ("mi_h-1", 10, 10)):
            with self.subTest(unit=unit):
                target = "fahrenheit" if unit == "degF" else "mph"
                self.assertEqual(reports.quantity({"value": value, "unitCode": f"wmoUnit:{unit}"}, target), expected)

    def test_fresh_download_with_old_observation_is_stale(self):
        self.refresh_weather({"timestamp": self.at(-10800)})
        self.assertTrue(self.dashboard.snapshot()["weather"]["stale"])

    def metar_response(self, seconds=-1200, station="KPDX", readings=None):
        observed = (self.now + timedelta(seconds=seconds)).strftime("%Y.%m.%d %H%M")
        text = (f"PORTLAND INTERNATIONAL AIRPORT ({station}) 45-35N 122-36W 7M\n"
                f"Oct 22, 2026 / {observed} UTC\n"
                "Wind: from the WNW (300 degrees) at 13 MPH (11 KT):0\n"
                "Sky conditions: mostly cloudy\n" + (readings if readings is not None else
                "Temperature: 60.1 F (15.6 C)\nDew Point: 48.9 F (9.4 C)\nRelative Humidity: 66%\n"))
        return text.encode(), "text/plain"

    def test_delayed_nws_observation_uses_current_metar_readings(self):
        old = json_response({"properties": {"timestamp": self.at(-36000),
                             "temperature": {"value": 7, "unitCode": "wmoUnit:degC"}}})
        with patch.object(feeds, "fetch", side_effect=[old, self.metar_response()]) as fetch:
            self.dashboard.refresh_weather()
        weather = self.dashboard.snapshot()["weather"]
        self.assertEqual((weather["temperature_f"], weather["relative_humidity_percent"], weather["dewpoint_f"]), (60, 66, 49))
        self.assertEqual(weather["source_label"], "NWS METAR")
        self.assertEqual(weather["station"], "KPDX")
        self.assertEqual(weather["wind_mph"], 13)
        self.assertEqual(weather["wind_direction"], "WNW")
        self.assertEqual(weather["description"], "mostly cloudy")
        self.assertFalse(weather["stale"])
        self.assertIn("/decoded/KPDX.TXT", fetch.call_args[0][0])

    def test_nws_network_failure_uses_metar(self):
        with patch.object(feeds, "fetch", side_effect=[OSError("unreachable"), self.metar_response()]):
            self.dashboard.refresh_weather()
        self.assertEqual(self.dashboard.weather["temperature_f"], 60)
        self.assertFalse(self.dashboard.snapshot()["weather"]["stale"])

    def test_fresh_but_incomplete_primary_uses_older_complete_metar(self):
        self.dashboard.weather = {"available": True, "observed_at": self.at(-60),
                                  "temperature_f": 61, "relative_humidity_percent": None, "dewpoint_f": None}
        partial = json_response({"properties": {"timestamp": self.at(-300),
                                 "temperature": {"value": 16, "unitCode": "wmoUnit:degC"},
                                 "relativeHumidity": {"value": None}, "dewpoint": {"value": None}}})
        with patch.object(feeds, "fetch", side_effect=[partial, self.metar_response()]) as fetch:
            self.dashboard.refresh_weather()
        weather = self.dashboard.snapshot()["weather"]
        self.assertEqual((weather["temperature_f"], weather["relative_humidity_percent"], weather["dewpoint_f"]), (60, 66, 49))
        self.assertEqual(weather["source_label"], "NWS METAR")
        self.assertFalse(weather["stale"])
        self.assertEqual(fetch.call_count, 2)

    def test_any_missing_core_measurement_triggers_metar(self):
        for field in ("temperature", "relativeHumidity", "dewpoint"):
            with self.subTest(field=field), patch.object(reports, "metar_observation", return_value={
                    "temperature_f": 60, "relative_humidity_percent": 66, "dewpoint_f": 49,
                    "observed_at": self.at(), "source_label": "NWS METAR"}) as fallback:
                self.refresh_weather({field: None})
                fallback.assert_called_once_with("KPDX", fetch=self.dashboard._fetch_measurements)
                self.assertTrue(reports.complete_observation(self.dashboard.weather))

    def test_recent_complete_cache_survives_incomplete_primary_and_failed_fallback(self):
        self.refresh_weather({"timestamp": self.at(-5400)})
        previous = copy.deepcopy(self.dashboard.weather)
        with patch.object(reports, "metar_observation", side_effect=OSError("unreachable")):
            self.refresh_weather({"timestamp": self.at(-300), "relativeHumidity": None, "dewpoint": None})
        for key in ("temperature_f", "relative_humidity_percent", "dewpoint_f", "observed_at"):
            self.assertEqual(self.dashboard.weather[key], previous[key])
        self.assertFalse(self.dashboard.snapshot()["weather"]["stale"])

    def test_stale_complete_readings_do_not_hide_current_partial_data(self):
        self.refresh_weather({"timestamp": self.at(-10800)})
        with patch.object(reports, "metar_observation", side_effect=OSError("unreachable")):
            self.refresh_weather({"timestamp": self.at(-300), "relativeHumidity": None, "dewpoint": None})
        self.assertEqual(self.dashboard.weather["observed_at"], self.at(-300))
        self.assertIsNone(self.dashboard.weather["relative_humidity_percent"])
        self.assertFalse(reports.complete_observation(self.dashboard.weather))

    def test_stale_metar_does_not_replace_fresh_partial_primary(self):
        partial = json_response({"properties": {"timestamp": self.at(-300),
                                 "temperature": {"value": 16, "unitCode": "wmoUnit:degC"}}})
        with patch.object(feeds, "fetch", side_effect=[partial, self.metar_response(seconds=-10800)]):
            self.dashboard.refresh_weather()
        self.assertEqual(self.dashboard.weather["temperature_f"], 61)
        self.assertIsNone(self.dashboard.weather["dewpoint_f"])
        self.assertEqual(self.dashboard.weather["source_label"], "NWS")

    def test_healthy_nws_does_not_request_fallback(self):
        with patch.object(reports, "metar_observation") as fallback:
            self.refresh_weather()
        fallback.assert_not_called()

    def test_metar_failure_does_not_discard_delayed_nws_observation(self):
        old = json_response({"properties": {"timestamp": self.at(-36000),
                             "temperature": {"value": 7, "unitCode": "wmoUnit:degC"}}})
        with patch.object(feeds, "fetch", side_effect=[old, OSError("unreachable")]):
            self.dashboard.refresh_weather()
        self.assertEqual(self.dashboard.weather["temperature_f"], 45)
        self.assertTrue(self.dashboard.snapshot()["weather"]["stale"])

    def test_older_metar_does_not_replace_newer_nws_observation(self):
        old = json_response({"properties": {"timestamp": self.at(-10800),
                             "temperature": {"value": 7, "unitCode": "wmoUnit:degC"}}})
        with patch.object(feeds, "fetch", side_effect=[old, self.metar_response(seconds=-14400)]):
            self.dashboard.refresh_weather()
        self.assertEqual(self.dashboard.weather["temperature_f"], 45)
        self.assertTrue(self.dashboard.snapshot()["weather"]["stale"])

    def test_recovering_primary_does_not_regress_cached_metar(self):
        with patch.object(feeds, "fetch", side_effect=[OSError("unreachable"), self.metar_response()]):
            self.dashboard.refresh_weather()
        previous = copy.deepcopy(self.dashboard.weather)
        # Primary has recovered within the freshness limit, but still trails METAR.
        self.refresh_weather({"timestamp": self.at(-3600)})
        self.assertEqual(self.dashboard.weather["temperature_f"], previous["temperature_f"])
        self.assertEqual(self.dashboard.weather["observed_at"], previous["observed_at"])
        self.assertEqual(self.dashboard.weather["source_label"], "NWS METAR")
        self.assertEqual(self.dashboard.weather["fetch_count"], 2)
        # Switch back to the primary once it catches up.
        self.refresh_weather()
        self.assertEqual(self.dashboard.weather["source_label"], "NWS")
        self.assertEqual(self.dashboard.weather["temperature_f"], 68)

    def test_metar_rejects_wrong_station_future_time_and_incomplete_readings(self):
        for response in (self.metar_response(station="KHIO"), self.metar_response(seconds=3600),
                         self.metar_response(readings="Temperature: 60 F (15.6 C)\n"),
                         self.metar_response(readings="Temperature: 60 F\nDew Point: 49 F\nRelative Humidity: 101%\n"),
                         (b"<html>upstream error</html>", "text/html")):
            with self.subTest(response=response), patch.object(feeds, "fetch", return_value=response):
                with self.assertRaises(ValueError):
                    reports.metar_observation("KPDX")

    def test_metar_handles_negative_readings_and_calm_or_missing_wind(self):
        body, content_type = self.metar_response(readings="Temperature: -4.0 F (-20 C)\nDew Point: -10.0 F\nRelative Humidity: 75%\n")
        for wind, expected in (("Wind: Calm:0", 0), ("Wind: Variable", None)):
            text = body.decode().replace("Wind: from the WNW (300 degrees) at 13 MPH (11 KT):0", wind)
            with self.subTest(wind=wind), patch.object(feeds, "fetch", return_value=(text.encode(), content_type)):
                value = reports.metar_observation("KPDX")
            self.assertEqual(value["temperature_f"], -4)
            self.assertEqual(value["dewpoint_f"], -10)
            self.assertEqual(value["wind_mph"], expected)
            self.assertIsNone(value["wind_direction"])

    def test_weather_is_stale_when_polling_stops(self):
        self.refresh_weather()
        self.dashboard.weather["last_fetched_at"] = self.at(-1200)
        self.assertTrue(self.dashboard.snapshot()["weather"]["stale"])

    def test_invalid_weather_response_preserves_last_good_values(self):
        self.refresh_weather()
        previous = copy.deepcopy(self.dashboard.weather)
        self.one_failed_worker_iteration("weather", response=json.dumps({"properties": {"timestamp": "invalid"}}).encode())
        for key in ("temperature_f", "wind_mph", "relative_humidity_percent", "dewpoint_f",
                    "observed_at", "last_fetched_at", "fetch_count"):
            self.assertEqual(self.dashboard.weather[key], previous[key])
        self.assertTrue(self.dashboard.weather["available"])
        self.assertEqual(self.dashboard.weather["failures"], 1)

    def test_cached_weather_is_not_reused_for_a_different_station(self):
        self.refresh_weather()
        same = server.Dashboard(self.cfg, self.temp.name)
        self.assertTrue(same.weather["available"])
        changed = copy.deepcopy(self.cfg)
        changed["weather_station"] = "KHIO"
        restored = server.Dashboard(changed, self.temp.name)
        self.assertFalse(restored.weather["available"])

    def test_sky_conditions_are_independent_of_fresh_fremont_bridge_measurements(self):
        self.dashboard = server.Dashboard({**self.cfg, "weather_primary_source": "odot-fremont"}, self.temp.name)
        primary = {"temperature_f": 52, "dewpoint_f": 47, "relative_humidity_percent": 83,
                   "station": reports.ODOT_STATION, "station_label": "Fremont Bridge", "source_label": "ODOT",
                   "observed_at": self.at(-300)}
        with patch.object(feeds, "fetch", return_value=(b"ODOT fixture", "application/json")), \
             patch.object(reports, "parse_odot_observation", return_value=primary):
            self.dashboard.refresh_weather()
        saved = copy.deepcopy(self.dashboard.weather)
        report = json_response({"properties": {"timestamp": self.at(-1200), "textDescription": "Light Rain"}})
        with patch.object(feeds, "fetch", return_value=report) as fetch:
            self.dashboard.refresh_conditions()
        self.assertEqual(self.dashboard.weather, saved)
        state = self.dashboard.snapshot()
        self.assertEqual(state["weather"]["station"], reports.ODOT_STATION)
        self.assertEqual(state["weather"]["temperature_f"], 52)
        conditions = state["conditions"]
        self.assertEqual((conditions["description"], conditions["station"], conditions["station_label"]),
                         ("Light Rain", "KPDX", "PDX airport"))
        self.assertEqual(conditions["observed_at"], self.at(-1200))
        self.assertTrue(conditions["available"])
        self.assertFalse(conditions["stale"])
        self.assertNotIn("temperature_f", conditions)
        self.assertNotIn("relative_humidity_percent", conditions)
        fetch.assert_called_once_with("https://api.weather.gov/stations/KPDX/observations/latest", "application/geo+json")

    def test_hourly_sky_report_stays_fresh_without_triggering_an_unneeded_fallback(self):
        report = json_response({"properties": {"timestamp": self.at(-3600), "textDescription": "Mostly Cloudy"}})
        with patch.object(feeds, "fetch", return_value=report), patch.object(reports, "metar_observation") as metar:
            self.dashboard.refresh_conditions()
        self.assertFalse(self.dashboard.snapshot()["conditions"]["stale"])
        metar.assert_not_called()

    def test_sky_description_does_not_depend_on_unrelated_measurement_parsing(self):
        report = json_response({"properties": {"timestamp": self.at(-60), "textDescription": "Rain",
                                              "windDirection": {"value": "unavailable"}, "temperature": "unavailable"}})
        with patch.object(feeds, "fetch", return_value=report):
            self.dashboard.refresh_conditions()
        self.assertEqual(self.dashboard.snapshot()["conditions"]["description"], "Rain")
        self.assertFalse(self.dashboard.snapshot()["conditions"]["stale"])

    def test_delayed_or_missing_sky_report_uses_metar_without_requiring_measurements(self):
        for description, seconds in (("Cloudy", -10800), (None, -60), ("Conditions unavailable", -60)):
            self.dashboard.conditions = {"available": False}
            report = json_response({"properties": {"timestamp": self.at(seconds), "textDescription": description}})
            with self.subTest(description=description, seconds=seconds), \
                 patch.object(feeds, "fetch", side_effect=[report, self.metar_response(readings="")]):
                self.dashboard.refresh_conditions()
            conditions = self.dashboard.snapshot()["conditions"]
            self.assertEqual(conditions["description"], "mostly cloudy")
            self.assertEqual(conditions["source_label"], "NWS METAR")
            self.assertFalse(conditions["stale"])

    def test_both_delayed_sky_reports_remain_stale_after_a_successful_download(self):
        report = json_response({"properties": {"timestamp": self.at(-10800), "textDescription": "Rain"}})
        with patch.object(feeds, "fetch", side_effect=[report, self.metar_response(seconds=-14400)]):
            self.dashboard.refresh_conditions()
        conditions = self.dashboard.snapshot()["conditions"]
        self.assertEqual(conditions["description"], "Rain")
        self.assertEqual(conditions["observed_at"], self.at(-10800))
        self.assertTrue(conditions["stale"])

    def test_conditions_failure_preserves_cached_observation_and_marks_it_delayed(self):
        report = json_response({"properties": {"timestamp": self.at(-60), "textDescription": "Clear"}})
        with patch.object(feeds, "fetch", return_value=report):
            self.dashboard.refresh_conditions()
        previous = copy.deepcopy(self.dashboard.conditions)
        disk = (Path(self.temp.name) / "conditions.json").read_bytes()
        self.one_failed_worker_iteration("conditions")
        conditions = self.dashboard.snapshot()["conditions"]
        for key in ("description", "observed_at", "last_fetched_at", "fetch_count"):
            self.assertEqual(conditions[key], previous[key])
        self.assertIsNotNone(conditions["error"])
        self.assertTrue(conditions["stale"])
        self.assertEqual((Path(self.temp.name) / "conditions.json").read_bytes(), disk)

    def test_conditions_reject_future_and_invalid_times_without_claiming_availability(self):
        for when in (self.at(3600), "2026-11-12T12:00:00", "invalid", None):
            report = json_response({"properties": {"timestamp": when, "textDescription": "Rain"}})
            with self.subTest(when=when), patch.object(feeds, "fetch", side_effect=[report, self.metar_response(seconds=3600)]), \
                 patch.object(server.LOG, "warning"):
                with self.assertRaises(ValueError):
                    self.dashboard.refresh_conditions()
            self.assertFalse(self.dashboard.snapshot()["conditions"]["available"])

    def test_newer_cached_sky_report_is_not_replaced_by_an_older_observation(self):
        for seconds, description in ((-60, "Clear"), (-1200, "Rain")):
            report = json_response({"properties": {"timestamp": self.at(seconds), "textDescription": description}})
            with patch.object(feeds, "fetch", return_value=report):
                self.dashboard.refresh_conditions()
        conditions = self.dashboard.snapshot()["conditions"]
        self.assertEqual(conditions["description"], "Clear")
        self.assertEqual(conditions["observed_at"], self.at(-60))
        self.assertEqual(conditions["fetch_count"], 2)

    def test_conditions_cache_restores_its_own_station_and_snapshot_is_isolated(self):
        self.refresh_weather()
        weather_disk = (Path(self.temp.name) / "weather.json").read_bytes()
        report = json_response({"properties": {"timestamp": self.at(-60), "textDescription": "Fog"}})
        with patch.object(feeds, "fetch", return_value=report):
            self.dashboard.refresh_conditions()
        self.assertEqual((Path(self.temp.name) / "weather.json").read_bytes(), weather_disk)
        restored = server.Dashboard(self.cfg, self.temp.name)
        self.assertEqual(restored.conditions["description"], "Fog")
        snapshot = restored.snapshot()["conditions"]
        snapshot["description"] = "Changed externally"
        self.assertEqual(restored.snapshot()["conditions"]["description"], "Fog")
        changed = server.Dashboard({**self.cfg, "weather_station": "KHIO"}, self.temp.name)
        self.assertFalse(changed.conditions["available"])
        restored.conditions["observed_at"] = self.at(-7201)
        self.assertTrue(restored.snapshot()["conditions"]["stale"])

    def test_malformed_or_future_conditions_cache_is_discarded_and_recovers(self):
        valid = {"available": True, "station": "KPDX", "description": "Cloudy", "source_label": "NWS",
                 "observed_at": self.at(-60), "last_fetched_at": self.at()}
        for changes in ({"observed_at": self.at(3600)}, {"observed_at": "bad timestamp"},
                        {"observed_at": "2026-11-12T12:00:00"}, {"source_label": None}, {"description": None}):
            cached = {**valid, **changes}
            (Path(self.temp.name) / "conditions.json").write_text(json.dumps(cached), encoding="utf-8")
            with self.subTest(changes=changes):
                restored = server.Dashboard(self.cfg, self.temp.name)
                self.assertFalse(restored.snapshot()["conditions"]["available"])
                report = json_response({"properties": {"timestamp": self.at(-60), "textDescription": "Clear"}})
                with patch.object(feeds, "fetch", return_value=report):
                    restored.refresh_conditions()
                self.assertEqual(restored.snapshot()["conditions"]["description"], "Clear")

    def test_unknown_alert_state_is_distinct_from_confirmed_empty(self):
        alerts = self.dashboard.snapshot()["alerts"]
        self.assertFalse(alerts["available"])
        self.assertTrue(alerts["stale"])
        self.one_failed_worker_iteration("alerts", response=b"{}")
        self.assertFalse(self.dashboard.snapshot()["alerts"]["available"])
        with patch.object(feeds, "fetch", return_value=json_response({"features": []})):
            self.dashboard.refresh_alerts()
        alerts = self.dashboard.snapshot()["alerts"]
        self.assertTrue(alerts["available"])
        self.assertFalse(alerts["stale"])
        self.assertEqual(alerts["items"], [])

    def test_expired_or_ended_alerts_are_removed_without_mutating_cache(self):
        self.dashboard.alerts = {"available": True, "last_fetched_at": self.at(), "items": [
            {"id": "expired", "expires": self.at(-300), "ends": None},
            {"id": "ended", "expires": self.at(300), "ends": self.at(-60)},
            {"id": "active", "expires": self.at(300), "ends": self.at(120)},
        ]}
        visible = self.dashboard.snapshot()["alerts"]["items"]
        self.assertEqual([item["id"] for item in visible], ["active"])
        self.assertEqual(len(self.dashboard.alerts["items"]), 3)

    def test_invalid_alert_response_preserves_previous_alerts(self):
        feature = {"id": "warning", "properties": {"event": "Wind Advisory", "severity": "Moderate",
                   "expires": self.at(3600), "headline": "Wind Advisory"}}
        with patch.object(feeds, "fetch", return_value=json_response({"features": [feature]})):
            self.dashboard.refresh_alerts()
        previous = copy.deepcopy(self.dashboard.alerts)
        self.one_failed_worker_iteration("alerts", response=b'{"features": null}')
        self.assertEqual(self.dashboard.alerts["items"], previous["items"])
        self.assertEqual(self.dashboard.alerts["last_fetched_at"], previous["last_fetched_at"])
        self.assertEqual(self.dashboard.alerts["fetch_count"], previous["fetch_count"])

    def test_alert_cache_is_restored_only_for_the_same_location(self):
        feature = {"id": "warning", "properties": {"event": "Wind Advisory", "severity": "Moderate",
                   "expires": self.at(3600), "headline": "Wind Advisory"}}
        with patch.object(feeds, "fetch", return_value=json_response({"features": [feature]})):
            self.dashboard.refresh_alerts()
        cached = json.loads((Path(self.temp.name) / "alerts.json").read_text("utf-8"))
        self.assertEqual(cached["source_point"], "45.52,-122.68")
        restored = server.Dashboard(self.cfg, self.temp.name)
        self.assertTrue(restored.alerts["available"])
        self.assertEqual(restored.alerts["items"], self.dashboard.alerts["items"])
        for coordinate in ("latitude", "longitude"):
            with self.subTest(coordinate=coordinate):
                changed = copy.deepcopy(self.cfg)
                changed["location"][coordinate] += 1
                unrelated = server.Dashboard(changed, self.temp.name)
                self.assertFalse(unrelated.alerts["available"])
                self.assertEqual(unrelated.alerts["items"], [])
                self.assertTrue(unrelated.snapshot()["alerts"]["stale"])

    def test_alert_cache_without_source_identity_is_unknown(self):
        # Older caches cannot establish which coordinates their empty result describes.
        cached = {"available": True, "items": [], "last_fetched_at": self.at()}
        (Path(self.temp.name) / "alerts.json").write_text(json.dumps(cached), encoding="utf-8")
        restored = server.Dashboard(self.cfg, self.temp.name)
        self.assertFalse(restored.alerts["available"])
        self.assertTrue(restored.snapshot()["alerts"]["stale"])

    def test_malformed_alert_times_preserve_last_good_alerts_and_disk_cache(self):
        good = {"id": "warning", "properties": {"event": "Wind Advisory", "severity": "Moderate",
                "expires": self.at(3600), "ends": self.at(1800), "headline": "Wind Advisory"}}
        with patch.object(feeds, "fetch", return_value=json_response({"features": [good]})):
            self.dashboard.refresh_alerts()
        previous = copy.deepcopy(self.dashboard.alerts)
        disk = (Path(self.temp.name) / "alerts.json").read_bytes()
        for field in ("ends", "expires"):
            for malformed in ("not-a-timestamp", "2026-10-01T12:00:00", 12345):
                with self.subTest(field=field, malformed=malformed):
                    bad = copy.deepcopy(good)
                    bad["properties"][field] = malformed
                    body, _ = json_response({"features": [bad]})
                    self.one_failed_worker_iteration("alerts", response=body)
                    self.assertEqual(self.dashboard.alerts["items"], previous["items"])
                    self.assertEqual(self.dashboard.alerts["last_fetched_at"], previous["last_fetched_at"])
                    self.assertEqual(self.dashboard.alerts["fetch_count"], previous["fetch_count"])
                    self.assertIsNotNone(self.dashboard.alerts["error"])
                    self.assertEqual((Path(self.temp.name) / "alerts.json").read_bytes(), disk)
                    self.assertEqual([item["id"] for item in self.dashboard.snapshot()["alerts"]["items"]], ["warning"])

    def test_nullable_alert_times_do_not_discard_an_active_alert(self):
        feature = {"id": "warning", "properties": {"event": "Wind Advisory", "severity": "Moderate",
                   "expires": self.at(3600), "ends": None, "headline": "Wind Advisory"}}
        with patch.object(feeds, "fetch", return_value=json_response({"features": [feature]})):
            self.dashboard.refresh_alerts()
        self.assertTrue(self.dashboard.alerts["available"])
        self.assertEqual([item["id"] for item in self.dashboard.snapshot()["alerts"]["items"]], ["warning"])
