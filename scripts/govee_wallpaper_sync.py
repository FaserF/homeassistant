#!/usr/bin/env python3
"""Hybrid Govee H6199 RGBIC segment sync for tv_screensaver_wallpaper webhook.

Reads the existing Govee OpenAPI key locally from /config/.storage/core.config_entries,
never prints secrets, samples 15 perimeter edge zones from image_url when Pillow is
available, groups segments into up to 5 smooth zones to minimize API calls, and returns
a JSON status object with fallback=true on any error so HA falls back to whole-strip RGB.
"""

from __future__ import annotations

import colorsys
import io
import json
import sys
import urllib.error
import urllib.request
import uuid

GOVEE_DEVICE = "62:C1:C7:33:34:36:77:6D"
GOVEE_SKU = "H6199"
GOVEE_URL = "https://openapi.api.govee.com/router/api/v1/device/control"
CONFIG_ENTRIES = "/config/.storage/core.config_entries"
NUM_SEGMENTS = 15


def _clamp_rgb(rgb: list[int] | tuple[int, ...], sat_cap: float = 0.85) -> list[int]:
    r, g, b = (max(0, min(255, int(v))) for v in rgb[:3])
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    s = min(s, sat_cap)
    rr, gg, bb = colorsys.hsv_to_rgb(h, s, max(v, 0.12))
    return [int(round(rr * 255)), int(round(gg * 255)), int(round(bb * 255))]


def _pack_rgb(rgb: list[int]) -> int:
    return (int(rgb[0]) << 16) | (int(rgb[1]) << 8) | int(rgb[2])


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
    req = urllib.request.Request(image_url, headers={"User-Agent": "HA-WallpaperSync/1.0"})
    with urllib.request.urlopen(req, timeout=5) as resp:
        data = resp.read()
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

    band_x = max(1, w // 6)
    band_y = max(1, h // 6)
    segs: list[list[int]] = []
    # 5 left (bottom -> top)
    for i in range(5):
        y1 = h - int(i * (h / 5))
        y0 = h - int((i + 1) * (h / 5))
        segs.append(avg_box(0, y0, band_x, y1))
    # 5 top (left -> right)
    for i in range(5):
        x0 = int(i * (w / 5))
        x1 = int((i + 1) * (w / 5))
        segs.append(avg_box(x0, 0, x1, band_y))
    # 5 right (top -> bottom)
    for i in range(5):
        y0 = int(i * (h / 5))
        y1 = int((i + 1) * (h / 5))
        segs.append(avg_box(w - band_x, y0, w, y1))

    avg_all = avg_box(0, 0, w, h)
    return segs, avg_all


def _expand_segments(raw_segs: list[list[int]], fallback_rgb: list[int], sat_cap: float) -> list[list[int]]:
    if not raw_segs:
        return [_clamp_rgb(fallback_rgb, sat_cap) for _ in range(NUM_SEGMENTS)]
    cleaned = [_clamp_rgb(s, sat_cap) for s in raw_segs if isinstance(s, (list, tuple)) and len(s) >= 3]
    if not cleaned:
        return [_clamp_rgb(fallback_rgb, sat_cap) for _ in range(NUM_SEGMENTS)]
    if len(cleaned) == NUM_SEGMENTS:
        return cleaned
    # Nearest/linear stretch to 15 segments
    out: list[list[int]] = []
    m = len(cleaned)
    for i in range(NUM_SEGMENTS):
        idx = int(round(i * (m - 1) / (NUM_SEGMENTS - 1))) if NUM_SEGMENTS > 1 else 0
        out.append(cleaned[idx])
    return out


def _group_into_zones(segs: list[list[int]]) -> list[tuple[list[int], list[int]]]:
    # Group 15 segments into 5 smooth zones of 3 segments each to respect OpenAPI rate limits.
    zones: list[tuple[list[int], list[int]]] = []
    for z in range(0, NUM_SEGMENTS, 3):
        idxs = list(range(z, min(z + 3, NUM_SEGMENTS)))
        chunk = [segs[i] for i in idxs]
        n = len(chunk)
        avg = [
            sum(c[0] for c in chunk) // n,
            sum(c[1] for c in chunk) // n,
            sum(c[2] for c in chunk) // n,
        ]
        zones.append((idxs, avg))
    return zones


def _govee_post(api_key: str, capability: dict) -> tuple[int, str]:
    body = json.dumps(
        {
            "requestId": str(uuid.uuid4()),
            "payload": {
                "sku": GOVEE_SKU,
                "device": GOVEE_DEVICE,
                "capability": capability,
            },
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        GOVEE_URL,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Govee-API-Key": api_key,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=6) as resp:
        return resp.status, resp.read().decode("utf-8", errors="replace")


def main() -> None:
    raw = sys.argv[1] if len(sys.argv) > 1 else "{}"
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as err:
        print(json.dumps({"ok": False, "fallback": True, "avg_rgb": [255, 175, 110], "error": f"bad json: {err}"}))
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
        except Exception as err:
            # Continue with supplied avg_rgb
            sys.stderr.write(f"image sample failed: {err}\n")

    segs = _expand_segments(raw_segs, avg_rgb, sat_cap)
    zones = _group_into_zones(segs)

    if dry_run:
        print(json.dumps({"ok": True, "mode": "dry_run", "avg_rgb": avg_rgb, "zones": len(zones), "sample_zone0": zones[0]}))
        return

    try:
        api_key = _load_api_key()
        for idxs, z_rgb in zones:
            status, _ = _govee_post(
                api_key,
                {
                    "type": "devices.capabilities.segment_color_setting",
                    "instance": "segmentedColorRgb",
                    "value": {
                        "segment": idxs,
                        "rgb": _pack_rgb(z_rgb),
                    },
                },
            )
            if status >= 400:
                print(json.dumps({"ok": False, "fallback": True, "avg_rgb": avg_rgb, "error": f"http {status}"}))
                return
        print(json.dumps({"ok": True, "mode": "segments", "avg_rgb": avg_rgb, "zones": len(zones)}))
    except urllib.error.HTTPError as err:
        print(json.dumps({"ok": False, "fallback": True, "avg_rgb": avg_rgb, "error": f"http {err.code}"}))
    except Exception as err:
        print(json.dumps({"ok": False, "fallback": True, "avg_rgb": avg_rgb, "error": str(err)[:120]}))


if __name__ == "__main__":
    main()

