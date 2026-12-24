# Schema status

The project asked for a shared `schema.json` as the integration contract for `research_data.json` at schema version 1.0.

## Search result

`schema.json` was not found after searching:

- the git checkout at `/agent/repos/csgo-reselling-tool`
- `/workspace`
- `/agent`
- common upload and temporary paths
- the Project store
- the GitHub repository contents (the remote tree contains only `README.md`)

## What this package ships

Because the shared contract was missing, this package defines a **provisional** schema:

- file: `schema.provisional.json`
- version: `1.0`
- status field in the export: `"schema_status": "provisional"`

`research_data.json` validates against `schema.provisional.json`. This provisional file is **not** presented as the missing shared contract.

If the real `schema.json` is supplied later:

1. Place it at the repository root as `schema.json`.
2. Update collectors and exporters to match that file exactly.
3. Regenerate `research_data.json`.
4. Do not keep a conflicting provisional contract as if it were shared.
