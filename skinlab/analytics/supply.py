"""Supply snapshots and change measurement.

A single collection run can report current listing counts. Change requires two
snapshots; this module returns null change rather than estimating it.
"""

from __future__ import annotations


def supply_snapshot(observations: list[dict]) -> list[dict]:
    reports = []
    seen = set()
    for obs in observations:
        if obs.get("listing_quantity") is None:
            continue
        key = (obs["item_id"], obs["source_id"])
        if key in seen:
            continue
        seen.add(key)
        reports.append(
            {
                "item_id": obs["item_id"],
                "source_id": obs["source_id"],
                "listing_quantity": obs["listing_quantity"],
                "observed_at": obs["observed_at"],
                "notes": (
                    "Listing quantity on this marketplace only. This is not the total number of "
                    "copies that exist in CS2 inventories."
                ),
            }
        )
    reports.sort(key=lambda row: (row["item_id"], row["source_id"]))
    return reports


def supply_change(previous_quantity: float | None, current_quantity: float | None) -> dict:
    if previous_quantity is None or current_quantity is None:
        return {
            "absolute_change": None,
            "relative_change": None,
            "notes": "Supply change is null because one of the snapshots is unavailable.",
        }
    absolute = float(current_quantity) - float(previous_quantity)
    relative = None if float(previous_quantity) == 0 else absolute / float(previous_quantity)
    return {
        "absolute_change": absolute,
        "relative_change": relative,
        "notes": "Change between two observed listing-quantity snapshots.",
    }


def supply_report(observations: list[dict]) -> list[dict]:
    snapshots = supply_snapshot(observations)
    for row in snapshots:
        change = supply_change(None, row["listing_quantity"])
        row["absolute_change"] = change["absolute_change"]
        row["relative_change"] = change["relative_change"]
        row["change_notes"] = (
            "Only one collection snapshot is present in this export, so supply change is null."
        )
    return snapshots
