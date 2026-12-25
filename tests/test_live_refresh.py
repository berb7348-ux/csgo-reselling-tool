import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from skinlab.classify import build_catalog_index, classify_item
from skinlab.live import build_live_snapshot
from skinlab.persist import persist_snapshot
from skinlab.ratelimit import RefreshTooSoon, assert_refresh_allowed, next_allowed_at
from skinlab.refresh import select_research_names
from skinlab.sources.skinport import listing_observations, sale_observations
from skinlab.sources.waxpeer import observations as waxpeer_observations
from skinlab.timeutil import to_z


def test_classify_cosmetics_from_catalog_and_names():
    index = build_catalog_index(
        {
            "stickers": [{"name": "Sticker | Shooter", "market_hash_name": None}],
            "agents": [{"name": "Bloody Darryl The Strapped | The Professionals"}],
            "music_kits": [{"name": "Valve, Counter-Strike 2"}],
            "patches": [{"market_hash_name": "Patch | Crazy Banana"}],
            "graffiti": [{"market_hash_name": "Sealed Graffiti | Blood Boiler"}],
            "keychains": [{"market_hash_name": "Charm | Lil' Ava"}],
            "crates": [{"name": "Revolution Case", "market_hash_name": "Revolution Case"}],
            "skins": [{"name": "AK-47 | Redline"}],
        }
    )
    assert classify_item("Sticker | Shooter", catalog_index=index) == "sticker"
    assert classify_item("Bloody Darryl The Strapped | The Professionals", catalog_index=index) == "agent"
    assert classify_item("Music Kit | Valve, Counter-Strike 2", catalog_index=index) == "music_kit"
    assert classify_item("Patch | Crazy Banana", catalog_index=index) == "patch"
    assert classify_item("Sealed Graffiti | Blood Boiler", catalog_index=index) == "graffiti"
    assert classify_item("Charm | Lil' Ava", catalog_index=index) == "charm"
    assert classify_item("Revolution Case", catalog_index=index) == "case"
    assert classify_item("AK-47 | Redline (Field-Tested)", catalog_index=index) == "skin"
    assert classify_item("Unknown Widget", waxpeer_type="Agents") == "agent"


def test_live_snapshot_keeps_nulls_and_does_not_invent_items():
    snapshot = build_live_snapshot(
        retrieved_at="2026-12-24T22:00:00Z",
        skinport_items=[
            {
                "market_hash_name": "Sticker | Shooter",
                "version": None,
                "currency": "USD",
                "min_price": None,
                "median_price": None,
                "mean_price": None,
                "max_price": None,
                "suggested_price": 0.12,
                "quantity": 0,
                "updated_at": 1798151713,
            }
        ],
        skinport_history=[
            {
                "market_hash_name": "Sticker | Shooter",
                "version": None,
                "currency": "USD",
                "last_24_hours": {"min": None, "max": None, "avg": None, "median": None, "volume": 0},
                "last_7_days": {"min": 0.1, "max": 0.2, "avg": 0.15, "median": 0.14, "volume": 9},
                "last_30_days": {"min": None, "max": None, "avg": None, "median": None, "volume": None},
                "last_90_days": {"min": 0.1, "max": 0.3, "avg": 0.16, "median": 0.15, "volume": 40},
            }
        ],
        waxpeer_items=[
            {
                "name": "Sticker | Shooter",
                "count": 4,
                "min": 130,
                "steam_price": 180,
                "type": "Stickers",
            }
        ],
        catalogs={"stickers": [{"name": "Sticker | Shooter"}]},
        collection_log=[],
        source_status={"skinport_items": "ok", "waxpeer": "ok"},
    )
    assert snapshot["item_counts"]["sticker"] == 1
    assert snapshot["item_counts"]["total"] == 1
    item = snapshot["items"][0]
    assert item["skinport"]["listing"]["min"] is None
    assert item["skinport"]["listing"]["volume"] is None
    assert item["skinport"]["sales"]["last_30_days"]["volume"] is None
    assert item["skinport"]["sales"]["last_7_days"]["volume"] == 9
    assert item["waxpeer"]["cash_market"]["volume"] is None
    assert item["waxpeer"]["steam_wallet"]["value_domain"] == "steam_wallet"
    assert item["waxpeer"]["cash_market"]["min"] == 0.13
    names = {row["market_hash_name"] for row in snapshot["items"]}
    assert names == {"Sticker | Shooter"}


def test_full_catalog_parsers_accept_unfiltered_rows():
    listings = listing_observations(
        [
            {
                "market_hash_name": "Patch | Crazy Banana",
                "version": None,
                "currency": "USD",
                "min_price": 1.5,
                "median_price": 1.7,
                "mean_price": 1.8,
                "max_price": 2.0,
                "suggested_price": 1.6,
                "quantity": 11,
                "updated_at": 1798151713,
            }
        ],
        None,
        "2026-12-24T22:00:00Z",
    )
    sales = sale_observations(
        [
            {
                "market_hash_name": "Patch | Crazy Banana",
                "version": None,
                "currency": "USD",
                "last_24_hours": {"min": 1.4, "max": 1.6, "avg": 1.5, "median": 1.5, "volume": 3},
                "last_7_days": {"min": 1.4, "max": 1.8, "avg": 1.5, "median": 1.5, "volume": 12},
                "last_30_days": {"min": 1.2, "max": 1.8, "avg": 1.5, "median": 1.5, "volume": 40},
                "last_90_days": {"min": 1.2, "max": 2.0, "avg": 1.6, "median": 1.5, "volume": 90},
            }
        ],
        None,
        "2026-12-24T22:00:00Z",
    )
    wax = waxpeer_observations(
        [{"name": "Patch | Crazy Banana", "count": 8, "min": 1500, "steam_price": 1700}],
        None,
        "2026-12-24T22:00:00Z",
    )
    assert listings and sales and wax
    assert all(row["volume"] is None for row in listings)
    assert all(row["price_type"] == "completed_transaction" for row in sales)


def test_refresh_interval_blocks_early_rerun():
    now = datetime(2026, 12, 24, 22, 0, tzinfo=timezone.utc)
    state = {"last_refresh_at": to_z(now - timedelta(seconds=60))}
    allowed = next_allowed_at(state, now)
    assert allowed > now
    try:
        assert_refresh_allowed(state, now)
        raise AssertionError("expected RefreshTooSoon")
    except RefreshTooSoon as exc:
        assert exc.wait_seconds > 0
        assert exc.retry_at.endswith("Z")


def test_history_rotation(tmp_path, monkeypatch):
    import skinlab.persist as persist

    monkeypatch.setattr(persist, "LIVE_DIR", tmp_path)
    monkeypatch.setattr(persist, "LATEST_PATH", tmp_path / "latest.json")
    monkeypatch.setattr(persist, "LATEST_GZ_PATH", tmp_path / "latest.json.gz")
    monkeypatch.setattr(persist, "HISTORY_DIR", tmp_path / "history")
    monkeypatch.setattr(persist, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setattr(persist, "CACHE_DIR", tmp_path / "cache")
    for index in range(4):
        persist_snapshot(
            {"generated_at": f"2026-12-24T22:0{index}:00Z", "items": []},
            history_limit=2,
        )
    files = sorted((tmp_path / "history").glob("*.json.gz"))
    assert len(files) == 2
    latest = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))
    assert latest["generated_at"] == "2026-12-24T22:03:00Z"
    assert (tmp_path / "latest.json.gz").exists()


def test_research_selection_keeps_defaults_and_adds_cosmetics():
    priced = {
        "skinport": {"listing": {"min": 1.0, "quantity": 3}},
        "waxpeer": {"cash_market": {"min": 1.1}},
    }
    snapshot = {
        "items": [
            {"market_hash_name": "AK-47 | Redline (Field-Tested)", "item_kind": "skin", "version": None, **priced},
            {"market_hash_name": "Sticker | Shooter", "item_kind": "sticker", "version": None, **priced},
            {"market_hash_name": "Patch | Crazy Banana", "item_kind": "patch", "version": None, **priced},
            {"market_hash_name": "Music Kit |", "item_kind": "music_kit", "version": None, "skinport": {"listing": {"min": None, "suggested": 0.72, "quantity": 0}}},
            {"market_hash_name": "★ Karambit | Doppler (Factory New)", "item_kind": "skin", "version": "Phase 2", **priced},
        ]
    }
    names = select_research_names(snapshot)
    assert "AK-47 | Redline (Field-Tested)" in names
    assert "Sticker | Shooter" in names
    assert "Patch | Crazy Banana" in names
    assert "Music Kit |" not in names
    assert "★ Karambit | Doppler (Factory New)" not in names
    assert "Revolution Case" not in names
