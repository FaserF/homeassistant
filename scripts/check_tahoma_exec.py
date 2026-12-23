#!/usr/bin/env python3
"""Check Somfy Overkiz cloud for recent non-HA executions targeting shutters."""

import asyncio
import json
import os
import sys
import time
import aiohttp
from pyoverkiz.auth import UsernamePasswordCredentials
from pyoverkiz.client import OverkizClient
from pyoverkiz.const import SUPPORTED_SERVERS

COOKIE_PATH = "/tmp/overkiz_cookies.jar"
WINDOW_MS = 120_000
RETRY_DELAY_S = 2.5
ACTIVE_STATES = {"INITIALIZED", "IN_PROGRESS", "QUEUED", "TRANSMITTED"}
TRACKED_COVERS = {
    "cover.wohnzimmer_links",
    "cover.wohnzimmer_rechts",
    "cover.schlafzimmer_gross",
    "cover.schlafzimmer_klein",
    "cover.kuche",
}


def resolve_device_ids(target: str) -> tuple[str, set[str]]:
    """Return (target_device_id, all_tracked_device_ids) with #channel stripped."""
    target_id = target
    tracked_ids: set[str] = set()
    try:
        with open("/config/.storage/core.entity_registry", encoding="utf-8") as fh:
            reg = json.load(fh)
        for ent in reg.get("data", {}).get("entities", []):
            eid = ent.get("entity_id", "")
            uid = str(ent.get("unique_id", "")).split("#")[0]
            if "/" in uid:
                dev_id = uid.split("/")[-1]
                if eid in TRACKED_COVERS:
                    tracked_ids.add(dev_id)
                if eid == target:
                    target_id = dev_id
    except Exception as err:
        print(f"entity_registry lookup failed: {err}", file=sys.stderr)
    return target_id, tracked_ids


def _matches_device(device_url: str, dev_id: str) -> bool:
    clean = str(device_url or "").split("#")[0].rstrip("/")
    return bool(dev_id) and (clean.endswith(f"/{dev_id}") or clean == dev_id)


def _scan_executions(current, hist, device_id: str, tracked_ids: set[str]) -> dict | None:
    for ex in current or []:
        label = (getattr(ex, "label", "") or "").strip()
        if label == "Home Assistant":
            continue
        cmds = getattr(ex, "commands", []) or []
        for c in cmds:
            url = getattr(c, "device_url", "")
            if _matches_device(url, device_id):
                return {
                    "external": True,
                    "label": label or "TaHoma",
                    "type": str(getattr(ex, "execution_type", "Immediate execution")),
                    "active": True,
                }
        if any(_matches_device(getattr(c, "device_url", ""), tid) for c in cmds for tid in tracked_ids):
            return {
                "external": True,
                "group_external": True,
                "label": label or "TaHoma Group",
                "type": str(getattr(ex, "execution_type", "Group execution")),
                "active": True,
            }

    now_ms = int(time.time() * 1000)
    for h in (hist or [])[:30]:
        label = (getattr(h, "label", "") or "").strip()
        if label == "Home Assistant":
            continue
        ev_time = getattr(h, "event_time", 0) or 0
        state = str(getattr(h, "state", ""))
        if (now_ms - ev_time) > WINDOW_MS and state not in ACTIVE_STATES:
            continue
        cmds = getattr(h, "commands", []) or []
        for c in cmds:
            if _matches_device(getattr(c, "device_url", ""), device_id):
                return {
                    "external": True,
                    "label": label or "TaHoma",
                    "type": str(getattr(h, "execution_type", "")),
                    "age_s": round(max(0, now_ms - ev_time) / 1000, 1),
                }
        if any(_matches_device(getattr(c, "device_url", ""), tid) for c in cmds for tid in tracked_ids):
            return {
                "external": True,
                "group_external": True,
                "label": label or "TaHoma Group",
                "type": str(getattr(h, "execution_type", "")),
                "age_s": round(max(0, now_ms - ev_time) / 1000, 1),
            }
    return None


async def check_external(target: str) -> dict:
    device_id, tracked_ids = resolve_device_ids(target)
    with open("/config/.storage/core.config_entries", encoding="utf-8") as fh:
        ce = json.load(fh)
    ov = [e for e in ce["data"]["entries"] if e["domain"] == "overkiz"][0]
    u, p = ov["data"]["username"], ov["data"]["password"]

    jar = aiohttp.CookieJar()
    if os.path.exists(COOKIE_PATH):
        try:
            jar.load(COOKIE_PATH)
        except Exception as err:
            print(f"cookie load failed: {err}", file=sys.stderr)

    timeout = aiohttp.ClientTimeout(total=15)
    async with aiohttp.ClientSession(cookie_jar=jar, timeout=timeout) as session:
        client = OverkizClient(
            server=SUPPORTED_SERVERS["somfy_europe"],
            credentials=UsernamePasswordCredentials(username=u, password=p),
            session=session,
        )
        logged_in = False
        if os.path.exists(COOKIE_PATH):
            try:
                current = await client.get_current_executions()
                logged_in = True
            except Exception:
                logged_in = False

        if not logged_in:
            await client.login()
            try:
                jar.save(COOKIE_PATH)
            except Exception as err:
                print(f"cookie save failed: {err}", file=sys.stderr)
            current = await client.get_current_executions()

        hist = await client.get_execution_history()
        hit = _scan_executions(current, hist, device_id, tracked_ids)
        if hit:
            return hit

        # Retry once after short delay to cover Somfy Cloud execution history propagation lag
        await asyncio.sleep(RETRY_DELAY_S)
        current2 = await client.get_current_executions()
        hist2 = await client.get_execution_history()
        hit2 = _scan_executions(current2, hist2, device_id, tracked_ids)
        if hit2:
            hit2["retried"] = True
            return hit2

    return {"external": False, "device_id": device_id}


def main() -> None:
    target = sys.argv[1] if len(sys.argv) > 1 else ""
    if not target:
        print(json.dumps({"external": False, "error": "missing target"}))
        return
    try:
        res = asyncio.run(check_external(target))
    except Exception as err:
        res = {"external": False, "error": str(err)}
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
