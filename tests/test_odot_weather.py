"""Offline checks for station identity, air measurements and Pacific source time."""

import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from odot_weather import parse_odot_observation


NOW = datetime(2026, 10, 28, 20, 50, tzinfo=timezone.utc)
ATTRIBUTES = {"roadWeatherReportID": 161, "station-code": "2RW005", "opStatus": "Active",
              "updateTime": "10/28/2026 1:45 pm", "currTemp": "52.3F", "dewPoint": "47.3F",
              "humidity": "83%", "latitude": 45.53685, "longitude": -122.68444,
              "windDirection": "S", "windSpeed": "6 mph", "roadTemp": "140.0F"}


def payload(**changes):
    attributes = {**ATTRIBUTES, **changes}
    return json.dumps({"features": [{"attributes": attributes}]}).encode()


class ODOTObservationTests(unittest.TestCase):
    def test_live_schema_uses_air_measurements_and_labels_the_station(self):
        value = parse_odot_observation(payload(), now=NOW)
        self.assertEqual((value["temperature_f"], value["relative_humidity_percent"], value["dewpoint_f"]), (52, 83, 47))
        self.assertEqual((value["wind_mph"], value["wind_direction"]), (6, "S"))
        self.assertEqual(value["observed_at"], "2026-10-28T20:45:00+00:00")
        self.assertEqual((value["station"], value["station_label"], value["source_label"]), ("2RW005", "Fremont Bridge", "ODOT"))
        self.assertEqual(value["description"], "Local observations")

    def test_road_temperature_never_substitutes_for_missing_air_temperature(self):
        for missing in (None, "", "--"):
            with self.subTest(missing=missing), self.assertRaises(ValueError):
                parse_odot_observation(payload(currTemp=missing, roadTemp="55.4F"), now=NOW)

    def test_foreign_station_duplicate_identity_and_inactive_reports_are_rejected(self):
        for change in ({"station-code": "12RW005"}, {"roadWeatherReportID": 162},
                       {"roadWeatherReportID": "161"}, {"opStatus": "Inactive"},
                       {"latitude": 46}, {"longitude": None}, {"latitude": True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                parse_odot_observation(payload(**change), now=NOW)
        data = json.loads(payload())
        data["features"].append(copy.deepcopy(data["features"][0]))
        with self.assertRaises(ValueError):
            parse_odot_observation(json.dumps(data).encode(), now=NOW)

    def test_unrelated_features_are_ignored_without_substring_station_matches(self):
        data = json.loads(payload())
        data["features"].insert(0, {"attributes": {**ATTRIBUTES, "station-code": "12RW005", "roadWeatherReportID": 54}})
        self.assertEqual(parse_odot_observation(json.dumps(data).encode(), now=NOW)["station"], "2RW005")

    def test_required_units_missing_values_nonfinite_and_invalid_humidity_are_rejected(self):
        for field, value in (("currTemp", "11.3C"), ("currTemp", 52.3), ("currTemp", "NaNF"),
                             ("dewPoint", None), ("dewPoint", "infF"), ("humidity", "83"),
                             ("humidity", "101%"), ("humidity", "-1%"), ("humidity", True),
                             ("currTemp", "9" * 400 + "F")):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                parse_odot_observation(payload(**{field: value}), now=NOW)

    def test_zero_and_negative_air_readings_remain_valid(self):
        value = parse_odot_observation(payload(currTemp="-4.0F", dewPoint="-10.2F", humidity="0%", windSpeed="0 mph"), now=NOW)
        self.assertEqual((value["temperature_f"], value["dewpoint_f"], value["relative_humidity_percent"], value["wind_mph"]), (-4, -10, 0, 0))

    def test_missing_or_unknown_wind_does_not_discard_core_readings(self):
        for wind in (None, "", "6 knots", "-3 mph"):
            with self.subTest(wind=wind):
                value = parse_odot_observation(payload(windSpeed=wind, windDirection="VRB"), now=NOW)
                self.assertIsNone(value["wind_mph"])
                self.assertIsNone(value["wind_direction"])
                self.assertEqual(value["temperature_f"], 52)

    def test_stale_source_time_is_preserved_for_the_callers_freshness_check(self):
        value = parse_odot_observation(payload(updateTime="10/25/2026 8:32 pm"), now=NOW)
        self.assertEqual(value["observed_at"], "2026-10-26T03:32:00+00:00")

    def test_invalid_future_and_spring_skipped_times_are_rejected(self):
        for time in (None, "2026-10-28T20:45:00Z", "10/28/2026 13:45 pm", "02/30/2026 1:45 pm",
                     "10/28/2026 2:00 pm", "03/08/2026 2:30 am"):
            with self.subTest(time=time), self.assertRaises(ValueError):
                parse_odot_observation(payload(updateTime=time), now=NOW)

    def test_pacific_daylight_and_standard_time_are_both_converted_to_utc(self):
        for text, expected in (("07/01/2026 12:00 pm", "2026-07-01T19:00:00+00:00"),
                               ("01/01/2026 12:00 pm", "2026-01-01T20:00:00+00:00"),
                               ("10/28/2026 12:00 am", "2026-10-28T07:00:00+00:00")):
            with self.subTest(text=text):
                self.assertEqual(parse_odot_observation(payload(updateTime=text), now=NOW)["observed_at"], expected)

    def test_first_fall_occurrence_is_allowed_while_second_is_clearly_future(self):
        body = payload(updateTime="11/01/2026 1:30 am")
        before_second = datetime(2026, 11, 1, 9, 10, tzinfo=timezone.utc)
        self.assertEqual(parse_odot_observation(body, now=before_second)["observed_at"], "2026-11-01T08:30:00+00:00")

    def test_repeated_fall_hour_is_rejected_once_both_occurrences_are_plausible(self):
        body = payload(updateTime="11/01/2026 1:30 am")
        for now in (datetime(2026, 11, 1, 9, 26, tzinfo=timezone.utc),
                    datetime(2026, 11, 1, 9, 45, tzinfo=timezone.utc),
                    datetime(2026, 11, 1, 11, 0, tzinfo=timezone.utc)):
            with self.subTest(now=now), self.assertRaisesRegex(ValueError, "ambiguous"):
                parse_odot_observation(body, now=now)

    def test_malformed_and_executable_payloads_are_rejected(self):
        for body in (b"<html>error</html>", b"var RWIS = {};", b"{}; alert(1)", b"[]", b"{}",
                     b'{"features":null}', b'{"features":[]}', b"\xff"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                parse_odot_observation(body, now=NOW)

    def test_naive_current_time_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_odot_observation(payload(), now=datetime(2026, 10, 28, 20, 50))


if __name__ == "__main__":
    unittest.main()
