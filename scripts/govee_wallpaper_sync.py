#!/usr/bin/env python3
"""Hybrid Govee H6199 RGBIC segment sync for tv_screensaver_wallpaper webhook.

Reads GOVEE_DEVICE from the environment and the Govee OpenAPI key from
/config/.storage/core.config_entries, samples 15 perimeter edge zones from an
SSRF-checked image_url (5 MB cap), groups them into 5 zones, and POSTs all 5
zones in parallel. Returns JSON with fallback=true on error.
"""

from __future__ import annotations

import base64
import binascii
import colorsys
import io
import ipaddress
import json
import os
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any

GOVEE_DEVICE = os.environ.get("GOVEE_DEVICE", "").strip()
GOVEE_SKU = os.environ.get("GOVEE_SKU", "H6199").strip() or "H6199"
GOVEE_URL = "https://openapi.api.govee.com/router/api/v1/device/control"
CONFIG_ENTRIES = "/config/.storage/core.config_entries"
NUM_SEGMENTS = 15
MAX_IMAGE_BYTES = 5 * 1024 * 1024
_CGNAT_NET = ipaddress.IPv4Network(((100 << 24) | (64 << 16), 10))


def _clamp_rgb(rgb: list[int] | tuple[int, ...], sat_cap: float = 0.85) -> list[int]:
    r, g, b = (max(0, min(255, int(v))) for v in rgb[:3])
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    rr, gg, bb = colorsys.hsv_to_rgb(h, min(s, sat_cap), max(v, 0.12))
    return [round(rr * 255), round(gg * 255), round(bb * 255)]


def _pack_rgb(rgb: list[int]) -> int:
    return (int(rgb[0]) << 16) | (int(rgb[1]) << 8) | int(rgb[2])


def _validate_public_url(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("unsupported or malformed image_url")
    host = parsed.hostname
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as err:
        raise ValueError(f"dns lookup failed: {err}") from err
    if not infos:
        raise ValueError("dns returned no addresses")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
            or (ip.version == 4 and ip in _CGNAT_NET)
        ):
            raise ValueError(f"blocked non-public ip for image_url: {ip}")


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> Any:
        _validate_public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _load_api_key() -> str:
    with open(CONFIG_ENTRIES, encoding="utf-8") as fh:
        ce = json.load(fh)
    for entry in ce.get("data", {}).get("entries", []):
        if entry.get("domain") == "govee":
            key = (entry.get("data") or {}).get("api_key") or (entry.get("options") or {}).get("api_key")
            if key:
                return str(key)
    raise RuntimeError("govee api_key not found in core.config_entries")


def _sample_edge_zones(image_url: str) -> tuple[list[list[int]], list[int]] | None:
    try:
        from PIL import Image
    except ImportError:
        return None
    _validate_public_url(image_url)
    opener = urllib.request.build_opener(_SafeRedirectHandler())
    req = urllib.request.Request(image_url, headers={"User-Agent": "HA-WallpaperSync/1.0"})
    with opener.open(req, timeout=5) as resp:
        data = resp.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError("image exceeds 5 MB limit")

    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.thumbnail((160, 90))
    w, h = img.size

    def avg_box(x0: int, y0: int, x1: int, y1: int) -> list[int]:
        crop = img.crop((max(0, x0), max(0, y0), max(1, min(w, x1)), max(1, min(h, y1))))
        px = list(crop.getdata())
        if not px:
            return [255, 170, 90]
        n = len(px)
        return [sum(p[0] for p in px) // n, sum(p[1] for p in px) // n, sum(p[2] for p in px) // n]

    band_x, band_y = max(1, w // 6), max(1, h // 6)
    segs: list[list[int]] = []
    for i in range(5):
        segs.append(avg_box(0, h - int((i + 1) * (h / 5)), band_x, h - int(i * (h / 5))))
    for i in range(5):
        segs.append(avg_box(int(i * (w / 5)), 0, int((i + 1) * (w / 5)), band_y))
    for i in range(5):
        segs.append(avg_box(w - band_x, int(i * (h / 5)), w, int((i + 1) * (h / 5))))
    return segs, avg_box(0, 0, w, h)


def _expand_segments(raw_segs: list[Any], fallback_rgb: list[int], sat_cap: float) -> list[list[int]]:
    cleaned = [_clamp_rgb(s, sat_cap) for s in raw_segs if isinstance(s, (list, tuple)) and len(s) >= 3]
    if not cleaned:
        return [_clamp_rgb(fallback_rgb, sat_cap) for _ in range(NUM_SEGMENTS)]
    if len(cleaned) == NUM_SEGMENTS:
        return cleaned
    m = len(cleaned)
    return [cleaned[round(i * (m - 1) / (NUM_SEGMENTS - 1))] for i in range(NUM_SEGMENTS)]


def _group_into_zones(segs: list[list[int]]) -> list[tuple[list[int], list[int]]]:
    zones: list[tuple[list[int], list[int]]] = []
    for z in range(0, NUM_SEGMENTS, 3):
        idxs = list(range(z, min(z + 3, NUM_SEGMENTS)))
        chunk = [segs[i] for i in idxs]
        n = len(chunk)
        zones.append((idxs, [sum(c[k] for c in chunk) // n for k in range(3)]))
    return zones


def _govee_post(api_key: str, device: str, idxs: list[int], z_rgb: list[int]) -> int:
    body = json.dumps(
        {
            "requestId": str(uuid.uuid4()),
            "payload": {
                "sku": GOVEE_SKU,
                "device": device,
                "capability": {
                    "type": "devices.capabilities.segment_color_setting",
                    "instance": "segmentedColorRgb",
                    "value": {"segment": idxs, "rgb": _pack_rgb(z_rgb)},
                },
            },
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        GOVEE_URL,
        data=body,
        headers={"Content-Type": "application/json", "Govee-API-Key": api_key},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=6) as resp:
        resp.read()
        return int(resp.status)


def _parse_raw_payload(argv: list[str]) -> str:
    if len(argv) >= 3 and argv[1] == "--b64":
        return base64.b64decode(argv[2]).decode("utf-8")
    return argv[1] if len(argv) > 1 else "{}"


def main() -> None:
    try:
        payload = json.loads(_parse_raw_payload(sys.argv))
    except (binascii.Error, UnicodeDecodeError, json.JSONDecodeError) as err:
        print(json.dumps({"ok": False, "fallback": True, "avg_rgb": [255, 175, 110], "error": f"bad payload: {err}"}))
        return

    sat_cap = float(payload.get("sat_cap", 0.80))
    dry_run = bool(payload.get("dry_run", False))
    raw_rgb = payload.get("rgb")
    avg_rgb = _clamp_rgb(raw_rgb, sat_cap) if isinstance(raw_rgb, (list, tuple)) and len(raw_rgb) >= 3 else [255, 175, 110]
    raw_segs = payload.get("segments") if isinstance(payload.get("segments"), list) else []
    image_url = str(payload.get("image_url") or "").strip()

    if not raw_segs and image_url.startswith(("http://", "https://")):
        try:
            sampled = _sample_edge_zones(image_url)
            if sampled is not None:
                raw_segs, img_avg = sampled
                if not raw_rgb:
                    avg_rgb = _clamp_rgb(img_avg, sat_cap)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as err:
            sys.stderr.write(f"image sample failed: {err}\n")

    zones = _group_into_zones(_expand_segments(raw_segs, avg_rgb, sat_cap))
    if dry_run:
        print(json.dumps({"ok": True, "mode": "dry_run", "avg_rgb": avg_rgb, "zones": len(zones), "sample_zone0": zones[0]}))
        return

    if not GOVEE_DEVICE:
        print(json.dumps({"ok": False, "fallback": True, "avg_rgb": avg_rgb, "error": "GOVEE_DEVICE env not set"}))
        return

    try:
        api_key = _load_api_key()
        with ThreadPoolExecutor(max_workers=5) as pool:
            statuses = list(pool.map(lambda z: _govee_post(api_key, GOVEE_DEVICE, z[0], z[1]), zones))
        bad = [s for s in statuses if s >= 400]
        if bad:
            print(json.dumps({"ok": False, "fallback": True, "avg_rgb": avg_rgb, "error": f"http {bad[0]}"}))
            return
        print(json.dumps({"ok": True, "mode": "segments", "avg_rgb": avg_rgb, "zones": len(zones)}))
    except urllib.error.HTTPError as err:
        print(json.dumps({"ok": False, "fallback": True, "avg_rgb": avg_rgb, "error": f"http {err.code}"}))
    except (urllib.error.URLError, TimeoutError, OSError, RuntimeError, ValueError, json.JSONDecodeError) as err:
        print(json.dumps({"ok": False, "fallback": True, "avg_rgb": avg_rgb, "error": str(err)[:120]}))


if __name__ == "__main__":
    main()
