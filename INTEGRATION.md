# Data exchange

## Price snapshots

In Intelligence Center, **Reload local snapshot** reads the root research_data.json file through GET /api/research. **Preview research JSON** sends a local file to POST /api/research for temporary display. Both requests validate the provisional format and return summaries. Neither changes the chart archive. Leaving the page clears the preview. The dashboard does not contact a marketplace. See [research integration](docs/integration.md) for field mappings.

The complete live catalog lives in `data/live/latest.json.gz` and is updated by `python3 -m skinlab refresh`. Intelligence Center continues to read `research_data.json`. Refresh at most once every 5.5 minutes.

## Historical chart archive

Settings accepts only the nested root schema.json format (Draft 2020-12). The application never executes imported data or follows source URLs.

Import an archive via Settings or POST /api/import with application/json. Maximum 8 MiB. Each accepted file replaces the current snapshot. GET /api/export returns the normalized exchange. GET /api/data returns derived series and metadata. See demo.json for a synthetic example.

Use version 1.0, historical or synthetic mode, USD and UTC timestamps with Z or zero offset. Provide unique nonempty item and source IDs, names, source URLs, retrieval timestamps and generation time. Each observation references a declared source. Duplicate item/source/venue/price_type/UTC instant combinations fail validation. Use null for missing volume, never a guessed zero. Prices must be between 1e-8 and 1e12 USD and volume below 2^53. Use microsecond precision or coarser.

Optional item fields are collection, rarity, wear (strings) and float_value (0–1). Optional observation fields are venue (wallet, cash, unknown) and price_type (listing, sale, unknown). Omitted fields normalize to unknown. Do not mix unlabeled types in a source. Supply explicit values for reliable comparisons. Provide at least two distinct UTC dates per series for returns.

Research fields such as announcements and population are outside the chart archive and are not displayed in this price view. No API secrets are required for file import.
