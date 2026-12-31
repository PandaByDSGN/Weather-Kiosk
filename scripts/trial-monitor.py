#!/usr/bin/env python3
"""Collect bounded, once-per-minute measurements during the 24-hour Pi trial."""

import argparse
import json
from logging.handlers import RotatingFileHandler
import logging
import math
from pathlib import Path
import subprocess
import time
from datetime import datetime, timezone
from browser_state import LOCAL_HTTP, browser_state

ROOT = Path(__file__).resolve().parent.parent


def now():
    return datetime.now(timezone.utc).isoformat()


def memory():
    values = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, value = line.split(":", 1)
        values[key] = int(value.split()[0])
    return {"available_mib": round(values["MemAvailable"] / 1024, 1),
            "swap_used_mib": round((values["SwapTotal"] - values["SwapFree"]) / 1024, 1)}


def source_warning(source):
    return bool(not source.get("available") or source.get("stale") or source.get("error")
                or source.get("display_unavailable"))


def record_sources(result, state):
    result["server_started_at"] = state["system"]["started_at"]
    result["cameras"] = [
        {k: camera.get(k) for k in ("id", "available", "display_unavailable", "stale", "error",
                                    "error_kind", "failures", "fetch_count", "unchanged_seconds")}
        for camera in state["cameras"]]
    for key in ("weather", "conditions", "alerts"):
        source = state[key]
        result[f"{key}_stale"] = source["stale"]
        result[f"{key}_warning"] = source_warning(source)
    weather = state["weather"]
    result["weather_fallback"] = bool(weather.get("fallback_active"))
    result["weather_station"] = weather.get("station")
    result["observed_at"] = weather.get("observed_at")
    result["weather_warning"] |= result["weather_fallback"] or any(
        weather.get(k) is None for k in ("temperature_f", "relative_humidity_percent", "dewpoint_f"))
    result["live_configured"] = bool(state.get("live_camera"))
    result["dashboard_ok"] = True


def measure():
    result = {"at": now()}
    try:
        result.update(memory())
        result["load_1m"] = float(Path("/proc/loadavg").read_text().split()[0])
    except (OSError, ValueError, KeyError, IndexError) as error:
        result["memory_error"] = type(error).__name__
    try:
        result["temperature_c"] = int(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000
        result["throttled"] = subprocess.check_output(["/usr/bin/vcgencmd", "get_throttled"], timeout=3, text=True).strip()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        result["thermal_error"] = type(error).__name__
    try:
        with LOCAL_HTTP.open("http://127.0.0.1:8765/api/dashboard", timeout=5) as response:
            state = json.load(response)
        record_sources(result, state)
    except Exception as error:
        result.update(dashboard_ok=False, error=type(error).__name__)
    # Chromium RSS sums include shared pages; available system RAM is the better headroom measure.
    try:
        processes = subprocess.check_output(["ps", "-eo", "rss=,comm="], text=True, timeout=3)
        browser = [int(line.split()[0]) for line in processes.splitlines() if line.split()[-1] == "chromium"]
        result["chromium_processes"] = len(browser)
        result["chromium_rss_sum_mib"] = round(sum(browser) / 1024, 1)
    except (OSError, ValueError, IndexError, subprocess.SubprocessError) as error:
        result["process_error"] = type(error).__name__
    try:
        playback = browser_state()
        progress_age = playback.get("last_progress_age_seconds")
        total, dropped = playback.get("total_frames"), playback.get("dropped_frames")
        playback["presented_frames"] = total - dropped if isinstance(total, int) and isinstance(dropped, int) else None
        result["live_playback_ok"] = (playback.get("playback_state") == "live" and
                                      progress_age is not None and progress_age < 15 and
                                      not playback.get("paused") and (playback.get("ready_state") or 0) >= 2 and
                                      playback["presented_frames"] != 0)
        result.update(browser_probe_ok=True, playback=playback)
    except Exception as error:
        result.update(browser_probe_ok=False, browser_probe_error=type(error).__name__, live_playback_ok=None)
    return result


def new_summary(hours):
    return {"started_at": now(), "requested_hours": hours, "samples": 0, "complete": False,
            "dashboard_failures": 0, "browser_missing_samples": 0, "source_warning_samples": 0,
            "browser_probe_failure_samples": 0, "live_playback_warning_samples": 0,
            "live_frame_progress_samples": 0, "live_frame_stalled_samples": 0,
            "live_frame_unknown_samples": 0, "camera_warnings": {}, "weather_fallback_samples": 0,
            "weather_warning_samples": 0, "conditions_warning_samples": 0, "alerts_warning_samples": 0,
            "observed_server_restarts": 0, "observed_page_reloads": 0, "telemetry_gaps": 0,
            "minimum_available_mib": None, "maximum_swap_used_mib": None, "maximum_temperature_c": None}


def summarize(summary, sample, previous):
    summary["samples"] += 1
    summary["dashboard_failures"] += not sample["dashboard_ok"]
    summary["browser_missing_samples"] += sample.get("chromium_processes") == 0
    summary["browser_probe_failure_samples"] += not sample["browser_probe_ok"]
    summary["telemetry_gaps"] += any(k in sample for k in ("process_error", "thermal_error", "memory_error"))
    if sample["dashboard_ok"]:
        started = summary.get("last_server_started_at")
        summary["observed_server_restarts"] += bool(started and started != sample["server_started_at"])
        summary["last_server_started_at"] = sample["server_started_at"]
        warnings = [camera["id"] for camera in sample["cameras"] if source_warning(camera)]
        for camera_id in warnings:
            counts = summary["camera_warnings"]
            counts[camera_id] = counts.get(camera_id, 0) + 1
        summary["weather_fallback_samples"] += sample["weather_fallback"]
        delayed = bool(warnings)
        for key in ("weather", "conditions", "alerts"):
            summary[f"{key}_warning_samples"] += sample[f"{key}_warning"]
            delayed |= sample[f"{key}_warning"]
        summary["source_warning_samples"] += delayed

    playback = sample.get("playback", {})
    prior = previous.get("playback", {})
    page = playback.get("page_started_at")
    if page:
        if summary.get("last_page_started_at") and page != summary["last_page_started_at"]:
            summary["observed_page_reloads"] += 1
        summary["last_page_started_at"] = page
    if sample.get("live_configured"):
        # Compare only adjacent measurements from the same player and page.
        # A failed probe, player reset, or absent counter is a gap.
        if (playback.get("playback_generation") and playback["playback_generation"] == prior.get("playback_generation")
                and page == prior.get("page_started_at")
                and playback.get("presented_frames") is not None and prior.get("presented_frames") is not None
                and playback["total_frames"] >= prior["total_frames"]):
            progress = playback["presented_frames"] > prior["presented_frames"]
            sample["live_frame_progress"] = progress
            sample["live_playback_ok"] &= progress
            summary["live_frame_progress_samples" if progress else "live_frame_stalled_samples"] += 1
        else:
            summary["live_frame_unknown_samples"] += 1
        summary["live_playback_warning_samples"] += sample["live_playback_ok"] is False
    for key, operation in (("available_mib", min), ("swap_used_mib", max), ("temperature_c", max)):
        if key in sample:
            field = ("minimum_" if operation is min else "maximum_") + key
            summary[field] = sample[key] if summary[field] is None else operation(summary[field], sample[key])
    summary["last_sample_at"] = sample["at"]


def archive_previous(log_dir):
    previous = [log_dir / name for name in ("trial-summary.json", "trial.jsonl", "trial.jsonl.1")]
    if any(path.exists() for path in previous):
        archive = log_dir / datetime.now(timezone.utc).strftime("trial-%Y%m%dT%H%M%S%fZ")
        archive.mkdir()
        for path in previous:
            if path.exists():
                path.rename(archive / path.name)


def save_summary(log_dir, summary):
    temp = log_dir / "trial-summary.tmp"
    temp.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    temp.replace(log_dir / "trial-summary.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hours", type=float, default=24)
    parser.add_argument("--interval", type=int, default=60)
    args = parser.parse_args()
    if not math.isfinite(args.hours) or args.hours <= 0 or args.interval < 1:
        parser.error("Duration and sampling interval must be positive")
    log_dir = ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    archive_previous(log_dir)
    logger = logging.getLogger("trial")
    logger.setLevel(logging.INFO)
    # Reserve enough room for a full day's samples even with all sources delayed.
    handler = RotatingFileHandler(log_dir / "trial.jsonl", maxBytes=8 * 1024 * 1024,
                                  backupCount=1, encoding="utf-8")
    logger.addHandler(handler)
    started = time.monotonic()
    deadline = started + args.hours * 3600
    next_check = started
    summary = new_summary(args.hours)
    previous = {}
    try:
        while time.monotonic() < deadline:
            sample = measure()
            summarize(summary, sample, previous)
            previous = sample
            logger.info(json.dumps(sample))
            summary["elapsed_hours"] = round((time.monotonic() - started) / 3600, 3)
            save_summary(log_dir, summary)
            # Maintain a fixed cadence even if a probe times out. Skip missed slots.
            next_check += args.interval
            current = time.monotonic()
            while next_check <= current:
                next_check += args.interval
            time.sleep(max(0, min(next_check, deadline) - current))
        summary.update(complete=True, finished_at=now(), elapsed_hours=round((time.monotonic() - started) / 3600, 3))
        save_summary(log_dir, summary)
    finally:
        logger.removeHandler(handler)
        handler.close()


if __name__ == "__main__":
    main()
