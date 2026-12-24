# SKINLAB market intelligence

Independent CS2 market-intelligence and research component. This repository does **not** contain the main dashboard.

The package collects permitted public data, documents sources that could not be used, computes descriptive analytics, and exports `research_data.json`.

Educational research only. No real-money trading recommendations, purchases, sales, case opening, gambling, or account automation.

## Schema

The shared `schema.json` contract was not found. This project therefore ships a clearly labeled provisional contract:

- `schema.provisional.json`
- export field `"schema_status": "provisional"`
- details in `docs/schema-status.md`

`research_data.json` validates against the provisional schema at version 1.0.

## Install

```bash
python3 -m pip install -r requirements.txt
```

## Collect and validate

```bash
python3 -m skinlab collect --output research_data.json
python3 -m skinlab validate --input research_data.json
```

## Tests

```bash
python3 -m pytest -q
```

## Layout

- `skinlab/` Python package
- `skinlab/sources/` public-source adapters
- `skinlab/analytics/` volatility, liquidity, supply, anomalies, sentiment, reliability
- `docs/data-sources.md` source research
- `docs/methodology.md` research methodology
- `docs/integration.md` instructions for the separate dashboard/integration work
- `research_data.json` latest export

## Data rules

- USD prices only
- UTC timestamps ending in `Z`
- unique item, source, and observation identifiers
- source attribution on every observation
- `volume: null` when volume is unavailable
- listing prices kept separate from completed transactions
- Steam Wallet values kept separate from cash-market values
- no fabricated observations or undocumented estimates
