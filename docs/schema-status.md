# Schema status

Two version 1.0 documents coexist. Use the format for the intended view.

- **Research snapshot** uses schema.provisional.json. The collector emits top-level observations with source IDs, item IDs, windows, statistics and value domains. The dashboard reads these through research.py. The original sample records the earlier absence of the shared schema in its historical schema_note.
- **Chart archive** uses schema.json. The dashboard validates nested observations with adapter.py and stores them in SQLite. This is the Settings import format.

The collector validates its own explicit provisional contract even when both files exist. The two formats cannot be interchanged. A 24-hour median and a 7-day median observed at the same time are overlapping summaries. They do not establish a sequence of trades or two historical chart dates.

`schema.json` in this repository is the historical chart-archive contract. It is not the shared research-snapshot contract. Live catalog files under `data/live/` are a separate compact snapshot format and are not a substitute for `schema.provisional.json`.
