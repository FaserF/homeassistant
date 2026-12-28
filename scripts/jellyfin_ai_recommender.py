#!/usr/bin/env python3
"""Autonomous Jellyfin AI Recommender.

Queries Jellyfin watch history, evaluates unwatched catalog items against user
tastes via OmniRoute, and updates the Jellyfin AI Picks collection.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import urllib.request
from typing import Any

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("jellyfin_ai_recommender")

JELLYFIN_URL = os.getenv("JELLYFIN_URL", "").rstrip("/")
JELLYFIN_USERNAME = os.getenv("JELLYFIN_USERNAME", "")
JELLYFIN_PASSWORD = os.getenv("JELLYFIN_PASSWORD", "")
JELLYFIN_DEVICE_ID = os.getenv("JELLYFIN_DEVICE_ID", "ha-jellyfin-ai-recommender")

OMNIROUTE_URL = os.getenv("OMNIROUTE_URL", "").rstrip("/")
OMNIROUTE_API_KEY = os.getenv("OMNIROUTE_API_KEY", "")
OMNIROUTE_MODEL = os.getenv("OMNIROUTE_MODEL", "gemini-assistant-cascade")

COLLECTION_NAME = "✨ AI Picks: Für Fabian"


def _require_env() -> None:
    missing = [
        name
        for name, val in (
            ("JELLYFIN_URL", JELLYFIN_URL),
            ("JELLYFIN_USERNAME", JELLYFIN_USERNAME),
            ("JELLYFIN_PASSWORD", JELLYFIN_PASSWORD),
            ("OMNIROUTE_URL", OMNIROUTE_URL),
            ("OMNIROUTE_API_KEY", OMNIROUTE_API_KEY),
        )
        if not val
    ]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")


def get_jellyfin_client() -> tuple[Any, str]:
    """Initialize authenticated Jellyfin client."""
    from jellyfin_apiclient_python import Jellyfin

    jf = Jellyfin()
    client = jf.get_client()
    client.config.app("Jellyfin-AI-Recommender", "1.0.0", "Jarvis-Worker", JELLYFIN_DEVICE_ID)
    client.config.data["auth.ssl"] = JELLYFIN_URL.startswith("https")
    client.auth.connect_to_address(JELLYFIN_URL)
    auth_res = client.auth.login(JELLYFIN_URL, JELLYFIN_USERNAME, JELLYFIN_PASSWORD)
    user_id = str((auth_res or {}).get("User", {}).get("Id") or "")
    if not user_id:
        raise RuntimeError("Failed to obtain Jellyfin User ID during login.")
    return client, user_id


def fetch_library_context(
    client: Any,
    limit_candidates: int = 35,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Fetch recent watch history and candidate unwatched items."""
    log.info("Fetching watch history from Jellyfin...")
    params = {
        "Filters": "IsPlayed", "SortBy": "DatePlayed", "SortOrder": "Descending",
        "Limit": 10, "Recursive": True, "IncludeItemTypes": "Movie,Series", "Fields": "Genres",
    }
    watched: list[dict[str, Any]] = []
    seen_titles: set[str] = set()
    for item in client.jellyfin.user_items(params=params).get("Items", []):
        title = item.get("Name")
        if title and title not in seen_titles:
            seen_titles.add(title)
            watched.append({"title": title, "type": item.get("Type"), "genres": item.get("Genres", [])})

    log.info("Fetching top unplayed candidates from Jellyfin...")
    c_params = {
        "Filters": "IsUnplayed", "SortBy": "CommunityRating", "SortOrder": "Descending",
        "Limit": limit_candidates, "Recursive": True, "IncludeItemTypes": "Movie,Series",
        "Fields": "Genres,CommunityRating,PremiereDate",
    }
    candidates: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for item in client.jellyfin.user_items(params=c_params).get("Items", []):
        iid = item.get("Id")
        if iid and iid not in seen_ids:
            seen_ids.add(iid)
            candidates.append({
                "id": iid, "title": item.get("Name"), "type": item.get("Type"),
                "genres": item.get("Genres", []),
                "rating": round(float(item.get("CommunityRating") or 0.0), 1),
                "year": str(item.get("PremiereDate") or "")[:4],
            })
    return watched, candidates


def get_ai_recommendations(
    watched: list[dict[str, Any]],
    candidates: list[dict[str, Any]],
    count: int = 8,
) -> list[dict[str, Any]]:
    """Call OmniRoute cascade to evaluate tastes and select best items."""
    log.info("Querying OmniRoute (%s) for recommendations...", OMNIROUTE_MODEL)
    system_prompt = (
        "You are an expert personalized media recommendation assistant for Jellyfin.\n"
        "Analyze recently watched titles and genres, then choose the best matching titles "
        "from the candidates list. Respond ONLY with valid JSON:\n"
        '{"picks": [{"id": "...", "title": "...", "reason": "..."}]}'
    )
    user_payload = {
        "user_recent_watch_history": watched,
        "unwatched_candidates": candidates,
        "select_count": min(count, len(candidates)),
    }
    req_data = json.dumps(
        {
            "model": OMNIROUTE_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
            ],
            "temperature": 0.4,
            "response_format": {"type": "json_object"},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{OMNIROUTE_URL}/chat/completions",
        data=req_data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {OMNIROUTE_API_KEY}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        res = json.load(resp)
    content = str(res["choices"][0]["message"]["content"])
    data = json.loads(content)
    picks = data.get("picks", [])
    return picks if isinstance(picks, list) else []


def sync_collection(client: Any, collection_name: str, item_ids: list[str]) -> str:
    """Create or update Jellyfin collection with AI picked IDs."""
    existing = client.jellyfin.user_items(
        params={"IncludeItemTypes": "BoxSet", "Recursive": True}
    ).get("Items", [])
    coll_id = next((c.get("Id") for c in existing if c.get("Name") == collection_name), None)

    if coll_id:
        curr_items = client.jellyfin.user_items(
            params={"ParentId": coll_id, "Recursive": True}
        ).get("Items", [])
        curr_ids = [str(ci["Id"]) for ci in curr_items if "Id" in ci]
        to_remove = [cid for cid in curr_ids if cid not in item_ids]
        if to_remove:
            client.jellyfin.remove_collection_items(coll_id, ",".join(to_remove))
        to_add = [iid for iid in item_ids if iid not in curr_ids]
        if to_add:
            client.jellyfin.add_collection_items(coll_id, ",".join(to_add))
    else:
        new_res = client.jellyfin.new_collection(collection_name, item_ids=",".join(item_ids))
        coll_id = new_res.get("Id")

    log.info("Collection '%s' synced with %d items.", collection_name, len(item_ids))
    return str(coll_id or "")


def main() -> int:
    parser = argparse.ArgumentParser(description="Jellyfin AI Recommender powered by OmniRoute")
    parser.add_argument("--dry-run", action="store_true", help="Print recommendations only")
    parser.add_argument("--count", type=int, default=8, help="Number of picks")
    args = parser.parse_args()

    _require_env()
    client, _user_id = get_jellyfin_client()
    watched, candidates = fetch_library_context(client)
    if not candidates:
        log.warning("No unwatched candidates found in library.")
        return 0

    picks = get_ai_recommendations(watched, candidates, count=args.count)
    log.info("Received %d recommendations from OmniRoute.", len(picks))
    for pick in picks:
        log.info("  * %s - %s", pick.get("title"), pick.get("reason"))

    picked_ids = [str(p["id"]) for p in picks if isinstance(p, dict) and p.get("id")]
    if args.dry_run or not picked_ids:
        return 0
    coll_id = sync_collection(client, COLLECTION_NAME, picked_ids)
    log.info("Updated '%s' (ID: %s).", COLLECTION_NAME, coll_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
