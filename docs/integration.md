# Integration instructions

SKINLAB market intelligence is an independent research component. It does not include the main dashboard, analytics UI, or simulation front end.

## Price snapshot contract

The independent collector uses schema.provisional.json for research_data.json. The root schema.json describes the separate historical archive. [Schema status](schema-status.md) explains the distinction.

The dashboard reads only local research files, up to 8 MiB. The Intelligence Center shows records classified as skins, keyed by exact item ID. The reader uses the newest observation by UTC timestamp for each supported statistic and rejects ambiguous duplicates. The dashboard does not fetch URLs supplied by the file.

| Source | Export statistic | Dashboard use |
| --- | --- | --- |
| Skinport | window_median_sale | USD completed-sale median and count for a single selected window |
| Skinport | median_listing | Median cash asking price |
| Waxpeer | reported_minimum, cash_market | Reported cash reference |
| Waxpeer | reported_minimum, steam_wallet | Indirect wallet reference |

The default window is seven days. The other options are 24 hours, 30 days and 90 days. Each includes the period immediately before collection. Count each window once, since the minimum, mean, median and maximum share the same underlying sales. A missing median or a window with zero sales displays a dash. A missing count stays unknown. Spot values can reflect a different collection time. The source of each displayed price is declared by the export. File validation cannot independently verify the reported values.

## How the other components should read the export

1. Load `research_data.json`.
2. Reject the file if `schema_version` is not `"1.0"`.
3. Require `schema_status: "provisional"` for this snapshot format.
4. Join `observations[].item_id` to `items[].item_id`.
5. Join `observations[].source_id` to `sources[].source_id`.
6. Keep listing prices separate from completed transactions (`price_type`).
7. Keep Steam Wallet values separate from cash-market values (`value_domain`).
8. Treat `volume: null` as unavailable, not zero.
9. Display `data_gaps` rather than interpolating missing series.
10. Show `disclaimer` on any research view.

## Live prices

`python3 -m skinlab refresh` fetches the full public Skinport and Waxpeer catalogs, writes `data/live/latest.json.gz`, keeps the last 12 gzipped snapshots in `data/live/history/`, and rebuilds `research_data.json` from those live rows.

The live snapshot is the complete current catalog. `research_data.json` stays on the provisional observation contract and stores a research subset with full attribution, listing versus completed-sale fields, and Steam Wallet versus cash-market fields. Dashboard preview currently rejects files larger than 8 MiB, so the full catalog is not copied into `research_data.json`.

Safe cadence: once every 5.5 minutes or slower. That interval is longer than Skinport's 5-minute cache and uses 2 of the 8 Skinport item-endpoint requests allowed per 5 minutes. Waxpeer documents refreshing the full `/v1/prices` list every 1-2 minutes; this package uses the slower Skinport window for the combined refresh. If a refresh is requested too soon, the command exits with status 3 and keeps the previous snapshot.

## Regenerating the export

```bash
python3 -m pip install -r requirements.txt
python3 -m skinlab refresh --output research_data.json
python3 -m skinlab validate --input research_data.json
python3 -m skinlab counts
```

`python3 -m skinlab collect` runs the same refresh path. Skinport allows 8 requests per 5 minutes for the two endpoints used here. Do not poll faster than the documented cache window.

## Python import

```python
from skinlab.pipeline import collect_research_data
from skinlab.analytics.volatility import realized_volatility
from skinlab.schema import validate_research_data

payload = collect_research_data()
assert validate_research_data(payload) == []
```

## Fields the dashboard can rely on

- `items[]` characteristics: rarity, float range, collections, crates
- `observations[]` USD prices with source attribution
- `population.current` and `population.history`
- `announcements[]` official Steam posts with lexicon sentiment
- `analytics.volatility`, `liquidity`, `supply`, `anomalies`, `reliability`
- `data_gaps[]`

## Independence rules

- Do not import dashboard code into `skinlab`.
- Do not require this package to render UI.
- Do not add order placement, inventory automation, or case-opening flows.
- Simulations, if built elsewhere, must remain educational and must not consume this export as a live trading feed.
