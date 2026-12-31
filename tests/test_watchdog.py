import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "scripts"), *sys.path]):
    from scripts import watchdog


class WatchdogTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.state_file = Path(directory.name) / "watchdog.json"
        self.addCleanup(patch.stopall)
        self.systemctl = patch.object(watchdog.subprocess, "run").start()
        self.systemctl.return_value.returncode = 0
        self.systemctl.return_value.stdout = "ActiveState=active\nInvocationID=first\n"
        self.clock = patch.object(watchdog.time, "monotonic", return_value=1000).start()
        self.health = patch.object(watchdog.LOCAL_HTTP, "open").start()
        self.health.side_effect = lambda *args, **kwargs: io.BytesIO(b'{"ok":true,"available_cameras":0}')
        self.renderer = patch.object(watchdog, "browser_state", return_value={
            "clock_age_seconds": 0.7, "playback_state": "reconnecting", "total_frames": 0
        }).start()
        patch("builtins.print").start()

    def tick(self, n=1):
        for _ in range(n):
            watchdog.run_check(self.state_file)
            self.clock.return_value += 60

    def recoveries(self):
        return [call.args[0] for call in self.systemctl.call_args_list if "try-restart" in call.args[0]]

    def test_no_recovery_for_outage_or_photo_fallback(self):
        self.tick(5)
        self.assertFalse(self.recoveries())
        self.assertEqual(self.renderer.call_count, 5)
        self.health.assert_called_with("http://127.0.0.1:8765/api/health", timeout=4)

    def test_backend_hang_defers_browser_check(self):
        self.health.side_effect = TimeoutError
        self.tick(2)
        self.assertFalse(self.recoveries())
        self.tick()
        self.renderer.assert_not_called()
        self.assertEqual(self.recoveries(), [
            ["systemctl", "--user", "--no-block", "try-restart", "weather-dashboard.service"]])

    def test_frozen_renderer_recovers_browser_only_and_caps_retries(self):
        self.renderer.return_value = {"clock_age_seconds": 80, "playback_state": "live"}
        self.tick(3)
        self.assertEqual(self.recoveries(), [
            ["systemctl", "--user", "--no-block", "try-restart", "weather-browser.service"]])
        self.tick(9)
        self.assertEqual(len(self.recoveries()), 1)
        self.tick(20)
        self.assertEqual(len(self.recoveries()), 2)
        self.renderer.return_value = {"clock_age_seconds": 0.2}
        self.tick(3)
        self.renderer.side_effect = StopIteration
        self.tick(3)
        self.assertEqual(len(self.recoveries()), 3)

    def test_isolated_probe_failure_and_gap_reset_streak(self):
        self.renderer.side_effect = TimeoutError
        self.tick(2)
        self.renderer.side_effect = None
        self.tick()
        self.renderer.side_effect = TimeoutError
        self.tick(2)
        self.clock.return_value += 600
        self.tick(2)
        self.assertFalse(self.recoveries())

    def test_inactive_service_is_never_started(self):
        self.renderer.side_effect = OSError
        self.tick(2)
        self.systemctl.return_value.returncode = 3
        self.tick(5)
        self.assertEqual(self.renderer.call_count, 2)
        self.systemctl.return_value.returncode = 0
        self.tick(2)
        self.assertFalse(self.recoveries())
        self.assertTrue(all("show" in call.args[0] for call in self.systemctl.call_args_list))

    def test_new_invocation_does_not_inherit_failures_during_startup(self):
        self.renderer.return_value = {"clock_age_seconds": None}
        self.tick(2)
        self.systemctl.return_value.stdout = "ActiveState=active\nInvocationID=second\n"
        self.tick(2)
        self.renderer.return_value = {"clock_age_seconds": 1}
        self.tick()
        self.assertFalse(self.recoveries())

    def test_stopped_browser_ignored_while_dashboard_keeps_running(self):
        self.systemctl.side_effect = lambda cmd, **kwargs: watchdog.subprocess.CompletedProcess(
            cmd, 0, stdout="ActiveState=inactive\n" if "weather-browser.service" in cmd
            else "ActiveState=active\nInvocationID=first\n")
        self.state_file.write_text("broken", encoding="utf-8")
        self.tick(4)
        self.renderer.assert_not_called()
        self.assertFalse(self.recoveries())
        state = json.loads(self.state_file.read_text())
        self.assertEqual(state["browser"]["failures"], 0)
