"""ByMykel CSGO-API item-characteristic lookup."""

from __future__ import annotations

import re
from typing import Any

from skinlab.http_client import fetch_json

SKINS_URL = "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/api/en/skins.json"
CRATES_URL = "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/api/en/crates.json"
COLLECTIONS_URL = "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/api/en/collections.json"

WEAR_SUFFIX = re.compile(
    r"^(?P<base>.+) \((?P<wear>Factory New|Minimal Wear|Field-Tested|Well-Worn|Battle-Scarred)\)$"
)


def fetch_skins() -> list[dict[str, Any]]:
    payload = fetch_json(SKINS_URL, timeout=90)
    if not isinstance(payload, list):
        raise ValueError("ByMykel skins.json did not return a list")
    return payload


def fetch_crates() -> list[dict[str, Any]]:
    payload = fetch_json(CRATES_URL, timeout=90)
    if not isinstance(payload, list):
        raise ValueError("ByMykel crates.json did not return a list")
    return payload


def fetch_collections() -> list[dict[str, Any]]:
    payload = fetch_json(COLLECTIONS_URL, timeout=90)
    if not isinstance(payload, list):
        raise ValueError("ByMykel collections.json did not return a list")
    return payload


def split_market_hash_name(market_hash_name: str) -> tuple[str, str | None, bool, bool]:
    name = market_hash_name
    stattrak = False
    souvenir = False
    if name.startswith("StatTrak™ "):
        stattrak = True
        name = name[len("StatTrak™ ") :]
    if name.startswith("Souvenir "):
        souvenir = True
        name = name[len("Souvenir ") :]
    match = WEAR_SUFFIX.match(name)
    if match:
        return match.group("base"), match.group("wear"), stattrak, souvenir
    return name, None, stattrak, souvenir


def characteristics_for(
    market_hash_name: str,
    skins: list[dict[str, Any]],
    crates: list[dict[str, Any]],
    collections: list[dict[str, Any]],
) -> dict[str, Any]:
    base, wear, stattrak, souvenir = split_market_hash_name(market_hash_name)
    collection_by_id = {row["id"]: row for row in collections if "id" in row}

    for crate in crates:
        crate_name = crate.get("market_hash_name") or crate.get("name")
        if crate_name == market_hash_name or crate.get("name") == market_hash_name:
            return {
                "item_kind": "case",
                "wear": None,
                "stattrak": False,
                "souvenir": False,
                "rarity": (crate.get("rarity") or {}).get("name"),
                "min_float": None,
                "max_float": None,
                "paint_index": None,
                "collection_names": [],
                "crate_names": [crate.get("name")] if crate.get("name") else [],
                "collection_availability": (
                    f"Crate first_sale_date={crate.get('first_sale_date')}"
                    if crate.get("first_sale_date")
                    else "Crate listed in ByMykel crates.json; first_sale_date unavailable"
                ),
                "characteristics_source_id": "bymykel_csgo_api",
            }

    for skin in skins:
        if skin.get("name") != base:
            continue
        collection_names = [c.get("name") for c in (skin.get("collections") or []) if c.get("name")]
        crate_names = [c.get("name") for c in (skin.get("crates") or []) if c.get("name")]
        availability_bits = []
        for coll in skin.get("collections") or []:
            meta = collection_by_id.get(coll.get("id") or "")
            if meta and meta.get("release_date"):
                availability_bits.append(f"{meta.get('name')} released {meta.get('release_date')}")
        if crate_names:
            availability_bits.append("Found in crates: " + ", ".join(crate_names))
        if collection_names:
            availability_bits.append("Collections: " + ", ".join(collection_names))
        wears = [w.get("name") for w in (skin.get("wears") or []) if w.get("name")]
        if wear and wears and wear not in wears:
            availability_bits.append(f"Requested wear {wear} is outside listed wears {wears}")
        return {
            "item_kind": "skin",
            "wear": wear,
            "stattrak": stattrak,
            "souvenir": souvenir,
            "rarity": (skin.get("rarity") or {}).get("name"),
            "min_float": skin.get("min_float"),
            "max_float": skin.get("max_float"),
            "paint_index": None if skin.get("paint_index") is None else str(skin.get("paint_index")),
            "collection_names": collection_names,
            "crate_names": crate_names,
            "collection_availability": "; ".join(availability_bits) if availability_bits else None,
            "characteristics_source_id": "bymykel_csgo_api",
        }

    return {
        "item_kind": "other",
        "wear": wear,
        "stattrak": stattrak,
        "souvenir": souvenir,
        "rarity": None,
        "min_float": None,
        "max_float": None,
        "paint_index": None,
        "collection_names": [],
        "crate_names": [],
        "collection_availability": None,
        "characteristics_source_id": None,
    }
