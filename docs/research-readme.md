# SKINLAB market intelligence

Independent CS2 market-intelligence and research component. This package collects permitted public data, documents sources that could not be used, computes descriptive analytics, and exports `research_data.json`.

Educational research only. No real-money trading recommendations, purchases, sales, case opening, gambling, or account automation.

## Schema

The research snapshot uses a labeled provisional contract:

- `schema.provisional.json`
- export field `"schema_status": "provisional"`
- details in `docs/schema-status.md`

`schema.json`, when present, is the separate historical chart-archive contract. It is not the research snapshot schema.

`research_data.json` validates against the provisional schema at version 1.0.

## Install

```bash
python3 -m pip install -r requirements.txt
```

## Refresh live prices

```bash
python3 -m skinlab refresh
python3 -m skinlab counts
python3 -m skinlab validate --input research_data.json
```

Wait at least 5.5 minutes between refreshes. See `docs/live-refresh.md`.

The complete live catalog is `data/live/latest.json.gz`. `research_data.json` is the validated research subset.

## Tests

```bash
python3 -m pytest -q
```

## Layout

- `skinlab/` Python package
- `skinlab/sources/` public-source adapters
- `skinlab/analytics/` volatility, liquidity, supply, anomalies, sentiment, reliability
- `data/live/` latest snapshot and short gzipped history
- `docs/data-sources.md` source research
- `docs/live-refresh.md` refresh commands and safe cadence
- `docs/methodology.md` research methodology
- `docs/integration.md` instructions for the separate dashboard/integration work
- `research_data.json` latest research export

## Data rules

- USD prices only
- UTC timestamps ending in `Z`
- unique item, source, and observation identifiers
- source attribution on every observation
- `volume: null` when volume is unavailable
- listing prices kept separate from completed transactions
- Steam Wallet values kept separate from cash-market values
- no fabricated observations or undocumented estimates
