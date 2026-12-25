"""Refresh live public prices, persist snapshots, and rebuild research_data.json."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from skinlab.constants import DEFAULT_MARKET_HASH_NAMES, RESEARCH_CATEGORY_QUOTAS
from skinlab.http_client import FetchError
from skinlab.live import build_live_snapshot, category_counts
from skinlab.persist import (
    LATEST_GZ_PATH,
    LATEST_PATH,
    load_latest,
    load_state,
    persist_snapshot,
    save_state,
)
from skinlab.pipeline import DEFAULT_EXPORT, collect_research_data, write_payload
from skinlab.ratelimit import (
    RefreshTooSoon,
    assert_refresh_allowed,
    mark_refresh,
    mark_skinport_blocked,
    mark_skinport_request,
    mark_waxpeer_request,
)
from skinlab.sources import bymykel, skinport, waxpeer
from skinlab.timeutil import to_z, utc_now


def select_research_names(snapshot: dict[str, Any] | None) -> list[str]:
    names: list[str] = []
    seen: set[str] = set()
    present = {
        row["market_hash_name"]
        for row in (snapshot or {}).get("items") or []
        if row.get("market_hash_name") and not row.get("version")
    }
    for name in DEFAULT_MARKET_HASH_NAMES:
        if snapshot is None or name in present:
            if name not in seen:
                names.append(name)
                seen.add(name)
    if not snapshot:
        return names

    by_kind: dict[str, list[str]] = {}
    for row in snapshot.get("items") or []:
        if row.get("version"):
            continue
        name = row.get("market_hash_name")
        kind = row.get("item_kind")
        if not name or not kind or not _has_reported_price(row):
            continue
        by_kind.setdefault(kind, []).append(name)
    for kind, quota in RESEARCH_CATEGORY_QUOTAS.items():
        added = 0
        for name in _research_name_order(kind, set(by_kind.get(kind) or [])):
            if name in seen:
                continue
            names.append(name)
            seen.add(name)
            added += 1
            if added >= quota:
                break
    return names


def _research_name_order(kind: str, names: set[str]) -> list[str]:
    ordered = sorted(names)
    if kind == "sticker":
        preferred = [name for name in ordered if name.startswith("Sticker |")]
        rest = [name for name in ordered if not name.startswith("Sticker |")]
        return preferred + rest
    return ordered


def _has_reported_price(row: dict[str, Any]) -> bool:
    skinport = row.get("skinport") or {}
    listing = skinport.get("listing") or {}
    if listing.get("min") is not None or listing.get("median") is not None:
        return True
    sales = skinport.get("sales") or {}
    for window in ("last_24_hours", "last_7_days", "last_30_days", "last_90_days"):
        bucket = sales.get(window) or {}
        if bucket.get("median") is not None:
            return True
    waxpeer = row.get("waxpeer") or {}
    cash = waxpeer.get("cash_market") or {}
    return cash.get("min") is not None


def refresh_live_prices(
    *,
    research_output: Path | None = None,
    probe_gaps: bool = False,
    force: bool = False,
    write_research: bool = True,
) -> dict[str, Any]:
    state = load_state()
    if not force:
        assert_refresh_allowed(state)

    retrieved_at = to_z(utc_now())
    collection_log: list[dict[str, Any]] = []
    source_status: dict[str, str] = {}
    catalogs = None
    skinport_items = None
    skinport_history = None
    waxpeer_items = None

    try:
        catalogs = bymykel.fetch_catalogs()
        source_status["bymykel_csgo_api"] = "ok"
        collection_log.append(
            _event("bymykel_csgo_api", "ok", retrieved_at, "Fetched ByMykel cosmetic catalogs.")
        )
    except (FetchError, ValueError) as exc:
        source_status["bymykel_csgo_api"] = "unavailable"
        collection_log.append(
            _event(
                "bymykel_csgo_api",
                "unavailable",
                retrieved_at,
                str(exc),
                getattr(exc, "status_code", None),
            )
        )

    try:
        mark_skinport_request(state)
        save_state(state)
        skinport_items = skinport.fetch_items()
        source_status["skinport_items"] = "ok"
        collection_log.append(
            _event("skinport", "ok", retrieved_at, f"Fetched {len(skinport_items)} Skinport listing rows.")
        )
    except FetchError as exc:
        source_status["skinport_items"] = "unavailable"
        if exc.status_code == 429:
            mark_skinport_blocked(state, exc.retry_after)
            save_state(state)
        collection_log.append(
            _event("skinport", "unavailable", retrieved_at, str(exc), exc.status_code)
        )
    except ValueError as exc:
        source_status["skinport_items"] = "unavailable"
        collection_log.append(_event("skinport", "unavailable", retrieved_at, str(exc)))

    try:
        mark_skinport_request(state)
        save_state(state)
        skinport_history = skinport.fetch_sales_history()
        source_status["skinport_history"] = "ok"
        collection_log.append(
            _event(
                "skinport",
                "ok",
                retrieved_at,
                f"Fetched Skinport sales history for {len(skinport_history)} catalog rows.",
            )
        )
    except FetchError as exc:
        source_status["skinport_history"] = "unavailable"
        if exc.status_code == 429:
            mark_skinport_blocked(state, exc.retry_after)
            save_state(state)
        collection_log.append(
            _event("skinport", "partial", retrieved_at, str(exc), exc.status_code)
        )
    except ValueError as exc:
        source_status["skinport_history"] = "unavailable"
        collection_log.append(_event("skinport", "partial", retrieved_at, str(exc)))

    try:
        mark_waxpeer_request(state)
        save_state(state)
        waxpeer_items = waxpeer.fetch_prices()
        source_status["waxpeer"] = "ok"
        collection_log.append(
            _event("waxpeer", "ok", retrieved_at, f"Fetched {len(waxpeer_items)} Waxpeer price rows.")
        )
    except (FetchError, ValueError) as exc:
        source_status["waxpeer"] = "unavailable"
        collection_log.append(
            _event("waxpeer", "unavailable", retrieved_at, str(exc), getattr(exc, "status_code", None))
        )

    if not skinport_items and not waxpeer_items:
        previous = load_latest()
        if previous:
            raise RuntimeError(
                "Live refresh fetched no Skinport or Waxpeer catalog. Previous snapshot was kept."
            )
        raise RuntimeError("Live refresh fetched no Skinport or Waxpeer catalog.")

    snapshot = build_live_snapshot(
        retrieved_at=retrieved_at,
        skinport_items=skinport_items,
        skinport_history=skinport_history,
        waxpeer_items=waxpeer_items,
        catalogs=catalogs,
        collection_log=collection_log,
        source_status=source_status,
    )
    persist_snapshot(snapshot)
    mark_refresh(state)
    save_state(state)

    research_path = None
    if write_research:
        names = select_research_names(snapshot)
        payload = collect_research_data(
            market_hash_names=names,
            probe_gaps=probe_gaps,
            catalogs=catalogs,
            skinport_items=skinport_items,
            skinport_history=skinport_history,
            waxpeer_items=waxpeer_items,
            retrieved_at=retrieved_at,
        )
        research_path = write_payload(research_output or DEFAULT_EXPORT, payload)

    return {
        "latest_path": str(LATEST_GZ_PATH),
        "latest_json_path": str(LATEST_PATH),
        "research_path": None if research_path is None else str(research_path),
        "generated_at": snapshot["generated_at"],
        "item_counts": category_counts(snapshot),
        "source_status": source_status,
        "collection_log": collection_log,
    }


def _event(source_id, status, retrieved_at, detail, http_status=None):
    return {
        "source_id": source_id,
        "status": status,
        "retrieved_at": retrieved_at,
        "detail": detail,
        "http_status": http_status,
    }


__all__ = ["RefreshTooSoon", "refresh_live_prices", "select_research_names"]
