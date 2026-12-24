"""Steam Charts concurrent-player history."""

from __future__ import annotations

from typing import Any

from skinlab.http_client import fetch_json
from skinlab.timeutil import from_unix_millis

CHART_URL = "https://steamcharts.com/app/730/chart-data.json"


def fetch_chart() -> list[list[Any]]:
    payload = fetch_json(CHART_URL)
    if not isinstance(payload, list):
        raise ValueError("Steam Charts chart-data.json did not return a list")
    return payload


def history_records(points: list[list[Any]], max_points: int = 120) -> list[dict[str, Any]]:
    cleaned = []
    for point in points:
        if not isinstance(point, list) or len(point) < 2:
            continue
        try:
            ts = from_unix_millis(point[0])
            count = int(point[1])
        except (TypeError, ValueError, OSError):
            continue
        cleaned.append(
            {
                "observed_at": ts,
                "player_count": count,
                "source_id": "steamcharts",
            }
        )
    cleaned.sort(key=lambda row: row["observed_at"])
    if len(cleaned) > max_points:
        # Keep a monthly-scale tail plus the most recent points, without inventing values.
        head = cleaned[: max_points // 3]
        tail = cleaned[-(max_points - len(head)) :]
        merged = {row["observed_at"]: row for row in head + tail}
        cleaned = [merged[key] for key in sorted(merged)]
    return cleaned
