"""Recovery regressions: real sleeping workers, coalescing, and the refresh boundary."""

import http.client
import json
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

import server
import feeds
from kiosk_fixtures import config


class RefreshTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dashboard = server.Dashboard(config(), self.temp.name)
        self.threads = []
        self.addCleanup(self.close_workers)

    def close_workers(self):
        self.dashboard.close()
        for thread in self.threads:
            thread.join(timeout=2)
            self.assertFalse(thread.is_alive(), "worker did not stop promptly")

    def start_workers(self):
        for kind, camera_id in (("camera", "portland"), ("weather", None), ("conditions", None), ("alerts", None)):
            thread = threading.Thread(target=self.dashboard._worker, args=(kind, camera_id), daemon=True)
            self.threads.append(thread)
            thread.start()

    def wait_for_completion(self):
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            status = self.dashboard.snapshot()["refresh"]
            if not status["in_progress"]:
                return status
            threading.Event().wait(0.005)
        self.fail("refresh workers did not complete")

    def test_manual_refresh_wakes_all_workers_waiting_after_a_long_outage(self):
        first = {key: threading.Event() for key in ("camera", "weather", "conditions", "alerts")}
        second = {key: threading.Event() for key in first}
        calls = {key: 0 for key in first}

        def source(kind):
            def attempt(*args):
                calls[kind] += 1
                if calls[kind] == 1:
                    first[kind].set()
                    raise HTTPError("https://source.example", 503, "down", {}, None)
                second[kind].set()
            return attempt

        self.dashboard.cameras["portland"]["failures"] = 100
        self.dashboard.weather["failures"] = 100
        self.dashboard.alerts["failures"] = 100
        with patch.object(self.dashboard, "refresh_camera", side_effect=source("camera")), \
             patch.object(self.dashboard, "refresh_weather", side_effect=source("weather")), \
             patch.object(self.dashboard, "refresh_conditions", side_effect=source("conditions")), \
             patch.object(self.dashboard, "refresh_alerts", side_effect=source("alerts")), \
             patch.object(server.LOG, "warning"):
            self.start_workers()
            for ready in first.values():
                self.assertTrue(ready.wait(2))
            accepted = self.dashboard.request_refresh()
            self.assertTrue(accepted["accepted"])
            for ready in second.values():
                self.assertTrue(ready.wait(2), "manual refresh did not bypass the 30-minute delay")
            status = self.wait_for_completion()
            self.assertEqual(status["requested_at"], accepted["requested_at"])
            self.assertIsNotNone(status["completed_at"])
            self.assertEqual(calls, {"camera": 2, "weather": 2, "conditions": 2, "alerts": 2})
            self.close_workers()

    def test_refresh_during_inflight_fetch_waits_for_a_new_attempt_and_coalesces_clicks(self):
        entered, release, retried = threading.Event(), threading.Event(), threading.Event()
        calls = []

        def camera(*args):
            calls.append(1)
            if len(calls) == 1:
                entered.set()
                release.wait(2)
            else:
                retried.set()

        with patch.object(self.dashboard, "refresh_camera", side_effect=camera), \
             patch.object(self.dashboard, "refresh_weather"), patch.object(self.dashboard, "refresh_conditions"), \
             patch.object(self.dashboard, "refresh_alerts"):
            try:
                self.start_workers()
                self.assertTrue(entered.wait(2))
                self.assertTrue(self.dashboard.request_refresh()["accepted"])
                for _ in range(5):
                    self.assertFalse(self.dashboard.request_refresh()["accepted"])
                self.assertTrue(self.dashboard.snapshot()["refresh"]["in_progress"])
                self.assertFalse(retried.is_set())
            finally:
                release.set()
            self.assertTrue(retried.wait(2))
            self.wait_for_completion()
            self.assertEqual(len(calls), 2)
            self.close_workers()

    def test_failed_refresh_completes_without_clearing_saved_values_or_claiming_freshness(self):
        self.dashboard.weather.update(available=True, temperature_f=52, dewpoint_f=48,
                                      relative_humidity_percent=87, observed_at="2026-01-01T00:00:00Z")
        with patch.object(self.dashboard, "refresh_camera", side_effect=URLError("DNS unavailable")), \
             patch.object(self.dashboard, "refresh_weather", side_effect=URLError("DNS unavailable")), \
             patch.object(self.dashboard, "refresh_conditions", side_effect=URLError("DNS unavailable")), \
             patch.object(self.dashboard, "refresh_alerts", side_effect=URLError("DNS unavailable")), \
             patch.object(server.LOG, "warning"):
            self.dashboard.request_refresh()
            self.start_workers()
            self.wait_for_completion()
            weather = self.dashboard.snapshot()["weather"]
            self.assertEqual(weather["temperature_f"], 52)
            self.assertTrue(weather["stale"])
            self.assertIsNotNone(weather["error"])
            self.close_workers()

    def test_refresh_cooldown_is_global_and_uses_monotonic_time(self):
        self.dashboard.last_refresh_request = 100
        with patch.object(server.time, "monotonic", return_value=129.1):
            self.assertEqual(self.dashboard.request_refresh(), {"accepted": False, "retry_after_seconds": 1})
        with patch.object(server.time, "monotonic", return_value=130):
            self.assertTrue(self.dashboard.request_refresh()["accepted"])

    def test_network_retry_stays_one_minute_after_many_failures(self):
        for error in (URLError("DNS unavailable"), TimeoutError("timeout"), ConnectionError("offline")):
            self.assertEqual(server.retry_delay(error, 133), 60)
        self.assertEqual(server.retry_delay(HTTPError("https://source.example", 429, "rate limited", {}, None), 133), 1800)
        self.assertEqual(server.retry_delay(ValueError("provider placeholder"), 133), 1800)


class RefreshHTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dashboard = server.Dashboard(config(), self.temp.name)
        self.httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        self.httpd.daemon_threads = True
        self.httpd.dashboard = self.dashboard
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.close_server)

    def close_server(self):
        self.dashboard.close()
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=2)

    def request(self, method="POST", path="/api/refresh", headers=None, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.httpd.server_port, timeout=2)
        try:
            connection.request(method, path, body=body, headers=headers or {})
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()

    def headers(self):
        return {"Origin": f"http://127.0.0.1:{self.httpd.server_port}", "X-Kiosk-Refresh": "1"}

    def test_same_origin_post_queues_work_and_returns_immediately(self):
        with patch.object(feeds, "fetch", side_effect=AssertionError("HTTP handler must not fetch providers")):
            status, headers, body = self.request(headers=self.headers())
        self.assertEqual(status, 202)
        self.assertTrue(json.loads(body)["accepted"])
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertTrue(self.dashboard.snapshot()["refresh"]["in_progress"])
        self.assertTrue(all(event.is_set() for event in self.dashboard.source_events.values()))
        self.assertEqual(self.request(headers=self.headers())[0], 429)

    def test_cross_origin_missing_header_and_cross_site_requests_cannot_refresh(self):
        for headers in ({}, {"Origin": "https://other.example", "X-Kiosk-Refresh": "1"},
                        {"Origin": self.headers()["Origin"]},
                        {**self.headers(), "Sec-Fetch-Site": "cross-site"}):
            with self.subTest(headers=headers):
                self.assertEqual(self.request(headers=headers)[0], 403)
        self.assertIsNone(self.dashboard.snapshot()["refresh"]["requested_at"])

    def test_only_empty_post_to_exact_refresh_path_can_queue_work(self):
        self.assertEqual(self.request(method="GET")[0], 404)
        self.assertEqual(self.request(path="/api/restart", headers=self.headers())[0], 404)
        self.assertEqual(self.request(headers=self.headers(), body=b"anything")[0], 400)
        self.assertIsNone(self.dashboard.snapshot()["refresh"]["requested_at"])
