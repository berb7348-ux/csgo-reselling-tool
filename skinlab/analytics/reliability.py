"""Data reliability scoring from source documentation and observation completeness."""

from __future__ import annotations

SOURCE_BASE = {
    "skinport": 0.86,
    "waxpeer": 0.74,
    "steam_web_api": 0.90,
    "bymykel_csgo_api": 0.80,
    "steamcharts": 0.70,
}


def score_observation(obs: dict) -> dict:
    source_id = obs.get("source_id")
    score = SOURCE_BASE.get(source_id, 0.40)
    reasons = [f"base score for {source_id} from documentation and access class"]

    if obs.get("price_usd") is None:
        score -= 0.25
        reasons.append("price_usd is null")
    if obs.get("price_type") == "completed_transaction" and obs.get("volume") is None:
        score -= 0.15
        reasons.append("completed-transaction volume is null")
    if obs.get("price_type") == "listing" and obs.get("volume") is None:
        reasons.append("listing observation correctly stores volume as null")
    if obs.get("value_domain") == "steam_wallet" and source_id == "waxpeer":
        score -= 0.10
        reasons.append("Steam Wallet figure is a Waxpeer-reported reference, not a direct Steam read")
    if obs.get("price_statistic") in {"highest_listing", "mean_listing", "window_max_sale"}:
        score -= 0.08
        reasons.append("statistic is sensitive to outliers")
    if not (obs.get("attribution") or {}).get("endpoint"):
        score -= 0.20
        reasons.append("missing endpoint attribution")

    score = max(0.0, min(1.0, round(score, 3)))
    if score >= 0.8:
        grade = "high"
    elif score >= 0.6:
        grade = "medium"
    else:
        grade = "low"
    return {
        "observation_id": obs.get("observation_id"),
        "item_id": obs.get("item_id"),
        "source_id": source_id,
        "score": score,
        "grade": grade,
        "reasons": reasons,
    }


def reliability_report(observations: list[dict]) -> list[dict]:
    rows = [score_observation(obs) for obs in observations]
    rows.sort(key=lambda row: row["observation_id"] or "")
    return rows
