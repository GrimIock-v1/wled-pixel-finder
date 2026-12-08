#!/usr/bin/env python3
"""WLED Pixel Finder: small, dependency-free HTTP and DDP bridge."""

from __future__ import annotations

import ipaddress
import json
import os
import socket
import struct
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

APP_DIR = Path(__file__).resolve().parent
PORT = int(os.environ.get("PORT", "8765"))
WLED_HTTP_TIMEOUT = float(os.environ.get("WLED_HTTP_TIMEOUT", "5"))
DDP_PORT = 4048


def valid_host(value: str) -> str:
    """Accept local/private IPs and simple mDNS/local hostnames only."""
    host = value.strip().strip("[]")
    if not host or len(host) > 253 or any(c in host for c in "/?#@\\"):
        raise ValueError("Invalid WLED host")
    try:
        address = ipaddress.ip_address(host)
        if not (address.is_private or address.is_link_local or address.is_loopback):
            raise ValueError("WLED must be on the local network")
    except ValueError as exc:
        if "local network" in str(exc):
            raise
        labels = host.rstrip(".").split(".")
        if any(not label or len(label) > 63 or not label.replace("-", "a").isalnum() for label in labels):
            raise ValueError("Invalid WLED hostname")
    return host


def wled_request(host: str, path: str, payload: object | None = None) -> object:
    if not path.startswith("/json/") or ".." in path:
        raise ValueError("Unsupported WLED API path")
    data = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(
        f"http://{valid_host(host)}{path}", data=data,
        headers={"Content-Type": "application/json", "User-Agent": "wled-pixel-finder/2"},
        method="GET" if data is None else "POST",
    )
    with urllib.request.urlopen(request, timeout=WLED_HTTP_TIMEOUT) as response:
        raw = response.read()
        return json.loads(raw) if raw else {"ok": True}


def ddp_packets(rgb: bytes, destination: int = 1):
    """Yield DDP v1 PUSH packets, safely chunked below a normal Ethernet MTU."""
    max_payload = 1440
    for offset in range(0, len(rgb), max_payload):
        chunk = rgb[offset:offset + max_payload]
        last = offset + len(chunk) >= len(rgb)
        flags = 0x40 | (0x01 if last else 0)
        header = struct.pack(">BBBBIH", flags, 0, 1, destination, offset, len(chunk))
        yield header + chunk


def send_ddp(host: str, rgb: bytes) -> None:
    destination = (valid_host(host), DDP_PORT)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        for packet in ddp_packets(rgb):
            sock.sendto(packet, destination)


def frame(pixel_count: int, pixels: dict[int, tuple[int, int, int]]) -> bytes:
    if not 1 <= pixel_count <= 100000:
        raise ValueError("Pixel count must be between 1 and 100000")
    output = bytearray(pixel_count * 3)
    for index, colour in pixels.items():
        if 0 <= index < pixel_count:
            start = index * 3
            output[start:start + 3] = bytes(max(0, min(255, int(v))) for v in colour)
    return bytes(output)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(APP_DIR), **kwargs)

    def log_message(self, fmt, *args):
        print(f"{self.client_address[0]} - {fmt % args}")

    def json_response(self, status: int, value: object):
        body = json.dumps(value, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 1_000_000:
            raise ValueError("Invalid request size")
        value = json.loads(self.rfile.read(length))
        if not isinstance(value, dict):
            raise ValueError("JSON object required")
        return value

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/healthz":
            return self.json_response(200, {"ok": True})
        if parsed.path == "/api/wled":
            try:
                query = parse_qs(parsed.query)
                result = wled_request(query.get("host", [""])[0], query.get("path", ["/json/info"])[0])
                return self.json_response(200, result)
            except Exception as exc:
                return self.json_response(502, {"error": str(exc)})
        if parsed.path.startswith("/api/"):
            return self.json_response(404, {"error": "Not found"})
        if parsed.path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        try:
            data = self.read_json()
            host = valid_host(str(data.get("host", "")))
            if self.path == "/api/wled":
                result = wled_request(host, str(data.get("path", "/json/state")), data.get("payload", {}))
            elif self.path == "/api/frame":
                count = int(data["count"])
                brightness = max(1, min(255, int(data.get("brightness", 90))))
                raw_pixels = data.get("pixels", {})
                pixels = {int(k): tuple(int(c * brightness / 255) for c in v[:3]) for k, v in raw_pixels.items()}
                send_ddp(host, frame(count, pixels))
                result = {"ok": True}
            elif self.path == "/api/restore":
                # A zero-length DDP frame releases realtime control after WLED's configured timeout.
                send_ddp(host, b"")
                result = {"ok": True}
            else:
                return self.json_response(404, {"error": "Not found"})
            return self.json_response(200, result)
        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            return self.json_response(400, {"error": str(exc)})
        except (OSError, urllib.error.URLError, urllib.error.HTTPError) as exc:
            return self.json_response(502, {"error": str(exc)})


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"WLED Pixel Finder listening on 0.0.0.0:{PORT}")
    server.serve_forever()
