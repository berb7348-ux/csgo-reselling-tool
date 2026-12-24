"""Lexicon sentiment for fetched announcement text.

This classifies only text that was actually retrieved. It does not invent
community sentiment when social sources are unavailable.
"""

from __future__ import annotations

import re

POSITIVE = {
    "congratulations",
    "available",
    "fixed",
    "improved",
    "improvement",
    "added",
    "release",
    "released",
    "winner",
    "champions",
    "sale",
}
NEGATIVE = {
    "crash",
    "banned",
    "ban",
    "exploit",
    "issue",
    "issues",
    "error",
    "disabled",
    "removed",
    "downtime",
    "outage",
    "fixing",  # ongoing breakage context; scored weakly by coexistence with fixed
}
TOKEN = re.compile(r"[a-z0-9']+")


def classify_text(text: str) -> dict:
    tokens = TOKEN.findall((text or "").lower())
    pos = sum(1 for token in tokens if token in POSITIVE)
    neg = sum(1 for token in tokens if token in NEGATIVE)
    score = 0.0
    if pos or neg:
        score = (pos - neg) / (pos + neg)
    if pos and neg:
        label = "mixed"
    elif pos:
        label = "positive"
    elif neg:
        label = "negative"
    else:
        label = "neutral"
    return {
        "label": label,
        "score": score,
        "method": "skinlab_lexicon_v1",
        "positive_hits": pos,
        "negative_hits": neg,
    }


def classify_announcements(announcements: list[dict]) -> list[dict]:
    classified = []
    for row in announcements:
        sentiment = classify_text(f"{row.get('title', '')} {row.get('excerpt', '')}")
        item = dict(row)
        item["sentiment"] = {
            "label": sentiment["label"],
            "score": sentiment["score"],
            "method": sentiment["method"],
        }
        classified.append(item)
    return classified
