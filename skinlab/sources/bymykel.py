"""ByMykel CSGO-API item-characteristic lookup."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from skinlab.constants import BYMYKEL_CACHE_TTL_SECONDS
from skinlab.http_client import FetchError, fetch_json
from skinlab.persist import CACHE_DIR, ensure_dirs
from skinlab.timeutil import utc_now

BASE_URL = "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/api/en"
SKINS_URL = f"{BASE_URL}/skins.json"
CRATES_URL = f"{BASE_URL}/crates.json"
COLLECTIONS_URL = f"{BASE_URL}/collections.json"
CATALOG_FILES = {
    "skins": "skins.json",
    "crates": "crates.json",
    "collections": "collections.json",
    "stickers": "stickers.json",
    "agents": "agents.json",
    "music_kits": "music_kits.json",
    "patches": "patches.json",
    "graffiti": "graffiti.json",
    "keychains": "keychains.json",
    "collectibles": "collectibles.json",
    "keys": "keys.json",
}

WEAR_SUFFIX = re.compile(
    r"^(?P<base>.+) \((?P<wear>Factory New|Minimal Wear|Field-Tested|Well-Worn|Battle-Scarred)\)$"
)


def fetch_skins() -> list[dict[str, Any]]:
    return _fetch_list(SKINS_URL, "skins.json")


def fetch_crates() -> list[dict[str, Any]]:
    return _fetch_list(CRATES_URL, "crates.json")


def fetch_collections() -> list[dict[str, Any]]:
    return _fetch_list(COLLECTIONS_URL, "collections.json")


def fetch_catalogs(use_cache: bool = True) -> dict[str, list[dict[str, Any]]]:
    catalogs: dict[str, list[dict[str, Any]]] = {}
    for key, filename in CATALOG_FILES.items():
        catalogs[key] = _fetch_list(f"{BASE_URL}/{filename}", filename, use_cache=use_cache)
    return catalogs


def _fetch_list(url: str, filename: str, use_cache: bool = True) -> list[dict[str, Any]]:
    cached = _read_cache(filename) if use_cache else None
    if cached is not None:
        return cached
    payload = fetch_json(url, timeout=90)
    if not isinstance(payload, list):
        raise ValueError(f"ByMykel {filename} did not return a list")
    if use_cache:
        _write_cache(filename, payload)
    return payload


def _cache_path(filename: str) -> Path:
    return CACHE_DIR / filename


def _read_cache(filename: str) -> list[dict[str, Any]] | None:
    path = _cache_path(filename)
    meta_path = CACHE_DIR / f"{filename}.meta.json"
    if not path.exists() or not meta_path.exists():
        return None
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        retrieved = datetime.strptime(meta["retrieved_at"], "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc
        )
        if utc_now() - retrieved > timedelta(seconds=BYMYKEL_CACHE_TTL_SECONDS):
            return None
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, list) else None


def _write_cache(filename: str, payload: list[dict[str, Any]]) -> None:
    try:
        ensure_dirs()
        _cache_path(filename).write_text(json.dumps(payload, ensure_ascii=True), encoding="utf-8")
        (CACHE_DIR / f"{filename}.meta.json").write_text(
            json.dumps({"retrieved_at": utc_now().strftime("%Y-%m-%dT%H:%M:%SZ")}) + "\n",
            encoding="utf-8",
        )
    except OSError:
        return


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
    catalogs: dict[str, list[dict[str, Any]]] | None = None,
    item_kind: str | None = None,
) -> dict[str, Any]:
    catalogs = catalogs or {}
    base, wear, stattrak, souvenir = split_market_hash_name(market_hash_name)
    collection_by_id = {row["id"]: row for row in collections if "id" in row}

    crate_hit = _match_named(crates, market_hash_name, base)
    if crate_hit:
        crate = crate_hit
        kind = "case" if market_hash_name.endswith(" Case") else "container"
        return {
            "item_kind": item_kind or kind,
            "wear": None,
            "stattrak": False,
            "souvenir": False,
            "rarity": (crate.get("rarity") or {}).get("name") if isinstance(crate.get("rarity"), dict) else crate.get("rarity"),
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
            "item_kind": item_kind or "skin",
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

    cosmetic_sources = [
        ("sticker", catalogs.get("stickers") or []),
        ("agent", catalogs.get("agents") or []),
        ("music_kit", catalogs.get("music_kits") or []),
        ("patch", catalogs.get("patches") or []),
        ("graffiti", catalogs.get("graffiti") or []),
        ("charm", catalogs.get("keychains") or []),
        ("collectible", catalogs.get("collectibles") or []),
        ("key", catalogs.get("keys") or []),
    ]
    for kind, rows in cosmetic_sources:
        hit = _match_named(rows, market_hash_name, base)
        if not hit and kind == "music_kit":
            stripped = base
            for prefix in ("Music Kit | ", "StatTrak™ Music Kit | "):
                if market_hash_name.startswith(prefix):
                    stripped = market_hash_name[len(prefix) :]
                    break
            hit = _match_named(rows, stripped, stripped)
        if not hit:
            continue
        collection_names = [c.get("name") for c in (hit.get("collections") or []) if c.get("name")]
        crate_names = [c.get("name") for c in (hit.get("crates") or []) if c.get("name")]
        rarity = hit.get("rarity")
        rarity_name = rarity.get("name") if isinstance(rarity, dict) else rarity
        return {
            "item_kind": item_kind or kind,
            "wear": None,
            "stattrak": stattrak,
            "souvenir": souvenir,
            "rarity": rarity_name,
            "min_float": None,
            "max_float": None,
            "paint_index": None,
            "collection_names": collection_names,
            "crate_names": crate_names,
            "collection_availability": (
                "Found in crates: " + ", ".join(crate_names) if crate_names else None
            ),
            "characteristics_source_id": "bymykel_csgo_api",
        }

    return {
        "item_kind": item_kind or "other",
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


def _match_named(rows: list[dict[str, Any]], market_hash_name: str, base: str) -> dict[str, Any] | None:
    for row in rows:
        names = {row.get("market_hash_name"), row.get("name")}
        if market_hash_name in names or base in names:
            return row
    return None


# FetchError is imported so callers can keep catching source failures uniformly.
_ = FetchError
