#!/usr/bin/env python3
"""Read kiosk playback state through Chromium's loopback-only debug port."""

import base64
import hashlib
import json
import os
import socket
import struct
import time
from urllib.parse import urlsplit
from urllib.request import build_opener, ProxyHandler

LOCAL_HTTP = build_opener(ProxyHandler({}))

EXPRESSION = """(() => {
  const v = document.querySelector('video');
  const q = v?.getVideoPlaybackQuality?.();
  const progressed = Number(v?.dataset.lastProgressAt || 0);
  const liveStatus = document.getElementById('live-status');
  const clock = Date.parse(document.getElementById('clock-time')?.dateTime);
  return {video_present: Boolean(v), playback_state: v?.dataset.playbackState || null,
    clock_age_seconds: Number.isFinite(clock) ? (Date.now() - clock) / 1000 : null,
    page_started_at: performance.timeOrigin,
    current_time: v?.currentTime || 0, paused: v?.paused ?? null,
    ready_state: v?.readyState ?? null, width: v?.videoWidth || 0, height: v?.videoHeight || 0,
    total_frames: q?.totalVideoFrames ?? null, dropped_frames: q?.droppedVideoFrames ?? null,
    playback_generation: v?.currentSrc || null,
    last_progress_age_seconds: progressed ? Math.max(0, (Date.now()-progressed)/1000) : null,
    hero_name: document.querySelector('#hero-camera .camera-name')?.textContent,
    hero_status: liveStatus && !liveStatus.hidden ? liveStatus.textContent : document.querySelector('#hero-camera .camera-status')?.textContent,
    readings: ['temperature','humidity','dew-point'].map(id => document.getElementById(id)?.textContent)};
})()"""


class TimedConnection:
    def __init__(self, connection):
        self.connection = connection
        self.deadline = time.monotonic() + 3

    def recv(self, size):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Browser diagnostic deadline exceeded")
        self.connection.settimeout(remaining)
        return self.connection.recv(size)

    def sendall(self, body):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Browser diagnostic deadline exceeded")
        self.connection.settimeout(remaining)
        self.connection.sendall(body)


def read_exact(connection, size):
    value = bytearray()
    while len(value) < size:
        chunk = connection.recv(size - len(value))
        if not chunk:
            raise OSError("Browser diagnostic connection closed")
        value.extend(chunk)
    return bytes(value)


def send_frame(connection, body, opcode=1):
    mask = os.urandom(4)
    size = len(body)
    if size < 126:
        header = bytes((0x80 | opcode, 0x80 | size))
    else:
        header = bytes((0x80 | opcode, 0x80 | 126)) + struct.pack("!H", size)
    connection.sendall(header + mask + bytes(value ^ mask[i % 4] for i, value in enumerate(body)))


def read_message(connection):
    message = bytearray()
    for _ in range(100):
        first, second = read_exact(connection, 2)
        opcode = first & 15
        size = second & 127
        if size == 126:
            size = struct.unpack("!H", read_exact(connection, 2))[0]
        elif size == 127:
            size = struct.unpack("!Q", read_exact(connection, 8))[0]
        if size + len(message) > 65536 or second & 128:
            raise ValueError("Unexpected browser diagnostic frame")
        body = read_exact(connection, size)
        if opcode == 8:
            raise OSError("Browser diagnostic connection closed")
        if opcode == 9:
            send_frame(connection, body, opcode=10)
            continue
        if opcode == 10:
            continue
        if opcode not in (0, 1):
            raise ValueError("Unexpected browser diagnostic message")
        message.extend(body)
        if first & 0x80:
            return json.loads(message)
    raise ValueError("Too many browser diagnostic fragments")


def browser_state():
    with LOCAL_HTTP.open("http://127.0.0.1:9222/json/list", timeout=3) as response:
        targets = json.load(response)
    target = next(item for item in targets if item.get("type") == "page"
                  and item.get("url", "").rstrip("/") == "http://127.0.0.1:8765")
    endpoint = urlsplit(target["webSocketDebuggerUrl"])
    if endpoint.scheme != "ws" or endpoint.hostname != "127.0.0.1" or endpoint.port != 9222:
        raise ValueError("Browser diagnostic endpoint must stay on loopback")
    if not endpoint.path.startswith("/devtools/page/") or "\r" in endpoint.path or "\n" in endpoint.path:
        raise ValueError("Unexpected browser diagnostic target")
    with socket.create_connection(("127.0.0.1", 9222), timeout=3) as raw_connection:
        connection = TimedConnection(raw_connection)
        key = base64.b64encode(os.urandom(16)).decode()
        request = (f"GET {endpoint.path} HTTP/1.1\r\nHost: 127.0.0.1:9222\r\n"
                   f"Upgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
                   "Sec-WebSocket-Version: 13\r\n\r\n")
        connection.sendall(request.encode())
        headers = bytearray()
        while not headers.endswith(b"\r\n\r\n"):
            if len(headers) >= 8192:
                raise ValueError("Browser diagnostic handshake is too large")
            headers.extend(read_exact(connection, 1))
        lines = headers.decode("ascii").split("\r\n")
        expected = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        fields = dict(line.split(":", 1) for line in lines[1:] if ":" in line)
        fields = {name.lower(): value.strip() for name, value in fields.items()}
        if " 101 " not in lines[0] or fields.get("sec-websocket-accept") != expected:
            raise ValueError("Browser diagnostic handshake failed")
        send_frame(connection, json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {
            "expression": EXPRESSION, "returnByValue": True, "timeout": 2000}}).encode())
        for _ in range(100):
            result = read_message(connection)
            if result.get("id") == 1:
                if "error" in result or "exceptionDetails" in result.get("result", {}):
                    raise ValueError("Browser diagnostic evaluation failed")
                return result["result"]["result"]["value"]
    raise ValueError("Browser diagnostic result was not returned")


if __name__ == "__main__":
    print(json.dumps(browser_state(), indent=2))
