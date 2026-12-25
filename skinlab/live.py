"""Build a compact live-price snapshot from public catalog payloads."""

from __future__ import annotations

from collections import Counter
from typing import Any

from skinlab.classify import build_catalog_index, classify_item
from skinlab.constants import CURRENCY, ITEM_KINDS
from skinlab.ids import item_id
from skinlab.sources.skinport import HISTORY_URL, ITEMS_URL
from skinlab.sources.waxpeer import PRICES_URL, usd_from_waxpeer_int
from skinlab.timeutil import from_unix_seconds


def _price(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)


def _int_or_none(value: Any) -> int | None:
    if value is None:
        return None
    return int(value)


def _sale_window(bucket: dict[str, Any] | None) -> dict[str, Any]:
    bucket = bucket or {}
    volume = bucket.get("volume")
    return {
        "min": _price(bucket.get("min")),
        "max": _price(bucket.get("max")),
        "avg": _price(bucket.get("avg")),
        "median": _price(bucket.get("median")),
        "volume": None if volume is None else float(volume),
    }


def build_live_snapshot(
    *,
    retrieved_at: str,
    skinport_items: list[dict[str, Any]] | None,
    skinport_history: list[dict[str, Any]] | None,
    waxpeer_items: list[dict[str, Any]] | None,
    catalogs: dict[str, list[dict[str, Any]]] | None,
    collection_log: list[dict[str, Any]],
    source_status: dict[str, str],
) -> dict[str, Any]:
    catalog_index = build_catalog_index(catalogs or {})
    waxpeer_by_name = {
        row["name"]: row for row in (waxpeer_items or []) if row.get("name")
    }
    history_by_key = {}
    for row in skinport_history or []:
        name = row.get("market_hash_name")
        if not name:
            continue
        if row.get("currency") not in (None, CURRENCY):
            continue
        history_by_key[(name, row.get("version"))] = row

    items: dict[str, dict[str, Any]] = {}

    for row in skinport_items or []:
        name = row.get("market_hash_name")
        if not name:
            continue
        if row.get("currency") not in (None, CURRENCY):
            continue
        version = row.get("version")
        iid = item_id(name, version)
        observed_at = from_unix_seconds(row["updated_at"]) if row.get("updated_at") else retrieved_at
        waxpeer_row = None if version else waxpeer_by_name.get(name)
        kind = classify_item(
            name,
            catalog_index=catalog_index,
            waxpeer_type=(waxpeer_row or {}).get("type"),
        )
        history = history_by_key.get((name, version))
        items[iid] = {
            "item_id": iid,
            "market_hash_name": name,
            "version": version,
            "item_kind": kind,
            "skinport": {
                "observed_at": observed_at,
                "retrieved_at": retrieved_at,
                "endpoint": ITEMS_URL,
                "value_domain": "cash_market",
                "listing": {
                    "min": _price(row.get("min_price")),
                    "median": _price(row.get("median_price")),
                    "mean": _price(row.get("mean_price")),
                    "max": _price(row.get("max_price")),
                    "suggested": _price(row.get("suggested_price")),
                    "quantity": _int_or_none(row.get("quantity")),
                    "price_type": "listing",
                    "volume": None,
                },
                "sales": None
                if history is None
                else {
                    "retrieved_at": retrieved_at,
                    "endpoint": HISTORY_URL,
                    "price_type": "completed_transaction",
                    "value_domain": "cash_market",
                    "last_24_hours": _sale_window(history.get("last_24_hours")),
                    "last_7_days": _sale_window(history.get("last_7_days")),
                    "last_30_days": _sale_window(history.get("last_30_days")),
                    "last_90_days": _sale_window(history.get("last_90_days")),
                },
            },
            "waxpeer": _waxpeer_block(waxpeer_row, retrieved_at),
        }

    for name, waxpeer_row in waxpeer_by_name.items():
        iid = item_id(name)
        if iid in items:
            continue
        items[iid] = {
            "item_id": iid,
            "market_hash_name": name,
            "version": None,
            "item_kind": classify_item(
                name,
                catalog_index=catalog_index,
                waxpeer_type=waxpeer_row.get("type"),
            ),
            "skinport": None,
            "waxpeer": _waxpeer_block(waxpeer_row, retrieved_at),
        }

    ordered = [items[key] for key in sorted(items)]
    counts = Counter(row["item_kind"] for row in ordered)
    item_counts = {kind: int(counts.get(kind, 0)) for kind in ITEM_KINDS}
    item_counts["total"] = len(ordered)

    return {
        "snapshot_kind": "live_prices",
        "generated_at": retrieved_at,
        "currency": "USD",
        "disclaimer": (
            "Live public listing and completed-sale observations for descriptive research. "
            "Not a trading feed and not a recommendation to buy or sell."
        ),
        "source_status": source_status,
        "item_counts": item_counts,
        "items": ordered,
        "collection_log": collection_log,
        "notes": [
            "Items appear only when Skinport or Waxpeer returned them. No catalog names were invented.",
            "Skinport listing volume is null; quantity is listing count, not completed sales.",
            "Waxpeer completed-sale volume is unavailable and stored as null.",
            "Waxpeer steam_price is a Steam Wallet reference reported by Waxpeer, not a Steam Market read.",
            "Waxpeer /v1/prices is name-level. Doppler and other Skinport versions stay separate items and do not inherit a Waxpeer phase price.",
            "Unavailable prices stay null.",
        ],
    }


def _waxpeer_block(row: dict[str, Any] | None, retrieved_at: str) -> dict[str, Any] | None:
    if not row:
        return None
    steam_price = usd_from_waxpeer_int(row.get("steam_price"))
    return {
        "observed_at": retrieved_at,
        "retrieved_at": retrieved_at,
        "endpoint": PRICES_URL,
        "cash_market": {
            "price_type": "listing",
            "value_domain": "cash_market",
            "price_statistic": "reported_minimum",
            "min": usd_from_waxpeer_int(row.get("min")),
            "quantity": _int_or_none(row.get("count")),
            "volume": None,
        },
        "steam_wallet": None
        if steam_price is None
        else {
            "price_type": "listing",
            "value_domain": "steam_wallet",
            "price_statistic": "reported_minimum",
            "min": steam_price,
            "quantity": None,
            "volume": None,
        },
        "type": row.get("type"),
        "rarity": row.get("rarity"),
    }


def category_counts(snapshot: dict[str, Any]) -> dict[str, int]:
    counts = snapshot.get("item_counts")
    if isinstance(counts, dict):
        return {key: int(value) for key, value in counts.items()}
    counter = Counter(row.get("item_kind") or "other" for row in snapshot.get("items") or [])
    result = {kind: int(counter.get(kind, 0)) for kind in ITEM_KINDS}
    result["total"] = sum(counter.values())
    return result
