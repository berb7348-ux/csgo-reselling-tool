"""Skinport documented public API adapter."""

from __future__ import annotations

from typing import Any

from skinlab.constants import APP_ID_CS2, CURRENCY
from skinlab.http_client import fetch_json
from skinlab.ids import item_id, observation_id
from skinlab.timeutil import from_unix_seconds

ITEMS_URL = "https://api.skinport.com/v1/items"
HISTORY_URL = "https://api.skinport.com/v1/sales/history"
HEADERS = {"Accept-Encoding": "br"}


def fetch_items() -> list[dict[str, Any]]:
    payload = fetch_json(
        ITEMS_URL,
        params={"app_id": APP_ID_CS2, "currency": CURRENCY, "tradable": 0},
        headers=HEADERS,
        timeout=90,
    )
    if not isinstance(payload, list):
        raise ValueError("Skinport /v1/items did not return a list")
    return payload


def fetch_sales_history(market_hash_names: list[str] | None = None) -> list[dict[str, Any]]:
    params: dict[str, Any] = {"app_id": APP_ID_CS2, "currency": CURRENCY}
    if market_hash_names:
        params["market_hash_name"] = ",".join(market_hash_names)
    payload = fetch_json(
        HISTORY_URL,
        params=params,
        headers=HEADERS,
        timeout=120,
    )
    if not isinstance(payload, list):
        raise ValueError("Skinport /v1/sales/history did not return a list")
    return payload


def _attribution(endpoint: str, retrieved_at: str, raw_field: str) -> dict[str, Any]:
    return {
        "source_id": "skinport",
        "source_name": "Skinport",
        "endpoint": endpoint,
        "retrieved_at": retrieved_at,
        "raw_field": raw_field,
    }


def listing_observations(
    items: list[dict[str, Any]],
    wanted: set[str] | None,
    retrieved_at: str,
) -> list[dict[str, Any]]:
    observations: list[dict[str, Any]] = []
    for row in items:
        name = row.get("market_hash_name")
        if not name or (wanted is not None and name not in wanted):
            continue
        if row.get("currency") not in (None, CURRENCY):
            continue
        version = row.get("version")
        iid = item_id(name, version)
        observed_at = from_unix_seconds(row["updated_at"]) if row.get("updated_at") else retrieved_at
        quantity = row.get("quantity")
        listing_fields = [
            ("min_price", "lowest_listing"),
            ("median_price", "median_listing"),
            ("mean_price", "mean_listing"),
            ("max_price", "highest_listing"),
            ("suggested_price", "suggested_listing"),
        ]
        for field, statistic in listing_fields:
            price = row.get(field)
            observations.append(
                {
                    "observation_id": observation_id("skinport", iid, statistic, observed_at, version or "base"),
                    "item_id": iid,
                    "source_id": "skinport",
                    "observed_at": observed_at,
                    "price_usd": None if price is None else float(price),
                    "price_type": "listing",
                    "price_statistic": statistic,
                    "value_domain": "cash_market",
                    "volume": None,
                    "volume_unit": None,
                    "window": "spot",
                    "listing_quantity": None if quantity is None else int(quantity),
                    "notes": (
                        "Skinport listing snapshot. quantity is current listed supply on Skinport, "
                        "not completed-sale volume. Volume is null because this endpoint does not "
                        "report transactions."
                    ),
                    "attribution": _attribution(ITEMS_URL, retrieved_at, field),
                }
            )
    return observations


def sale_observations(
    rows: list[dict[str, Any]],
    wanted: set[str] | None,
    retrieved_at: str,
) -> list[dict[str, Any]]:
    observations: list[dict[str, Any]] = []
    windows = [
        ("last_24_hours", "last_24_hours"),
        ("last_7_days", "last_7_days"),
        ("last_30_days", "last_30_days"),
        ("last_90_days", "last_90_days"),
    ]
    stats = [
        ("min", "window_min_sale"),
        ("median", "window_median_sale"),
        ("avg", "window_mean_sale"),
        ("max", "window_max_sale"),
    ]
    for row in rows:
        name = row.get("market_hash_name")
        if not name or (wanted is not None and name not in wanted):
            continue
        if row.get("currency") not in (None, CURRENCY):
            continue
        version = row.get("version")
        iid = item_id(name, version)
        for window_key, window_name in windows:
            bucket = row.get(window_key) or {}
            volume = bucket.get("volume")
            volume_value = None if volume is None else float(volume)
            for field, statistic in stats:
                price = bucket.get(field)
                observations.append(
                    {
                        "observation_id": observation_id(
                            "skinport", iid, window_name, statistic, retrieved_at, version or "base"
                        ),
                        "item_id": iid,
                        "source_id": "skinport",
                        "observed_at": retrieved_at,
                        "price_usd": None if price is None else float(price),
                        "price_type": "completed_transaction",
                        "price_statistic": statistic,
                        "value_domain": "cash_market",
                        "volume": volume_value,
                        "volume_unit": None if volume_value is None else "completed_sales",
                        "window": window_name,
                        "listing_quantity": None,
                        "notes": (
                            "Skinport aggregated completed sales for the named lookback window. "
                            "The API does not timestamp each window; observed_at is the retrieval time."
                        ),
                        "attribution": _attribution(HISTORY_URL, retrieved_at, f"{window_key}.{field}"),
                    }
                )
    return observations
