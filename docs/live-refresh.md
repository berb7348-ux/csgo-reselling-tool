# Live price refresh

The research engine can refresh current public prices for CS2 skins and other cosmetics without logging in, placing orders, or calling Steam Community Market.

## What is live

- Skinport listing snapshots: min, median, mean, max, suggested price, and listing quantity
- Skinport completed-sale aggregates for 24 hours, 7 days, 30 days, and 90 days, including reported volume
- Waxpeer cash-market reported minima and listing counts
- Waxpeer `steam_price` stored as a Steam Wallet reference, not a direct Steam Market read

Unavailable prices stay null. Listing observations keep `volume: null`. Waxpeer does not report completed-sale volume, so that volume stays null.

## Commands

```bash
python3 -m pip install -r requirements.txt
python3 -m skinlab refresh
python3 -m skinlab counts
python3 -m skinlab validate --input research_data.json
```

`refresh` writes:

- `data/live/latest.json.gz` — complete current catalog
- `data/live/latest.json` — uncompressed local copy, not committed
- `data/live/history/*.json.gz` — last 12 snapshots
- `research_data.json` — provisional research export rebuilt from the same refresh

## Safe cadence

Refresh no more often than once every 5.5 minutes.

- Skinport caches `/v1/items` and `/v1/sales/history` for 5 minutes and asks clients to wait a little longer than that window.
- Those two endpoints share a limit of 8 requests per 5 minutes. One refresh uses 2 requests.
- After HTTP 429, wait a full 5-minute window and send no Skinport requests during that wait.
- Waxpeer `/v1/prices` is a single catalog request. Public Waxpeer guides describe refreshing that list every 1-2 minutes; this package uses the slower Skinport interval for the combined job.

If a refresh is requested too soon, the command exits with status 3 and leaves the previous snapshot in place.

## Gaps that remain

- Steam Community Market sale history is not collected.
- CSFloat, BUFF.163, DMarket, and BitSkins need credentials and are not ingested.
- Doppler and other Skinport `version` rows stay separate items. Waxpeer `/v1/prices` is name-level and is not copied onto those versions.
- `research_data.json` does not contain the full live catalog.
