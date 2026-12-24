"""Probe helpers that record gaps instead of inventing observations."""

from __future__ import annotations

from skinlab.http_client import FetchError, fetch_json

# FetchError is also raised for application-level login walls that still return HTTP 200.


PROBES = [
    {
        "source_id": "csfloat",
        "topic": "CSFloat listings and recent sales",
        "url": "https://csfloat.com/api/v1/listings",
        "params": {"limit": 1, "market_hash_name": "AK-47 | Redline (Field-Tested)"},
    },
    {
        "source_id": "buff163",
        "topic": "BUFF.163 public market prices",
        "url": "https://buff.163.com/api/market/goods",
        "params": {"game": "csgo", "page_num": 1},
    },
    {
        "source_id": "dmarket",
        "topic": "DMarket public market items",
        "url": "https://api.dmarket.com/exchange/v1/market/items",
        "params": {
            "side": "market",
            "gameId": "a8db",
            "currency": "USD",
            "limit": 1,
            "title": "AK-47 | Redline (Field-Tested)",
        },
    },
    {
        "source_id": "bitskins",
        "topic": "BitSkins market search",
        "url": "https://api.bitskins.com/market/search/730",
        "params": None,
    },
    {
        "source_id": "reddit",
        "topic": "Reddit community posts for sentiment",
        "url": "https://www.reddit.com/r/GlobalOffensive/new.json",
        "params": {"limit": 3},
    },
    {
        "source_id": "steam_community_market",
        "topic": "Steam Community Market historical sale prices",
        "url": None,
        "params": None,
        "skip_reason": (
            "Not requested. Valve publishes no public CS2 market-price API, and the Steam "
            "Subscriber Agreement prohibits non-human-controlled interaction with Steam "
            "Content and Services. Historical Steam Wallet sale series are therefore a documented gap."
        ),
    },
    {
        "source_id": "steamdb",
        "topic": "SteamDB historical prices and player counts",
        "url": None,
        "params": None,
        "skip_reason": "SteamDB has no public API and prohibits scraping. Not collected.",
    },
    {
        "source_id": "csgostash",
        "topic": "CSGOStash item pages",
        "url": None,
        "params": None,
        "skip_reason": (
            "No official public API. Site is associated with a gambling platform. "
            "Characteristics were taken from ByMykel CSGO-API instead."
        ),
    },
]


def probe_unavailable(retrieved_at: str) -> tuple[list[dict], list[dict]]:
    gaps = []
    events = []
    for probe in PROBES:
        source_id = probe["source_id"]
        if probe.get("url") is None:
            reason = probe["skip_reason"]
            gaps.append(
                {
                    "gap_id": f"gap-{source_id}",
                    "topic": probe["topic"],
                    "source_id": source_id,
                    "reason": reason,
                    "attempted_at": retrieved_at,
                    "http_status": None,
                }
            )
            events.append(
                {
                    "source_id": source_id,
                    "status": "skipped",
                    "retrieved_at": retrieved_at,
                    "detail": reason,
                    "http_status": None,
                }
            )
            continue
        try:
            payload = fetch_json(probe["url"], params=probe.get("params"), timeout=20)
            if isinstance(payload, dict) and str(payload.get("code", "")).lower() in {
                "login required",
                "login_required",
            }:
                raise FetchError(
                    f"{probe['topic']} requires login",
                    status_code=200,
                    body=str(payload)[:180],
                )
            # A successful probe still does not authorize ingest if the source needs a key
            # or later policy review. Record that the endpoint answered, but do not invent
            # a full collection from a one-item probe.
            detail = (
                f"Probe of {probe['url']} succeeded, but this source was not ingested "
                "because permitted bulk collection was not established for this run."
            )
            gaps.append(
                {
                    "gap_id": f"gap-{source_id}",
                    "topic": probe["topic"],
                    "source_id": source_id,
                    "reason": detail,
                    "attempted_at": retrieved_at,
                    "http_status": 200,
                }
            )
            events.append(
                {
                    "source_id": source_id,
                    "status": "skipped",
                    "retrieved_at": retrieved_at,
                    "detail": detail,
                    "http_status": 200,
                }
            )
        except FetchError as exc:
            reason = f"{probe['topic']} unavailable: {exc}"
            if exc.body:
                reason = f"{reason}; body={exc.body[:180]}"
            gaps.append(
                {
                    "gap_id": f"gap-{source_id}",
                    "topic": probe["topic"],
                    "source_id": source_id,
                    "reason": reason,
                    "attempted_at": retrieved_at,
                    "http_status": exc.status_code,
                }
            )
            events.append(
                {
                    "source_id": source_id,
                    "status": "unavailable",
                    "retrieved_at": retrieved_at,
                    "detail": reason,
                    "http_status": exc.status_code,
                }
            )
    return gaps, events
