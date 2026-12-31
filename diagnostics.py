"""On-demand kiosk telemetry. No external checks on the startup or dashboard paths."""
from datetime import datetime, timezone
from pathlib import Path
import socket
import subprocess
import threading
import time


def system_metrics():
    result = {"cpu_c": None, "available_mib": None, "uptime_seconds": None, "throttle_flags": None}
    try:
        result["cpu_c"] = round(int(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000, 1)
    except (OSError, ValueError):
        pass
    try:
        fields = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
        result["available_mib"] = round(int(fields["MemAvailable"].split()[0]) / 1024)
    except (OSError, ValueError, KeyError, IndexError):
        pass
    try:
        result["uptime_seconds"] = int(float(Path("/proc/uptime").read_text().split()[0]))
    except (OSError, ValueError, IndexError):
        pass
    try:
        value = subprocess.check_output(["/usr/bin/vcgencmd", "get_throttled"], timeout=2,
                                        stderr=subprocess.DEVNULL, text=True)
        result["throttle_flags"] = int(value.split("=", 1)[1], 0)
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        pass
    return result


def provider_connection():
    """Distinguish DNS resolution from a connection to an existing provider."""
    status = {"dns": False, "connected": None, "checked_at": datetime.now(timezone.utc).isoformat()}
    try:
        addresses = socket.getaddrinfo("api.weather.gov", 443, type=socket.SOCK_STREAM)
    except OSError:
        return status
    if not addresses:
        return status
    status.update(dns=True, connected=False)
    deadline = time.monotonic() + 4
    for family, kind, proto, _, address in addresses:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        try:
            with socket.socket(family, kind, proto) as connection:
                connection.settimeout(min(2, remaining))
                connection.connect(address)
                status["connected"] = True
                break
        except OSError:
            continue
    return status


class Diagnostics:
    """Bound concurrent work even if the system DNS resolver is stuck."""

    def __init__(self):
        self.lock = threading.Lock()
        self.completed = threading.Event()
        self.running = False
        self.updated = None
        self.value = None

    def _measure(self):
        result = None
        try:
            result = {**system_metrics(), "network": provider_connection()}
        finally:
            with self.lock:
                self.updated = time.monotonic()
                self.value = result
                self.running = False
                self.completed.set()

    def read(self):
        with self.lock:
            if not self.running and (self.updated is None or time.monotonic() - self.updated >= 60):
                self.running = True
                self.completed.clear()
                threading.Thread(target=self._measure, daemon=True).start()
        self.completed.wait(timeout=5)
        with self.lock:
            return self.value if not self.running else None
