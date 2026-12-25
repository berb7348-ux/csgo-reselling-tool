"""Waxpeer documented public prices adapter."""

from __future__ import annotations

from typing import Any

from skinlab.http_client import fetch_json
from skinlab.ids import item_id, observation_id

PRICES_URL = "https://api.waxpeer.com/v1/prices"


def usd_from_waxpeer_int(value: int | float | None) -> float | None:
    if value is None:
        return None
    return float(value) / 1000.0


def fetch_prices() -> list[dict[str, Any]]:
    payload = fetch_json(PRICES_URL, params={"game": "csgo", "minified": 0}, timeout=90)
    if not payload.get("success"):
        raise ValueError("Waxpeer /v1/prices returned success=false")
    items = payload.get("items")
    if not isinstance(items, list):
        raise ValueError("Waxpeer /v1/prices did not return items")
    return items


def observations(
    items: list[dict[str, Any]],
    wanted: set[str] | None,
    retrieved_at: str,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in items:
        name = item.get("name")
        if not name or (wanted is not None and name not in wanted):
            continue
        iid = item_id(name)
        count = item.get("count")
        min_price = usd_from_waxpeer_int(item.get("min"))
        rows.append(
            {
                "observation_id": observation_id("waxpeer", iid, "reported-minimum", retrieved_at),
                "item_id": iid,
                "source_id": "waxpeer",
                "observed_at": retrieved_at,
                "price_usd": min_price,
                "price_type": "listing",
                "price_statistic": "reported_minimum",
                "value_domain": "cash_market",
                "volume": None,
                "volume_unit": None,
                "window": "spot",
                "listing_quantity": None if count is None else int(count),
                "notes": (
                    "Waxpeer /v1/prices min field converted from integer thousandths of a USD. "
                    "Documentation titles this as minimum price; one table cell also says "
                    "minimum buy order. Treated as Waxpeer's reported cash-market minimum, "
                    "not a completed sale. Volume is null because completed-sale volume is not reported."
                ),
                "attribution": {
                    "source_id": "waxpeer",
                    "source_name": "Waxpeer",
                    "endpoint": PRICES_URL,
                    "retrieved_at": retrieved_at,
                    "raw_field": "min",
                },
            }
        )
        steam_price = usd_from_waxpeer_int(item.get("steam_price"))
        if steam_price is not None:
            rows.append(
                {
                    "observation_id": observation_id("waxpeer", iid, "steam-reference", retrieved_at),
                    "item_id": iid,
                    "source_id": "waxpeer",
                    "observed_at": retrieved_at,
                    "price_usd": steam_price,
                    "price_type": "listing",
                    "price_statistic": "reported_minimum",
                    "value_domain": "steam_wallet",
                    "volume": None,
                    "volume_unit": None,
                    "window": "spot",
                    "listing_quantity": None,
                    "notes": (
                        "Waxpeer steam_price field: a Steam reference price reported by Waxpeer, "
                        "not a direct Steam Community Market observation. Steam Wallet domain."
                    ),
                    "attribution": {
                        "source_id": "waxpeer",
                        "source_name": "Waxpeer",
                        "endpoint": PRICES_URL,
                        "retrieved_at": retrieved_at,
                        "raw_field": "steam_price",
                    },
                }
            )
    return rows
