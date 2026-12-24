"""Stable identifiers derived from public names. No random IDs in the export."""

from __future__ import annotations

import re
import unicodedata


def slug(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    ascii_text = ascii_text.replace("★", "star").replace("™", "")
    ascii_text = ascii_text.lower()
    ascii_text = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    return ascii_text or "unknown"


def item_id(market_hash_name: str, version: str | None = None) -> str:
    base = f"item-{slug(market_hash_name)}"
    if version:
        return f"{base}-{slug(version)}"
    return base


def observation_id(*parts: str) -> str:
    return "obs-" + "-".join(slug(part) for part in parts if part)
