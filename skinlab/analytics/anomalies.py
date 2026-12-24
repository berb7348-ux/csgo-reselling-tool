"""Descriptive price-anomaly flags. Not manipulation findings and not trade signals."""

from __future__ import annotations


def iqr_bounds(values: list[float]) -> tuple[float, float] | None:
    series = sorted(float(v) for v in values if v is not None)
    if len(series) < 4:
        return None
    q1 = _percentile(series, 25)
    q3 = _percentile(series, 75)
    iqr = q3 - q1
    return q1 - 1.5 * iqr, q3 + 1.5 * iqr


def flag_series_anomalies(prices: list[float]) -> list[dict]:
    bounds = iqr_bounds(prices)
    flags = []
    if bounds is None:
        return flags
    low, high = bounds
    for index, price in enumerate(prices):
        if price < low or price > high:
            flags.append(
                {
                    "index": index,
                    "price": price,
                    "low_bound": low,
                    "high_bound": high,
                    "method": "iqr_1.5",
                }
            )
    return flags


def anomaly_report(observations: list[dict]) -> list[dict]:
    reports = []
    items = sorted({obs["item_id"] for obs in observations})
    for item_id in items:
        rows = [obs for obs in observations if obs["item_id"] == item_id]
        listing_min = _price(rows, "listing", "lowest_listing", "cash_market")
        listing_max = _price(rows, "listing", "highest_listing", "cash_market")
        listing_median = _price(rows, "listing", "median_listing", "cash_market")
        sale_median_7d = None
        sale_max_7d = None
        sale_median_24h = None
        for obs in rows:
            if obs.get("price_statistic") == "window_median_sale" and obs.get("window") == "last_7_days":
                sale_median_7d = obs.get("price_usd")
            if obs.get("price_statistic") == "window_max_sale" and obs.get("window") == "last_7_days":
                sale_max_7d = obs.get("price_usd")
            if obs.get("price_statistic") == "window_median_sale" and obs.get("window") == "last_24_hours":
                sale_median_24h = obs.get("price_usd")

        flags = []
        if listing_min and listing_max and listing_min > 0 and listing_max / listing_min >= 10:
            flags.append(
                {
                    "kind": "wide_listing_range",
                    "detail": (
                        "Highest Skinport listing is at least 10x the lowest listing. "
                        "This often reflects outlier asks, stickers, or rare patterns, "
                        "and is not by itself evidence of manipulation."
                    ),
                }
            )
        if listing_median and sale_median_7d and sale_median_7d > 0:
            ratio = listing_median / sale_median_7d
            if ratio >= 2 or ratio <= 0.5:
                flags.append(
                    {
                        "kind": "listing_median_vs_sale_median",
                        "detail": (
                            "Cash-market listing median and 7-day completed-sale median differ "
                            f"by a factor of {ratio:.2f}. Investigate item heterogeneity before "
                            "treating either figure as a typical price."
                        ),
                    }
                )
        if sale_max_7d and sale_median_7d and sale_median_7d > 0 and sale_max_7d / sale_median_7d >= 5:
            flags.append(
                {
                    "kind": "sale_window_outlier_max",
                    "detail": (
                        "The 7-day completed-sale maximum is at least 5x the 7-day median. "
                        "Possible causes include rare floats, stickers, or data mixing across variants."
                    ),
                }
            )
        if sale_median_24h and sale_median_7d and sale_median_7d > 0:
            move = abs(sale_median_24h - sale_median_7d) / sale_median_7d
            if move >= 0.25:
                flags.append(
                    {
                        "kind": "short_window_median_shift",
                        "detail": (
                            f"24-hour completed-sale median differs from the 7-day median by {move:.1%}. "
                            "This is a descriptive shift flag, not a crash diagnosis."
                        ),
                    }
                )
        reports.append(
            {
                "item_id": item_id,
                "flags": flags,
                "manipulation_assessment": (
                    "No manipulation finding is made. Public aggregates cannot identify wash "
                    "trading, spoofing, or coordinated buying. Flags only mark unusual spreads "
                    "or outliers for further human review."
                ),
            }
        )
    return reports


def _price(rows, price_type, statistic, domain):
    for obs in rows:
        if (
            obs.get("price_type") == price_type
            and obs.get("price_statistic") == statistic
            and obs.get("value_domain") == domain
        ):
            return obs.get("price_usd")
    return None


def _percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        raise ValueError("empty series")
    if len(sorted_values) == 1:
        return sorted_values[0]
    rank = (pct / 100) * (len(sorted_values) - 1)
    low = int(rank)
    high = min(low + 1, len(sorted_values) - 1)
    weight = rank - low
    return sorted_values[low] * (1 - weight) + sorted_values[high] * weight
