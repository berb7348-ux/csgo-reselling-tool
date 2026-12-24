"""Summarize reported prices without turning overlapping windows into chart bars."""

import json
from pathlib import Path

from adapter import require
from skinlab.schema import validate_research_data
from skinlab.timeutil import is_z_timestamp

SNAPSHOT = Path(__file__).with_name("research_data.json")
WINDOWS = {
    "last_24_hours": "24h",
    "last_7_days": "7d",
    "last_30_days": "30d",
    "last_90_days": "90d",
}
# Only exact matches qualify. A missing median must never become a listing.
FIELDS = {
    ("skinport", "listing", "cash_market", "median_listing", "spot"): "ask",
    ("waxpeer", "listing", "cash_market", "reported_minimum", "spot"): "minimum",
    ("waxpeer", "listing", "steam_wallet", "reported_minimum", "spot"): "wallet",
    **{
        (
            "skinport",
            "completed_transaction",
            "cash_market",
            "window_median_sale",
            window,
        ): label
        for window, label in WINDOWS.items()
    },
}


def summarize(raw: bytes):
    data = json.loads(raw)
    json.dumps(data, allow_nan=False, ensure_ascii=False).encode()
    errors = validate_research_data(data)
    if errors:
        raise ValueError(f"Invalid research export at {errors[0].split(':')[0][:100]}")
    items = {
        item["item_id"]: {
            "id": item["item_id"],
            "name": item["market_hash_name"],
            "prices": {},
        }
        for item in data["items"]
        if item["item_kind"] == "skin"
    }
    used = {s["source_id"] for s in data["sources"] if s["used_in_export"]}
    seen = set()
    for obs in data["observations"]:
        source = obs["source_id"]
        stamp = obs["observed_at"]
        retrieved = obs["attribution"]["retrieved_at"]
        require(source in used, "Source not marked as used")
        require(
            is_z_timestamp(retrieved) and stamp <= retrieved <= data["generated_at"],
            "Inconsistent observation dates",
        )
        field = FIELDS.get(
            (
                source,
                obs["price_type"],
                obs["value_domain"],
                obs.get("price_statistic"),
                obs.get("window"),
            )
        )
        item = items.get(obs["item_id"])
        if field is None or item is None:
            continue
        key = (item["id"], field, stamp)
        require(key not in seen, "Ambiguous duplicate price")
        seen.add(key)
        price, count = obs["price_usd"], obs["volume"]
        require(price is None or 0 < price <= 1e12, "Invalid price")
        if obs["price_type"] == "listing":
            require(count is None, "Listings cannot report completed volume")
        elif count is not None:
            require(
                obs.get("volume_unit") == "completed_sales"
                and 0 <= count < 2**53
                and count == int(count),
                "Invalid sales count",
            )
            if count == 0:
                price = None
        item["prices"][field] = dict(
            usd=price, volume=count, source=source, observed=stamp, retrieved=retrieved
        )
    return dict(
        generated=data["generated_at"],
        disclaimer=data["disclaimer"],
        skins=list(items.values()),
        gaps=[g["topic"] for g in data["data_gaps"]],
    )
