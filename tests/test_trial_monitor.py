import importlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "scripts"), *sys.path]):
    monitor = importlib.import_module("scripts.trial-monitor")


def sample(frames=20, dropped=0, generation="live-1", page=100):
    result = {"at": "now", "browser_probe_ok": True, "chromium_processes": 5,
              "live_playback_ok": True, "available_mib": 160, "swap_used_mib": 90,
              "playback": {"page_started_at": page, "playback_generation": generation,
                           "total_frames": frames, "presented_frames": frames - dropped}}
    source = {"available": True, "stale": False}
    monitor.record_sources(result, {"system": {"started_at": "boot"},
                                    "weather": {**source, "temperature_f": 40,
                                                "relative_humidity_percent": 60, "dewpoint_f": 25},
                                    "alerts": source, "conditions": source, "cameras": [],
                                    "live_camera": {"id": "downtown"}})
    return result


class TrialMonitorTests(unittest.TestCase):
    def test_source_warnings_include_sky_fallback_and_unavailable_camera(self):
        data = sample()
        source = {"available": True, "stale": False}
        monitor.record_sources(data, {
            "system": {"started_at": "boot"}, "weather": {**source, "fallback_active": True},
            "alerts": {**source, "error": "Offline"}, "conditions": {**source, "stale": True},
            "cameras": [{**source, "id": "pearl", "display_unavailable": True}]})
        summary = monitor.new_summary(24)
        monitor.summarize(summary, data, {})
        for key in ("source_warning", "weather_warning", "weather_fallback", "conditions_warning", "alerts_warning"):
            self.assertEqual(summary[key + "_samples"], 1)
        self.assertEqual(summary["camera_warnings"], {"pearl": 1})

    def test_playback_progress_requires_more_presented_frames(self):
        summary = monitor.new_summary(24)
        first, second, third = sample(), sample(30, dropped=10), sample(35, dropped=12)
        monitor.summarize(summary, first, {})
        monitor.summarize(summary, second, first)
        monitor.summarize(summary, third, second)
        self.assertEqual(summary["live_frame_unknown_samples"], 1)
        self.assertEqual(summary["live_frame_progress_samples"], 1)
        self.assertEqual(summary["live_frame_stalled_samples"], 1)
        self.assertEqual(summary["live_playback_warning_samples"], 1)
        self.assertFalse(second["live_playback_ok"])

    def test_probe_gaps_and_player_resets_are_not_stalls(self):
        summary = monitor.new_summary(24)
        previous = sample()
        gap = sample()
        del gap["playback"]
        gap.update(live_playback_ok=None, browser_probe_ok=False)
        for data in (gap, sample(), sample(10), sample(generation="new"), sample(generation="new", page=200)):
            monitor.summarize(summary, data, previous)
            previous = data
        self.assertEqual(summary["browser_probe_failure_samples"], 1)
        self.assertEqual(summary["live_playback_warning_samples"], 0)
        self.assertEqual(summary["live_frame_unknown_samples"], 5)
        self.assertEqual(summary["observed_page_reloads"], 1)

    def test_incomplete_machine_telemetry_does_not_abort_sampling(self):
        with (patch.object(monitor.Path, "read_text", side_effect=OSError),
              patch.object(monitor.subprocess, "check_output", side_effect=OSError),
              patch.object(monitor.LOCAL_HTTP, "open", side_effect=TimeoutError),
              patch.object(monitor, "browser_state", side_effect=TimeoutError)):
            data = monitor.measure()
        summary = monitor.new_summary(24)
        monitor.summarize(summary, data, {})
        self.assertEqual(summary["dashboard_failures"], 1)
        self.assertEqual(summary["browser_missing_samples"], 0)
        self.assertEqual(summary["telemetry_gaps"], 1)
        self.assertIsNone(summary["minimum_available_mib"])

    def test_local_restarts_are_detected_across_probe_failures(self):
        summary = monitor.new_summary(24)
        first, final = sample(), sample(page=200)
        final["server_started_at"] = "later"
        gap = {"at": "gap", "browser_probe_ok": False, "dashboard_ok": False}
        monitor.summarize(summary, first, {})
        monitor.summarize(summary, gap, first)
        monitor.summarize(summary, final, gap)
        self.assertEqual(summary["observed_server_restarts"], 1)
        self.assertEqual(summary["observed_page_reloads"], 1)
        self.assertEqual(summary["live_frame_progress_samples"], 0)

    def test_preserves_previous_logs_and_fixed_cadence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            logs = root / "logs"
            logs.mkdir()
            (logs / "trial.jsonl").write_text("previous", encoding="utf-8")
            ticks = []
            with (patch.object(monitor, "ROOT", root),
                  patch.object(monitor, "time") as clock, patch.object(sys, "argv", ["trial", "--hours", "0.05"]),
                  patch.object(monitor, "measure") as measure):
                clock.monotonic.return_value = 0

                def advance(seconds):
                    clock.monotonic.return_value += seconds

                def observe():
                    ticks.append(clock.monotonic.return_value)
                    advance(7)
                    return sample()

                clock.sleep.side_effect = advance
                measure.side_effect = observe
                monitor.main()
            self.assertEqual(ticks, [0, 60, 120])
            self.assertEqual(next(logs.glob("trial-*/trial.jsonl")).read_text(), "previous")
            self.assertEqual(len((logs / "trial.jsonl").read_text().splitlines()), 3)
            summary = json.loads((logs / "trial-summary.json").read_text())
            self.assertTrue(summary["complete"])
            self.assertEqual(summary["samples"], 3)
