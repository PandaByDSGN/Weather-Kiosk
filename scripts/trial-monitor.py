#!/usr/bin/env python3
"""Collect bounded, once-per-minute measurements during the 24-hour Pi trial."""

import argparse
import json
from logging.handlers import RotatingFileHandler
import logging
from pathlib import Path
import subprocess
import time
from datetime import datetime, timezone
from urllib.request import build_opener, ProxyHandler
from browser_state import browser_state

ROOT = Path(__file__).resolve().parent.parent
LOCAL_HTTP = build_opener(ProxyHandler({}))


def now():
    return datetime.now(timezone.utc).isoformat()


def memory():
    values = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, value = line.split(":", 1)
        values[key] = int(value.split()[0])
    return {"available_mib": round(values["MemAvailable"] / 1024, 1),
            "swap_used_mib": round((values["SwapTotal"] - values["SwapFree"]) / 1024, 1)}


def measure():
    result = {"at": now(), **memory()}
    try:
        result["temperature_c"] = int(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000
        result["throttled"] = subprocess.check_output(["/usr/bin/vcgencmd", "get_throttled"], timeout=3, text=True).strip()
    except (OSError, subprocess.SubprocessError):
        pass
    result["load_1m"] = float(Path("/proc/loadavg").read_text().split()[0])
    try:
        with LOCAL_HTTP.open("http://127.0.0.1:8765/api/dashboard", timeout=5) as response:
            state = json.load(response)
        result["dashboard_ok"] = True
        result["server_started_at"] = state["system"]["started_at"]
        result["cameras"] = [{k: camera.get(k) for k in ("id", "available", "stale", "error", "failures", "fetch_count", "unchanged_seconds")}
                             for camera in state["cameras"]]
        result["weather_stale"] = state["weather"]["stale"]
        result["alerts_stale"] = state["alerts"]["stale"]
        result["live_configured"] = bool(state.get("live_camera"))
    except Exception as error:
        result.update(dashboard_ok=False, error=type(error).__name__)
    # Chromium RSS sums include shared pages; available system RAM is the better headroom measure.
    processes = subprocess.check_output(["ps", "-eo", "rss=,comm="], text=True, timeout=3)
    browser = [int(line.split()[0]) for line in processes.splitlines() if line.split()[-1] == "chromium"]
    result["chromium_processes"] = len(browser)
    result["chromium_rss_sum_mib"] = round(sum(browser) / 1024, 1)
    try:
        playback = browser_state()
        result["browser_probe_ok"] = True
        result["playback"] = playback
        progress_age = playback.get("last_progress_age_seconds")
        total, dropped = playback.get("total_frames"), playback.get("dropped_frames")
        playback["presented_frames"] = total - dropped if isinstance(total, int) and isinstance(dropped, int) else 0
        result["live_playback_ok"] = (playback.get("playback_state") == "live" and
                                      progress_age is not None and progress_age < 15 and
                                      not playback.get("paused") and playback.get("ready_state", 0) >= 2 and
                                      playback["presented_frames"] > 0)
    except Exception as error:
        result.update(browser_probe_ok=False, browser_probe_error=type(error).__name__, live_playback_ok=False)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hours", type=float, default=24)
    parser.add_argument("--interval", type=int, default=60)
    args = parser.parse_args()
    log_dir = ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    logger = logging.getLogger("trial")
    logger.setLevel(logging.INFO)
    logger.addHandler(RotatingFileHandler(log_dir / "trial.jsonl", maxBytes=2 * 1024 * 1024, backupCount=1))
    started = time.monotonic()
    summary = {"started_at": now(), "requested_hours": args.hours, "samples": 0,
               "dashboard_failures": 0, "browser_missing_samples": 0, "source_warning_samples": 0,
               "browser_probe_failure_samples": 0, "live_playback_warning_samples": 0,
               "weather_warning_samples": 0, "alerts_warning_samples": 0,
               "minimum_available_mib": None, "maximum_swap_used_mib": 0, "maximum_temperature_c": 0}
    previous_playback = None
    while time.monotonic() - started < args.hours * 3600:
        sample = measure()
        playback = sample.get("playback")
        if playback and previous_playback and playback["playback_generation"] == previous_playback["playback_generation"]:
            # A moving media clock alone cannot prove frames were presented.
            # A reset counter begins a new sample baseline after reconnection.
            if playback["total_frames"] is not None and previous_playback["total_frames"] is not None and playback["total_frames"] >= previous_playback["total_frames"]:
                sample["live_frame_progress"] = playback["presented_frames"] > previous_playback["presented_frames"]
                sample["live_playback_ok"] = sample["live_playback_ok"] and sample["live_frame_progress"]
        previous_playback = playback
        logger.info(json.dumps(sample))
        summary["samples"] += 1
        summary["dashboard_failures"] += not sample["dashboard_ok"]
        summary["browser_missing_samples"] += not sample["chromium_processes"]
        summary["browser_probe_failure_samples"] += not sample["browser_probe_ok"]
        summary["live_playback_warning_samples"] += bool(sample.get("live_configured") and not sample["live_playback_ok"])
        summary["weather_warning_samples"] += bool(sample.get("weather_stale"))
        summary["alerts_warning_samples"] += bool(sample.get("alerts_stale"))
        summary["source_warning_samples"] += bool(sample.get("weather_stale") or sample.get("alerts_stale") or any(camera.get("stale") or camera.get("error") for camera in sample.get("cameras", [])))
        summary["minimum_available_mib"] = min(sample["available_mib"] if summary["minimum_available_mib"] is None else summary["minimum_available_mib"], sample["available_mib"])
        summary["maximum_swap_used_mib"] = max(summary["maximum_swap_used_mib"], sample["swap_used_mib"])
        summary["maximum_temperature_c"] = max(summary["maximum_temperature_c"], sample.get("temperature_c", 0))
        summary["last_sample_at"] = sample["at"]
        summary["elapsed_hours"] = round((time.monotonic() - started) / 3600, 3)
        summary["complete"] = False
        (log_dir / "trial-summary.json").write_text(json.dumps(summary, indent=2))
        remaining = args.hours * 3600 - (time.monotonic() - started)
        time.sleep(max(0, min(args.interval, remaining)))
    summary.update(complete=True, finished_at=now(), elapsed_hours=round((time.monotonic() - started) / 3600, 3))
    (log_dir / "trial-summary.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
