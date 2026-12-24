"""Collect public observations, run descriptive analytics, and write research_data.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from skinlab.analytics.anomalies import anomaly_report
from skinlab.analytics.liquidity import liquidity_report
from skinlab.analytics.reliability import reliability_report
from skinlab.analytics.sentiment import classify_announcements
from skinlab.analytics.supply import supply_report
from skinlab.analytics.volatility import volatility_report
from skinlab.constants import (
    DEFAULT_MARKET_HASH_NAMES,
    DISCLAIMER,
    SCHEMA_NOTE,
)
from skinlab.http_client import FetchError
from skinlab.ids import item_id
from skinlab.schema import validate_research_data
from skinlab.sources import bymykel, skinport, steam_web, steamcharts, waxpeer
from skinlab.sources.registry import catalog_for_export
from skinlab.sources.unavailable import probe_unavailable
from skinlab.timeutil import to_z, utc_now

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXPORT = ROOT / "research_data.json"


def collect_research_data(
    market_hash_names: list[str] | None = None,
    probe_gaps: bool = True,
) -> dict[str, Any]:
    names = list(market_hash_names or DEFAULT_MARKET_HASH_NAMES)
    wanted = set(names)
    retrieved_at = to_z(utc_now())
    observations: list[dict[str, Any]] = []
    items: list[dict[str, Any]] = []
    gaps: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    used_sources: set[str] = set()
    population_current = None
    population_history: list[dict[str, Any]] = []
    announcements: list[dict[str, Any]] = []

    skins = crates = collections = None
    try:
        skins = bymykel.fetch_skins()
        crates = bymykel.fetch_crates()
        collections = bymykel.fetch_collections()
        used_sources.add("bymykel_csgo_api")
        events.append(_event("bymykel_csgo_api", "ok", retrieved_at, "Fetched skins, crates, and collections JSON."))
    except (FetchError, ValueError) as exc:
        gaps.append(_gap("gap-bymykel", "Item characteristics", "bymykel_csgo_api", str(exc), retrieved_at, getattr(exc, "status_code", None)))
        events.append(_event("bymykel_csgo_api", "unavailable", retrieved_at, str(exc), getattr(exc, "status_code", None)))

    for name in names:
        characteristics = (
            bymykel.characteristics_for(name, skins or [], crates or [], collections or [])
            if skins is not None
            else {
                "item_kind": "other",
                "wear": None,
                "stattrak": None,
                "souvenir": None,
                "rarity": None,
                "min_float": None,
                "max_float": None,
                "paint_index": None,
                "collection_names": [],
                "crate_names": [],
                "collection_availability": None,
                "characteristics_source_id": None,
            }
        )
        items.append(
            {
                "item_id": item_id(name),
                "market_hash_name": name,
                **characteristics,
            }
        )

    try:
        skinport_items = skinport.fetch_items()
        observations.extend(skinport.listing_observations(skinport_items, wanted, retrieved_at))
        used_sources.add("skinport")
        events.append(_event("skinport", "ok", retrieved_at, f"Fetched {len(skinport_items)} Skinport listing rows."))
    except (FetchError, ValueError) as exc:
        gaps.append(_gap("gap-skinport-items", "Skinport listing prices", "skinport", str(exc), retrieved_at, getattr(exc, "status_code", None)))
        events.append(_event("skinport", "unavailable", retrieved_at, str(exc), getattr(exc, "status_code", None)))

    try:
        history = skinport.fetch_sales_history(names)
        observations.extend(skinport.sale_observations(history, wanted, retrieved_at))
        used_sources.add("skinport")
        events.append(_event("skinport", "ok", retrieved_at, f"Fetched Skinport sales history for {len(history)} requested names."))
    except (FetchError, ValueError) as exc:
        gaps.append(_gap("gap-skinport-history", "Skinport completed sales", "skinport", str(exc), retrieved_at, getattr(exc, "status_code", None)))
        events.append(_event("skinport", "partial", retrieved_at, str(exc), getattr(exc, "status_code", None)))

    try:
        waxpeer_items = waxpeer.fetch_prices()
        observations.extend(waxpeer.observations(waxpeer_items, wanted, retrieved_at))
        used_sources.add("waxpeer")
        events.append(_event("waxpeer", "ok", retrieved_at, f"Fetched {len(waxpeer_items)} Waxpeer price rows."))
    except (FetchError, ValueError) as exc:
        gaps.append(_gap("gap-waxpeer", "Waxpeer listing minima", "waxpeer", str(exc), retrieved_at, getattr(exc, "status_code", None)))
        events.append(_event("waxpeer", "unavailable", retrieved_at, str(exc), getattr(exc, "status_code", None)))

    try:
        players = steam_web.fetch_current_players()
        population_current = steam_web.current_population_record(players, retrieved_at)
        used_sources.add("steam_web_api")
        events.append(_event("steam_web_api", "ok", retrieved_at, f"Current CS2 players: {players['player_count']}."))
    except (FetchError, ValueError) as exc:
        gaps.append(_gap("gap-steam-players", "Current CS2 player count", "steam_web_api", str(exc), retrieved_at, getattr(exc, "status_code", None)))
        events.append(_event("steam_web_api", "unavailable", retrieved_at, str(exc), getattr(exc, "status_code", None)))

    try:
        news = steam_web.fetch_announcements()
        announcements = classify_announcements(steam_web.announcement_records(news))
        used_sources.add("steam_web_api")
        events.append(_event("steam_web_api", "ok", retrieved_at, f"Fetched {len(announcements)} official Steam announcements."))
    except (FetchError, ValueError) as exc:
        gaps.append(_gap("gap-steam-news", "Official CS2 announcements", "steam_web_api", str(exc), retrieved_at, getattr(exc, "status_code", None)))
        events.append(_event("steam_web_api", "partial", retrieved_at, str(exc), getattr(exc, "status_code", None)))

    try:
        chart = steamcharts.fetch_chart()
        population_history = steamcharts.history_records(chart)
        used_sources.add("steamcharts")
        events.append(_event("steamcharts", "ok", retrieved_at, f"Fetched {len(chart)} Steam Charts points; exported {len(population_history)}."))
    except (FetchError, ValueError) as exc:
        gaps.append(_gap("gap-steamcharts", "Historical CS2 player counts", "steamcharts", str(exc), retrieved_at, getattr(exc, "status_code", None)))
        events.append(_event("steamcharts", "unavailable", retrieved_at, str(exc), getattr(exc, "status_code", None)))

    if probe_gaps:
        extra_gaps, extra_events = probe_unavailable(retrieved_at)
        gaps.extend(extra_gaps)
        events.extend(extra_events)

    gaps.append(
        {
            "gap_id": "gap-total-item-supply",
            "topic": "Total CS2 item supply / unboxed counts",
            "source_id": None,
            "reason": (
                "No permitted public source in this run reported the total number of copies of an "
                "item that exist. Marketplace listing counts are not global supply."
            ),
            "attempted_at": retrieved_at,
            "http_status": None,
        }
    )
    gaps.append(
        {
            "gap_id": "gap-community-sentiment",
            "topic": "Community sentiment from forums or social platforms",
            "source_id": "reddit",
            "reason": (
                "Reddit logged-out access failed and no API credentials are used. Sentiment in this "
                "export is limited to official Steam announcement text that was actually fetched."
            ),
            "attempted_at": retrieved_at,
            "http_status": None,
        }
    )
    gaps.append(
        {
            "gap_id": "gap-macro-series",
            "topic": "Macroeconomic time series aligned to skin prices",
            "source_id": None,
            "reason": (
                "Methodology for macro influence is documented, but this export does not attach "
                "CPI, FX, or rates series. Those observations were not collected in this run."
            ),
            "attempted_at": retrieved_at,
            "http_status": None,
        }
    )

    observations.sort(key=lambda row: (row["observed_at"], row["observation_id"]))
    items.sort(key=lambda row: row["item_id"])

    payload = {
        "schema_version": "1.0",
        "schema_status": "provisional",
        "schema_file": "schema.provisional.json",
        "schema_note": SCHEMA_NOTE,
        "generated_at": retrieved_at,
        "currency": "USD",
        "disclaimer": DISCLAIMER,
        "sources": catalog_for_export(used_sources),
        "items": items,
        "observations": observations,
        "population": {
            "current": population_current,
            "history": population_history,
        },
        "announcements": announcements,
        "analytics": {
            "disclaimer": DISCLAIMER,
            "volatility": volatility_report(observations),
            "liquidity": liquidity_report(observations),
            "supply": supply_report(observations),
            "anomalies": anomaly_report(observations),
            "reliability": reliability_report(observations),
        },
        "data_gaps": gaps,
        "collection_log": events,
    }
    errors = validate_research_data(payload)
    if errors:
        raise ValueError("research_data.json failed validation:\n" + "\n".join(errors[:20]))
    return payload


def write_research_data(path: Path | None = None, **kwargs: Any) -> Path:
    target = Path(path) if path else DEFAULT_EXPORT
    payload = collect_research_data(**kwargs)
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return target


def _event(source_id, status, retrieved_at, detail, http_status=None):
    return {
        "source_id": source_id,
        "status": status,
        "retrieved_at": retrieved_at,
        "detail": detail,
        "http_status": http_status,
    }


def _gap(gap_id, topic, source_id, reason, attempted_at, http_status):
    return {
        "gap_id": gap_id,
        "topic": topic,
        "source_id": source_id,
        "reason": reason,
        "attempted_at": attempted_at,
        "http_status": http_status,
    }
