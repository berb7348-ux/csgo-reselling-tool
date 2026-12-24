"""Player-population trend description from observed counts."""

from __future__ import annotations


def population_trend(history: list[dict]) -> dict:
    series = [row for row in history if row.get("player_count") is not None]
    if len(series) < 2:
        return {
            "n": len(series),
            "first": series[0] if series else None,
            "last": series[-1] if series else None,
            "absolute_change": None,
            "relative_change": None,
            "notes": "Insufficient observed history to describe a trend.",
        }
    first = series[0]
    last = series[-1]
    absolute = last["player_count"] - first["player_count"]
    relative = None if first["player_count"] == 0 else absolute / first["player_count"]
    return {
        "n": len(series),
        "first": first,
        "last": last,
        "absolute_change": absolute,
        "relative_change": relative,
        "notes": (
            "Change between the first and last exported Steam Charts points. "
            "This describes observed concurrent players, not skin demand by itself."
        ),
    }
