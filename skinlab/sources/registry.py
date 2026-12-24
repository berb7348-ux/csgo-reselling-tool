"""Catalog of researched sources, including those that were not ingested."""

from __future__ import annotations

SOURCE_CATALOG = [
    {
        "source_id": "skinport",
        "name": "Skinport",
        "homepage": "https://skinport.com/",
        "api_base": "https://api.skinport.com/v1",
        "access": "public_documented_api",
        "value_domain": "cash_market",
        "used_in_export": True,
        "notes": (
            "Documented public REST API. /v1/items returns current listing statistics. "
            "/v1/sales/history returns aggregated completed sales. USD supported. "
            "No API key required for these endpoints. Accept-Encoding: br required."
        ),
    },
    {
        "source_id": "waxpeer",
        "name": "Waxpeer",
        "homepage": "https://waxpeer.com/",
        "api_base": "https://api.waxpeer.com",
        "access": "public_documented_api",
        "value_domain": "mixed",
        "used_in_export": True,
        "notes": (
            "Documented GET /v1/prices?game=csgo requires no API key. Integer prices use "
            "1000 = $1.00 USD. Field min is the reported minimum price; count is listing count. "
            "steam_price is Waxpeer's reported Steam reference, stored as steam_wallet."
        ),
    },
    {
        "source_id": "steam_web_api",
        "name": "Steam Web API",
        "homepage": "https://partner.steamgames.com/doc/webapi_overview",
        "api_base": "https://api.steampowered.com",
        "access": "public_web_api_keyless",
        "value_domain": "not_applicable",
        "used_in_export": True,
        "notes": (
            "GetNumberOfCurrentPlayers and GetNewsForApp are documented keyless methods on "
            "api.steampowered.com. Steam Web API Terms of Use apply, including the 100,000 "
            "calls/day cap. These methods do not return skin prices."
        ),
    },
    {
        "source_id": "bymykel_csgo_api",
        "name": "ByMykel CSGO-API",
        "homepage": "https://github.com/ByMykel/CSGO-API",
        "api_base": "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/api/en",
        "access": "public_documented_dataset",
        "value_domain": "not_applicable",
        "used_in_export": True,
        "notes": (
            "Unofficial MIT-licensed JSON extracted from CS2 game files. Used for item "
            "characteristics, float ranges, collections, and crate availability. No prices."
        ),
    },
    {
        "source_id": "steamcharts",
        "name": "Steam Charts",
        "homepage": "https://steamcharts.com/app/730",
        "api_base": "https://steamcharts.com/app/730/chart-data.json",
        "access": "public_documented_dataset",
        "value_domain": "not_applicable",
        "used_in_export": True,
        "notes": (
            "Third-party concurrent-player history collected from the Steam Web API since 2012. "
            "Not affiliated with Valve. Used only for player-population trend context."
        ),
    },
    {
        "source_id": "steam_community_market",
        "name": "Steam Community Market",
        "homepage": "https://steamcommunity.com/market/",
        "api_base": "https://steamcommunity.com/market",
        "access": "restricted",
        "value_domain": "steam_wallet",
        "used_in_export": False,
        "notes": (
            "Valve does not publish a public market-price API for CS2. Undocumented website "
            "JSON endpoints exist, but the Steam Subscriber Agreement (updated 2026-09-10) "
            "prohibits scripts, bots, or other non-human-controlled systems interacting with "
            "Steam Content and Services. This package does not collect those endpoints."
        ),
    },
    {
        "source_id": "csfloat",
        "name": "CSFloat",
        "homepage": "https://csfloat.com/",
        "api_base": "https://csfloat.com/api/v1",
        "access": "unavailable",
        "value_domain": "cash_market",
        "used_in_export": False,
        "notes": (
            "Official docs describe listings and sales history. Most routes expect an API key. "
            "Unauthenticated collection from this environment returned HTTP 429."
        ),
    },
    {
        "source_id": "buff163",
        "name": "BUFF.163",
        "homepage": "https://buff.163.com/",
        "api_base": "https://buff.163.com",
        "access": "restricted",
        "value_domain": "cash_market",
        "used_in_export": False,
        "notes": (
            "Official developer API requires login, bearer token, IP whitelist, and a signed "
            "usage commitment. Prices are CNY. Public market pages require login. Not ingested."
        ),
    },
    {
        "source_id": "dmarket",
        "name": "DMarket",
        "homepage": "https://dmarket.com/",
        "api_base": "https://api.dmarket.com",
        "access": "unavailable",
        "value_domain": "cash_market",
        "used_in_export": False,
        "notes": (
            "Trading API requires Ed25519-signed keys. Legacy public market items endpoint "
            "returned HTTP 410 Gone from this environment; v2 offers returned HTTP 401."
        ),
    },
    {
        "source_id": "bitskins",
        "name": "BitSkins",
        "homepage": "https://bitskins.com/",
        "api_base": "https://api.bitskins.com",
        "access": "restricted",
        "value_domain": "cash_market",
        "used_in_export": False,
        "notes": "REST API v2 requires x-apikey or x-auth-token. No private keys are used here.",
    },
    {
        "source_id": "reddit",
        "name": "Reddit",
        "homepage": "https://www.reddit.com/r/GlobalOffensive/",
        "api_base": "https://oauth.reddit.com",
        "access": "unavailable",
        "value_domain": "not_applicable",
        "used_in_export": False,
        "notes": (
            "Community sentiment from Reddit would require OAuth credentials. Logged-out JSON "
            "returned HTTP 403 from this environment. No Reddit posts were ingested."
        ),
    },
    {
        "source_id": "steamdb",
        "name": "SteamDB",
        "homepage": "https://steamdb.info/",
        "api_base": None,
        "access": "restricted",
        "value_domain": "not_applicable",
        "used_in_export": False,
        "notes": "No public API. Automated scraping is prohibited by SteamDB. Not collected.",
    },
    {
        "source_id": "csgostash",
        "name": "CSGOStash / stash.clash.gg",
        "homepage": "https://csgostash.com/",
        "api_base": None,
        "access": "restricted",
        "value_domain": "not_applicable",
        "used_in_export": False,
        "notes": (
            "No official public API. The former CSGOStash site is associated with a gambling "
            "platform. Item characteristics are taken from ByMykel CSGO-API instead."
        ),
    },
]


def catalog_for_export(used_ids: set[str]) -> list[dict]:
    rows = []
    for source in SOURCE_CATALOG:
        row = dict(source)
        row["used_in_export"] = source["source_id"] in used_ids
        rows.append(row)
    return rows
