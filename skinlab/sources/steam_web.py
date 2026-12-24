"""Keyless Steam Web API methods used for population and official announcements."""

from __future__ import annotations

from typing import Any

from skinlab.constants import APP_ID_CS2
from skinlab.http_client import fetch_json
from skinlab.timeutil import from_unix_seconds

PLAYERS_URL = "https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/"
NEWS_URL = "https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/"


def fetch_current_players() -> dict[str, Any]:
    payload = fetch_json(PLAYERS_URL, params={"appid": APP_ID_CS2})
    response = payload.get("response") or {}
    if response.get("result") != 1 or "player_count" not in response:
        raise ValueError("Steam GetNumberOfCurrentPlayers did not return a player_count")
    return response


def fetch_announcements(count: int = 12) -> list[dict[str, Any]]:
    payload = fetch_json(
        NEWS_URL,
        params={
            "appid": APP_ID_CS2,
            "count": count,
            "maxlength": 500,
            "feeds": "steam_community_announcements",
        },
    )
    items = ((payload.get("appnews") or {}).get("newsitems")) or []
    if not isinstance(items, list):
        raise ValueError("Steam GetNewsForApp did not return newsitems")
    return items


def current_population_record(response: dict[str, Any], retrieved_at: str) -> dict[str, Any]:
    return {
        "player_count": int(response["player_count"]),
        "observed_at": retrieved_at,
        "source_id": "steam_web_api",
        "attribution": {
            "source_id": "steam_web_api",
            "source_name": "Steam Web API",
            "endpoint": PLAYERS_URL,
            "retrieved_at": retrieved_at,
            "raw_field": "response.player_count",
        },
    }


def announcement_records(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    records = []
    for item in items:
        published = from_unix_seconds(item["date"]) if item.get("date") else None
        if not published:
            continue
        records.append(
            {
                "announcement_id": f"steam-news-{item.get('gid')}",
                "source_id": "steam_web_api",
                "published_at": published,
                "title": item.get("title") or "",
                "url": item.get("url") or "",
                "excerpt": (item.get("contents") or "").replace("\n", " ").strip(),
            }
        )
    records.sort(key=lambda row: row["published_at"])
    return records
