#!/usr/bin/env python3
"""Sync randomized-MAC router device_trackers to HA persons and clean up stale ones."""

from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import json
import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

import aiohttp

DEFAULT_RULES_PATH = Path("/config/random_mac_rules.json")
DEFAULT_API_BASE = "http://127.0.0.1:8123"
DEFAULT_WS_URL = "ws://127.0.0.1:8123/api/websocket"


def _parse_ts(value: Any) -> dt.datetime | None:
    if not value or not isinstance(value, str):
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=dt.UTC)
    return parsed.astimezone(dt.UTC)


def _match_patterns(text: str, patterns: list[re.Pattern[str]]) -> bool:
    return bool(text) and any(p.search(text) for p in patterns)


def matches_rule(
    entity: dict[str, Any],
    device: dict[str, Any] | None,
    state: dict[str, Any] | None,
    rule: dict[str, Any],
) -> bool:
    """Return True if a device_tracker entry matches a rule's host/entity patterns."""
    entity_id = str(entity.get("entity_id") or "")
    host_pats = [re.compile(p, re.IGNORECASE) for p in rule.get("host_patterns", [])]
    ent_pats = [re.compile(p, re.IGNORECASE) for p in rule.get("entity_patterns", [])]
    if _match_patterns(entity_id, ent_pats):
        return True
    candidates = [
        str(entity.get("name") or ""),
        str(entity.get("original_name") or ""),
        str((device or {}).get("name_by_user") or ""),
        str((device or {}).get("name") or ""),
        str(((state or {}).get("attributes") or {}).get("host_name") or ""),
    ]
    return any(_match_patterns(c, host_pats) for c in candidates)


def is_offline_long_enough(
    entity: dict[str, Any],
    state: dict[str, Any] | None,
    recent_home_seen: bool,
    grace_hours: float,
    now: dt.datetime,
) -> bool:
    """Decide whether a candidate tracker has been offline for at least grace_hours."""
    if recent_home_seen:
        return False
    cur_state = (state or {}).get("state")
    if cur_state == "home":
        return False
    attrs = (state or {}).get("attributes") or {}
    last_reachable = _parse_ts(attrs.get("last_time_reachable"))
    cutoff = now - dt.timedelta(hours=grace_hours)
    if last_reachable is not None:
        return last_reachable <= cutoff
    last_changed = _parse_ts((state or {}).get("last_changed"))
    created_at = _parse_ts(entity.get("created_at"))
    # Require a concrete timestamp at or before cutoff so restarts never drop active trackers.
    if last_changed is not None and last_changed <= cutoff:
        return True
    if attrs.get("restored") is True and created_at is not None and created_at <= cutoff:
        return True
    return False


def evaluate_plan(
    rules_cfg: dict[str, Any],
    entities: list[dict[str, Any]],
    devices: dict[str, dict[str, Any]],
    persons: dict[str, dict[str, Any]],
    states: dict[str, dict[str, Any]],
    recent_home_map: dict[str, bool],
    now: dt.datetime,
) -> dict[str, Any]:
    """Compute registry/person changes without side effects (unit-testable)."""
    platform = str(rules_cfg.get("platform") or "fritz")
    grace_hours = float(rules_cfg.get("grace_hours", 24))
    cutoff = now - dt.timedelta(hours=grace_hours)

    plan: dict[str, Any] = {
        "enable": [],
        "person_updates": {},
        "delete": [],
        "attached": [],
        "detached": [],
        "skipped": [],
    }
    platform_trackers = [
        e for e in entities if e.get("platform") == platform and str(e.get("entity_id", "")).startswith("device_tracker.")
    ]

    for rule in rules_cfg.get("rules", []):
        person_eid = str(rule.get("person") or "")
        person_id = person_eid.removeprefix("person.")
        person = persons.get(person_id)
        if not person:
            plan["skipped"].append({"reason": "person_missing", "person": person_eid})
            continue

        matched = [
            e
            for e in platform_trackers
            if matches_rule(e, devices.get(str(e.get("device_id") or "")), states.get(e["entity_id"]), rule)
        ]
        current_trackers = list(person.get("device_trackers") or [])
        updated_trackers = list(current_trackers)
        home_matched = {
            e["entity_id"]
            for e in matched
            if e.get("disabled_by") is None and (states.get(e["entity_id"]) or {}).get("state") == "home"
        }

        for ent in matched:
            eid = ent["entity_id"]
            st = states.get(eid)
            attrs = (st or {}).get("attributes") or {}
            dis = ent.get("disabled_by")
            if dis == "user":
                plan["skipped"].append({"reason": "disabled_by_user", "entity_id": eid})
                continue
            if dis == "integration":
                created_at = _parse_ts(ent.get("created_at"))
                if not home_matched or (created_at is not None and created_at > cutoff):
                    plan["enable"].append(eid)
                else:
                    plan["skipped"].append({"reason": "stale_disabled_duplicate", "entity_id": eid})
                continue
            # Attach active (non-restored) or home trackers first so there is zero gap.
            if eid not in updated_trackers and ((st or {}).get("state") == "home" or attrs.get("restored") is not True):
                updated_trackers.append(eid)
                plan["attached"].append({"person": person_eid, "entity_id": eid})

        # Cleanup only when at least one OTHER matched tracker is currently home.
        active_attached_home = {eid for eid in updated_trackers if eid in home_matched}
        for ent in matched:
            eid = ent["entity_id"]
            if ent.get("disabled_by") is not None:
                continue
            other_home = active_attached_home - {eid}
            if not other_home:
                continue
            st = states.get(eid)
            attrs = (st or {}).get("attributes") or {}
            if not is_offline_long_enough(ent, st, recent_home_map.get(eid, False), grace_hours, now):
                continue
            if eid in updated_trackers:
                updated_trackers.remove(eid)
                active_attached_home.discard(eid)
                plan["detached"].append({"person": person_eid, "entity_id": eid})
            if attrs.get("restored") is True:
                plan["delete"].append(eid)
            else:
                plan["skipped"].append({"reason": "still_in_router_table", "entity_id": eid})

        if updated_trackers != current_trackers:
            plan["person_updates"][person_id] = {
                "person_id": person_id,
                "name": person["name"],
                "user_id": person.get("user_id"),
                "picture": person.get("picture"),
                "device_trackers": updated_trackers,
            }

    return plan


class _HAWSClient:
    def __init__(self, ws: aiohttp.ClientWebSocketResponse) -> None:
        self._ws = ws
        self._seq = 0

    async def call(self, msg_type: str, **kwargs: Any) -> Any:
        self._seq += 1
        mid = self._seq
        await self._ws.send_json({"id": mid, "type": msg_type, **kwargs})
        while True:
            resp = await self._ws.receive_json()
            if resp.get("id") == mid:
                if not resp.get("success", False):
                    raise RuntimeError(f"HA WS {msg_type} failed: {resp.get('error')}")
                return resp.get("result")


async def _fetch_recent_home(
    session: aiohttp.ClientSession,
    api_base: str,
    headers: dict[str, str],
    entity_ids: list[str],
    cutoff: dt.datetime,
) -> dict[str, bool]:
    if not entity_ids:
        return {}
    start = quote(cutoff.strftime("%Y-%m-%dT%H:%M:%SZ"), safe="")
    filt = quote(",".join(entity_ids), safe=",")
    url = f"{api_base}/api/history/period/{start}?filter_entity_id={filt}&minimal_response&no_attributes"
    async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=20)) as resp:
        resp.raise_for_status()
        series_list = await resp.json()
    result = dict.fromkeys(entity_ids, False)
    for series in series_list or []:
        if not series:
            continue
        eid = series[0].get("entity_id")
        if eid in result:
            result[eid] = any(item.get("state") == "home" for item in series)
    return result


async def _run(rules_path: Path, dry_run: bool) -> dict[str, Any]:
    token = os.environ.get("HA_LOCAL_API_TOKEN") or os.environ.get("HA_TOKEN") or ""
    if not token:
        return {"ok": False, "error": "missing HA_LOCAL_API_TOKEN"}
    if not rules_path.is_file():
        return {"ok": False, "error": f"rules file missing: {rules_path}"}

    rules_cfg = json.loads(rules_path.read_text(encoding="utf-8"))
    api_base = os.environ.get("HA_API_BASE", DEFAULT_API_BASE).rstrip("/")
    ws_url = os.environ.get("HA_WS_URL", DEFAULT_WS_URL)
    headers = {"Authorization": f"Bearer {token}"}
    now = dt.datetime.now(dt.UTC)
    grace_hours = float(rules_cfg.get("grace_hours", 24))
    cutoff = now - dt.timedelta(hours=grace_hours)

    async with aiohttp.ClientSession() as session:
        async with session.get(f"{api_base}/api/states", headers=headers, timeout=aiohttp.ClientTimeout(total=20)) as r:
            r.raise_for_status()
            raw_states = await r.json()
        states = {s["entity_id"]: s for s in raw_states}

        async with session.ws_connect(ws_url, heartbeat=30, timeout=aiohttp.ClientTimeout(total=20)) as ws:
            hello = await ws.receive_json()
            if hello.get("type") != "auth_required":
                raise RuntimeError(f"Unexpected WS greeting: {hello.get('type')}")
            await ws.send_json({"type": "auth", "access_token": token})
            auth = await ws.receive_json()
            if auth.get("type") != "auth_ok":
                raise RuntimeError(f"HA WS auth failed: {auth.get('message')}")
            client = _HAWSClient(ws)

            entities = await client.call("config/entity_registry/list")
            devices = {d["id"]: d for d in await client.call("config/device_registry/list")}
            person_list = await client.call("person/list")
            persons = {p["id"]: p for p in person_list.get("storage", [])}

            platform = str(rules_cfg.get("platform") or "fritz")
            non_home_candidates = [
                e["entity_id"]
                for e in entities
                if e.get("platform") == platform
                and e.get("disabled_by") is None
                and str(e.get("entity_id", "")).startswith("device_tracker.")
                and (states.get(e["entity_id"]) or {}).get("state") != "home"
                and any(
                    matches_rule(e, devices.get(str(e.get("device_id") or "")), states.get(e["entity_id"]), rule)
                    for rule in rules_cfg.get("rules", [])
                )
            ]
            recent_home = await _fetch_recent_home(session, api_base, headers, non_home_candidates, cutoff)
            plan = evaluate_plan(rules_cfg, entities, devices, persons, states, recent_home, now)

            if not dry_run:
                for eid in plan["enable"]:
                    await client.call("config/entity_registry/update", entity_id=eid, disabled_by=None)
                for upd in plan["person_updates"].values():
                    await client.call("person/update", **upd)
                for eid in plan["delete"]:
                    await client.call("config/entity_registry/remove", entity_id=eid)

    return {
        "ok": True,
        "dry_run": dry_run,
        "enabled": plan["enable"],
        "attached": plan["attached"],
        "detached": plan["detached"],
        "deleted": plan["delete"],
        "skipped": plan["skipped"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES_PATH)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        result = asyncio.run(_run(args.rules, args.dry_run))
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
