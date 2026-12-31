#!/usr/bin/env python3
"""One local kiosk check per systemd timer tick. Keep state in the user runtime directory."""

from http.client import HTTPException
import json
import os
from pathlib import Path
import subprocess
import time

from browser_state import LOCAL_HTTP, browser_state


FAILURE_LIMIT = 3
COOLDOWN = 600
MAX_ATTEMPTS = 2
STABLE_CHECKS = 3


def dashboard_ready():
    with LOCAL_HTTP.open("http://127.0.0.1:8765/api/health", timeout=4) as response:
        return json.load(response).get("ok") is True


def renderer_ready():
    # The page ticks its clock once a second even in photo-only mode or offline.
    age = browser_state().get("clock_age_seconds")
    return isinstance(age, (float, int)) and abs(age) < 30


def check_service(unit, state, probe):
    # A new systemd invocation gets a clean failure streak even during a quick
    # reboot of Chromium. Keep the remaining cooldown and attempt budget.
    result = subprocess.run(["systemctl", "--user", "show", "-p", "ActiveState", "-p", "InvocationID", unit],
                            timeout=4, capture_output=True, text=True)
    fields = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
    if result.returncode or fields.get("ActiveState") != "active" or not fields.get("InvocationID"):
        return None
    if fields["InvocationID"] != state.get("invocation"):
        state.update(invocation=fields["InvocationID"], successes=0, failures=0)
    try:
        return probe()
    except (OSError, HTTPException, ValueError, KeyError, StopIteration, TypeError, AttributeError) as error:
        print(f"{unit} local probe failed ({type(error).__name__})", flush=True)
        return False


def record(state, healthy, now):
    """Require consecutive bad samples and cap recovery attempts until stable."""
    if healthy is None or now - state.get("checked_at", 0) > 180:
        state.update(failures=0, successes=0)
    state["checked_at"] = now
    if healthy is None:
        return False
    if healthy:
        state["failures"] = 0
        state["successes"] = min(STABLE_CHECKS, state.get("successes", 0) + 1)
        if state["successes"] == STABLE_CHECKS:
            state["attempts"] = 0
        return False
    state["successes"] = 0
    state["failures"] = min(FAILURE_LIMIT, state.get("failures", 0) + 1)
    if (state["failures"] < FAILURE_LIMIT or state.get("attempts", 0) >= MAX_ATTEMPTS
            or now - state.get("last_restart", -COOLDOWN) < COOLDOWN):
        return False
    state.update(failures=0, attempts=state.get("attempts", 0) + 1, last_restart=now)
    return True


def run_check(path):
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    dashboard = check_service("weather-dashboard.service", state.setdefault("dashboard", {}), dashboard_ready)
    # A blocked backend can stall browser startup. Recover it first.
    browser = check_service("weather-browser.service", state.setdefault("browser", {}), renderer_ready) if dashboard else None
    now = int(time.monotonic())
    restart = None
    for name, healthy in (("dashboard", dashboard), ("browser", browser)):
        if record(state.setdefault(name, {}), healthy, now):
            restart = f"weather-{name}.service"
    # Record the cooldown before asking systemd to act. Never start a stopped unit.
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(state), encoding="utf-8")
    temporary.replace(path)
    if restart:
        print(f"Repeated local probe failures, requesting recovery of {restart}", flush=True)
        subprocess.run(["systemctl", "--user", "--no-block", "try-restart", restart], check=True, timeout=5)


if __name__ == "__main__":
    run_check(Path(os.environ["XDG_RUNTIME_DIR"]) / "weather-kiosk-watchdog.json")
