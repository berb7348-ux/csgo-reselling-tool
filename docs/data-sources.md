# Data sources

Research date: 2026-12-25. All collection is read-only. No private API keys are used. If a source could not be fetched legally or reliably, the gap is recorded and no prices, volumes, or sentiment were invented.

Live refreshes ingest the full public Skinport and Waxpeer CS2 catalogs, including skins, stickers, cases, agents, music kits, patches, graffiti, charms, and other cosmetics those catalogs actually return. `research_data.json` keeps a validated research subset. The complete live snapshot is `data/live/latest.json.gz`.

## Sources used in `research_data.json`

### Skinport

- Homepage: https://skinport.com/
- Docs: https://docs.skinport.com/
- Endpoints used:
  - `GET https://api.skinport.com/v1/items?app_id=730&currency=USD`
  - `GET https://api.skinport.com/v1/sales/history?app_id=730&currency=USD`
- API availability: public, documented, no key required for these two endpoints
- Cost: free public endpoints
- Rate limits: 8 requests / 5 minutes shared by `/items` and `/sales/history`; 1000 requests / hour global. Responses cached 5 minutes. `Accept-Encoding: br` is required. Docs: https://docs.skinport.com/introduction/rate-limits. Safe refresh cadence is once every 5.5 minutes. A refresh omits `market_hash_name` on `/sales/history` so one request returns the full catalog.
- After HTTP 429, wait a full 5-minute window with no further Skinport requests. Extra requests during a block extend the window.
- Permitted usage: Skinport publishes these endpoints for integration. This package only reads public market statistics.
- Value domain: cash market
- What was taken:
  - listing min / median / mean / max / suggested prices
  - listing quantity
  - completed-sale min / median / average / max and volume for 24h, 7d, 30d, 90d
- Accuracy and limitations:
  - Listing max and mean can be dominated by outlier asks, stickers, or rare patterns.
  - Sales history is aggregated, not a tick-level tape.
  - Window timestamps are not provided; retrieval time is stored as `observed_at`.
  - Doppler and similar variants need `market_hash_name` plus `version`.

### Waxpeer

- Docs: https://docs.waxpeer.com/api/buy-items/prices
- Endpoint used: `GET https://api.waxpeer.com/v1/prices?game=csgo`
- API availability: documented public prices endpoint, no key
- Cost: free for this endpoint
- Rate limits: the prices page does not publish a numeric cap; search-by-name endpoints are documented at 20 requests / minute and require a key. Waxpeer public guides describe loading the full CS2 list once and refreshing every 1-2 minutes. This package makes one catalog request per refresh and follows the slower 5.5-minute Skinport window.
- Permitted usage: public documented price list. No buy/sell calls are made.
- Prices: integers where `1000 = $1.00 USD`
- Fields used:
  - `min` stored as cash-market listing / reported minimum
  - `count` stored as listing quantity
  - `steam_price` stored as a Waxpeer-reported Steam Wallet reference, not a direct Steam observation
- Limitations: documentation titles `min` as minimum price, while one table cell says minimum buy order. Completed-sale volume is not reported, so volume is null.

### Steam Web API

- Player count: `GET https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/?appid=730`
- News: `GET https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/?appid=730&feeds=steam_community_announcements`
- API availability: documented keyless methods on `api.steampowered.com`
- Cost: free
- Rate limits: Steam Web API Terms of Use cap 100,000 calls/day
- Permitted usage: public Steam Data under the Steam Web API Terms of Use. This package does not present itself as Valve-endorsed.
- Limitations: current players only, no history; news excerpts are truncated by the API `maxlength` parameter.

### ByMykel CSGO-API

- Repo: https://github.com/ByMykel/CSGO-API
- Files used: `skins.json`, `crates.json`, `collections.json`, `stickers.json`, `agents.json`, `music_kits.json`, `patches.json`, `graffiti.json`, `keychains.json`, `collectibles.json`, `keys.json`
- API availability: public static JSON on GitHub, MIT license
- Cost: free
- Rate limits: GitHub raw content limits apply; this package fetches each file once
- Used for: rarity, float range, wears, StatTrak/Souvenir flags, collections, crates, collection release dates, and cosmetic category labels. Catalogs are cached locally for 24 hours.
- Limitations: unofficial extraction from game files; no prices, volumes, or unbox counts

### Steam Charts

- Page: https://steamcharts.com/app/730
- Chart data: https://steamcharts.com/app/730/chart-data.json
- Availability: public website dataset; no official API contract
- Cost: free
- About page: the site collects concurrent players from the Steam Web API hourly and is not affiliated with Valve
- Used for: historical concurrent-player context
- Limitations: third-party sampling; not a skin-demand series; robots.txt was not published (HTTP 404)

## Sources documented but not ingested

### Steam Community Market

- No public Valve API for CS2 market prices. `ISteamEconomy/GetMarketPrices` is publisher-only.
- Undocumented website endpoints can return listing snapshots and sale history, but the Steam Subscriber Agreement updated 2026-09-10 prohibits scripts, bots, macros, or other non-human-controlled systems interacting with Steam Content and Services.
- Decision: do not collect. Historical Steam Wallet sale series are a documented gap.
- Community-reported limits for the old `priceoverview` endpoint are unofficial and are not used here.

### CSFloat

- Docs: https://docs.csfloat.com/
- Listings and `/history/{name}/sales` exist; most routes expect an API key.
- Unauthenticated probe from this environment: HTTP 429.
- Not ingested.

### BUFF.163

- Official developer API requires login, token, IP whitelist, and a signed commitment.
- Prices are CNY, not USD.
- Public market pages require login.
- Not ingested.

### DMarket

- Trading API requires signed API keys.
- Legacy `GET /exchange/v1/market/items` returned HTTP 410 Gone.
- `GET /marketplace-api/v2/offers` returned HTTP 401.
- Not ingested.

### BitSkins

- API v2 requires `x-apikey` or `x-auth-token`.
- Not ingested.

### Reddit

- Community text would need OAuth. Logged-out JSON returned HTTP 403.
- No Reddit sentiment was classified.

### SteamDB

- No public API. Scraping is prohibited.
- Not collected.

### CSGOStash / stash.clash.gg

- No official public API. The former database is associated with a gambling platform.
- Item characteristics come from ByMykel instead.

## Supply statistics

No permitted source in this run reported global CS2 item supply or unbox counts. Skinport `quantity` and Waxpeer `count` are marketplace listing counts only.

## Accuracy summary

| Topic | Best available public evidence in this export | Main limitation |
| --- | --- | --- |
| Cash listing prices | Skinport and Waxpeer snapshots | Outlier listings; snapshot timing |
| Cash completed sales | Skinport window aggregates | Not tick-level; overlapping windows |
| Steam Wallet prices | Waxpeer `steam_price` only | Second-hand reference; Steam Market not collected |
| Historical Steam sale tape | Unavailable | Policy and lack of a public API |
| Float / collection | ByMykel game-file JSON | No per-listing float without a marketplace inspect API |
| Player population | Steam Web API now + Steam Charts history | Concurrent players, not unique owners |
| Community sentiment | Not available without credentials | Official announcements only |
