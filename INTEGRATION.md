# Research exchange

Use the root schema.json (Draft 2020-12). The separate intelligence ZIP uses a provisional format. Its producer must export the shared contract before integration. The application never executes downloaded research code or follows source URLs.

Import research_data.json via Settings or POST /api/import with application/json. Maximum 8 MiB. Each accepted file replaces the current snapshot. GET /api/export returns the normalized exchange. GET /api/data returns derived series and metadata. See demo.json for a synthetic example.

Use version 1.0, historical or synthetic mode, USD and UTC timestamps with Z or zero offset. Provide unique nonempty item and source IDs, names, source URLs, retrieval timestamps and generation time. Each observation references a declared source. Duplicate item/source/venue/price_type/UTC instant combinations fail validation. Use null for missing volume, never a guessed zero. Prices must be between 1e-8 and 1e12 USD and volume below 2^53. Use microsecond precision or coarser.

Optional item fields are collection, rarity, wear (strings) and float_value (0–1). Optional observation fields are venue (wallet, cash, unknown) and price_type (listing, sale, unknown). Omitted fields normalize to unknown. Do not mix unlabeled types in a source. Supply explicit values for reliable comparisons. Provide at least two distinct UTC dates per series for returns.

Research reports, sentiment, player counts, availability, reliability scores, news and macroeconomic data still need an agreed extension with timestamps, units and source attribution. No API secrets are required for file import.
