"""Classify marketplace names using ByMykel catalogs, Waxpeer types, and name patterns."""

from __future__ import annotations

from typing import Any

from skinlab.sources.bymykel import split_market_hash_name

WAXPEER_TYPE_KIND = {
    "stickers": "sticker",
    "sticker": "sticker",
    "rifles": "skin",
    "pistols": "skin",
    "smgs": "skin",
    "heavy": "skin",
    "knives": "skin",
    "knife": "skin",
    "gloves": "skin",
    "graffities": "graffiti",
    "graffiti": "graffiti",
    "music kits": "music_kit",
    "music kit box": "container",
    "patches": "patch",
    "agents": "agent",
    "weapon charms": "charm",
    "case": "case",
    "crates": "container",
    "sticker capsule": "container",
    "autograph capsule": "container",
    "patch capsule": "container",
    "souvenir": "container",
    "collectibles": "collectible",
    "pins": "collectible",
    "keys": "key",
    "highlights": "highlight",
    "souvenir highlight": "highlight",
    "equipment": "other",
    "tools": "other",
    "pass": "other",
}


def _index_names(rows: list[dict[str, Any]], extra_prefixes: tuple[str, ...] = ()) -> set[str]:
    names: set[str] = set()
    for row in rows:
        for key in ("market_hash_name", "name"):
            value = row.get(key)
            if value:
                names.add(value)
                for prefix in extra_prefixes:
                    names.add(f"{prefix}{value}")
    return names


def build_catalog_index(catalogs: dict[str, list[dict[str, Any]]]) -> dict[str, set[str]]:
    return {
        "skin": _index_names(catalogs.get("skins") or []),
        "case": _index_names(catalogs.get("crates") or []),
        "sticker": _index_names(catalogs.get("stickers") or []),
        "agent": _index_names(catalogs.get("agents") or []),
        "music_kit": _index_names(
            catalogs.get("music_kits") or [],
            extra_prefixes=("Music Kit | ", "StatTrak™ Music Kit | "),
        ),
        "patch": _index_names(catalogs.get("patches") or []),
        "graffiti": _index_names(catalogs.get("graffiti") or []),
        "charm": _index_names(catalogs.get("keychains") or []),
        "collectible": _index_names(catalogs.get("collectibles") or []),
        "key": _index_names(catalogs.get("keys") or []),
    }


def classify_item(
    market_hash_name: str,
    *,
    catalog_index: dict[str, set[str]] | None = None,
    waxpeer_type: str | None = None,
) -> str:
    name = market_hash_name or ""
    base, _wear, _stattrak, _souvenir = split_market_hash_name(name)
    index = catalog_index or {}

    for kind in (
        "agent",
        "sticker",
        "patch",
        "graffiti",
        "music_kit",
        "charm",
        "key",
        "collectible",
        "case",
        "skin",
    ):
        names = index.get(kind) or set()
        if name in names or base in names:
            return "case" if kind == "case" and _looks_like_case(name) else (
                "container" if kind == "case" else kind
            )

    if waxpeer_type:
        mapped = WAXPEER_TYPE_KIND.get(waxpeer_type.strip().lower())
        if mapped:
            return mapped

    return classify_by_name(name)


def classify_by_name(name: str) -> str:
    if name.startswith("Sticker |") or name.startswith("Sticker Slab |"):
        return "sticker"
    if name.startswith("Patch |"):
        return "patch"
    if "Graffiti |" in name or name.startswith("Sealed Graffiti |"):
        return "graffiti"
    if name.startswith("Music Kit |") or name.startswith("StatTrak™ Music Kit |"):
        return "music_kit"
    if name.startswith("Charm |") or name.startswith("Souvenir Charm |"):
        return "charm"
    if name.endswith(" Key"):
        return "key"
    if name.endswith(" Case"):
        return "case"
    if (
        name.endswith(" Capsule")
        or name.endswith(" Package")
        or name.endswith(" Music Kit Box")
        or "Souvenir Package" in name
    ):
        return "container"
    if name.startswith("★") or " | " in name:
        return "skin"
    return "other"


def _looks_like_case(name: str) -> bool:
    return name.endswith(" Case")
