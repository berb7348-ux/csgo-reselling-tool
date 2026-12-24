"""Liquidity measurements from reported listing counts and completed-sale volume."""

from __future__ import annotations


def liquidity_report(observations: list[dict]) -> list[dict]:
    items = sorted({obs["item_id"] for obs in observations})
    reports = []
    for item_id in items:
        rows = [obs for obs in observations if obs["item_id"] == item_id]
        listing_qty = [
            obs.get("listing_quantity")
            for obs in rows
            if obs.get("price_type") == "listing" and obs.get("listing_quantity") is not None
        ]
        sale_volumes = [
            obs.get("volume")
            for obs in rows
            if obs.get("price_type") == "completed_transaction"
            and obs.get("window") == "last_7_days"
            and obs.get("price_statistic") == "window_median_sale"
            and obs.get("volume") is not None
        ]
        lowest_listing = _first_price(rows, "listing", "lowest_listing", "cash_market")
        sale_median = _window_price(rows, "last_7_days", "window_median_sale")
        spread = None
        if lowest_listing not in (None, 0) and sale_median is not None:
            spread = (lowest_listing - sale_median) / sale_median
        reports.append(
            {
                "item_id": item_id,
                "listing_quantity_observed": max(listing_qty) if listing_qty else None,
                "completed_sale_volume_7d": sale_volumes[0] if sale_volumes else None,
                "listing_vs_sale_median_spread": spread,
                "volume_available": bool(sale_volumes),
                "notes": (
                    "Listing quantity is marketplace supply currently offered, not completed volume. "
                    "Completed-sale volume is used only when a source reported it. "
                    "A missing volume stays null."
                ),
            }
        )
    return reports


def _first_price(rows, price_type, statistic, domain):
    for obs in rows:
        if (
            obs.get("price_type") == price_type
            and obs.get("price_statistic") == statistic
            and obs.get("value_domain") == domain
            and obs.get("price_usd") is not None
        ):
            return obs["price_usd"]
    return None


def _window_price(rows, window, statistic):
    for obs in rows:
        if obs.get("window") == window and obs.get("price_statistic") == statistic:
            return obs.get("price_usd")
    return None
