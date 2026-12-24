"""Historical volatility from observed price series.

Uses only supplied observations. Does not forecast or recommend trades.
"""

from __future__ import annotations

import math
from typing import Iterable


def log_returns(prices: Iterable[float]) -> list[float]:
    series = [float(p) for p in prices if p is not None and float(p) > 0]
    returns = []
    for prev, current in zip(series, series[1:]):
        returns.append(math.log(current / prev))
    return returns


def sample_stdev(values: list[float]) -> float | None:
    if len(values) < 2:
        return None
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
    return math.sqrt(variance)


def realized_volatility(prices: Iterable[float]) -> dict:
    series = [float(p) for p in prices if p is not None and float(p) > 0]
    returns = log_returns(series)
    stdev = sample_stdev(returns)
    return {
        "n_prices": len(series),
        "n_returns": len(returns),
        "log_return_stdev": stdev,
        "min_price": min(series) if series else None,
        "max_price": max(series) if series else None,
        "insufficient_history": len(series) < 3,
        "notes": (
            "Sample standard deviation of log returns on the supplied chronological prices. "
            "Fewer than three prices is marked insufficient_history."
        ),
    }


def window_dispersion(median: float | None, low: float | None, high: float | None) -> dict:
    if median in (None, 0) or low is None or high is None:
        return {
            "range_over_median": None,
            "notes": "Dispersion unavailable because a window min, max, or median was missing.",
        }
    return {
        "range_over_median": (float(high) - float(low)) / float(median),
        "notes": (
            "Completed-sale window range divided by the window median. This is a dispersion "
            "measure, not a forecast and not a trading signal."
        ),
    }


def volatility_report(observations: list[dict]) -> list[dict]:
    grouped: dict[tuple[str, str], list[dict]] = {}
    for obs in observations:
        if obs.get("price_type") != "completed_transaction":
            continue
        if obs.get("price_statistic") != "window_median_sale":
            continue
        if obs.get("price_usd") is None:
            continue
        key = (obs["item_id"], obs["source_id"])
        grouped.setdefault(key, []).append(obs)

    reports = []
    window_order = ["last_90_days", "last_30_days", "last_7_days", "last_24_hours"]
    for (item_id, source_id), rows in grouped.items():
        by_window = {row.get("window"): row for row in rows}
        ordered = [by_window[name]["price_usd"] for name in window_order if name in by_window]
        realized = realized_volatility(ordered)
        latest = by_window.get("last_24_hours") or rows[-1]
        dispersion = window_dispersion(
            latest.get("price_usd"),
            _stat(observations, item_id, source_id, latest.get("window"), "window_min_sale"),
            _stat(observations, item_id, source_id, latest.get("window"), "window_max_sale"),
        )
        reports.append(
            {
                "item_id": item_id,
                "source_id": source_id,
                "series": "skinport_completed_sale_window_medians_90d_to_24h",
                "realized": realized,
                "latest_window_dispersion": dispersion,
                "educational_note": (
                    "Window medians overlap in time, so this is a coarse descriptive comparison "
                    "across Skinport lookbacks, not a daily historical volatility estimate."
                ),
            }
        )
    reports.sort(key=lambda row: (row["item_id"], row["source_id"]))
    return reports


def _stat(observations, item_id, source_id, window, statistic):
    for obs in observations:
        if (
            obs.get("item_id") == item_id
            and obs.get("source_id") == source_id
            and obs.get("window") == window
            and obs.get("price_statistic") == statistic
        ):
            return obs.get("price_usd")
    return None
