# SKINLAB

Local historical research dashboard for CS2 item data. The first launch creates 12 fictional items with 120 daily records each. Nothing connects to a marketplace or executes real orders.

## Windows

Extract the entire ZIP into a writable folder. Double-click **start.bat** and leave its window open.

- A portable Windows x64 package includes a runtime folder and the compiled dashboard. No separate installation is needed.
- A source ZIP from GitHub needs Python 3.11–3.13 with venv and Node.js 22+ with npm. Python 3.12 and Node.js 24 LTS are recommended. On the first run, start.bat runs setup.bat automatically. To rebuild or repair the source installation, run setup.bat again.

When **SKINLAB is ready** appears, the browser should open. If it doesn't, paste the exact address printed in the console into the browser on the same PC. The default port is 8765. If occupied, the launcher selects a free port. Use **stop.bat** in that folder to shut down.

If startup fails, the console stays open. For source installations, setup.log contains the installation output. Keep the last few lines of the error for troubleshooting and redact personal paths and credentials before sharing. The local database stays in the application folder, so keep the folder if it contains data you need.

## Linux / development

Run these commands in the repository root with Python 3.12 and Node.js 24.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm ci
npm run build
.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8765
```

Open the local server on port 8765. API documentation is at /docs. Test with `.venv/bin/python -m pytest -q` and `npm test`. Windows uses .venv\Scripts\python.exe.

Use Settings to export before replacing the archive. Load demo.json to restore fictional data. Select a series in the top menu to set the comparison group. Chart dates use UTC. The heatmap and latest volume use the last interval available for each series, which can differ in date. Missing volume displays as a dash. No execution or financial account credentials are needed.

See [architecture](ARCHITECTURE.md) and [integration](INTEGRATION.md). Charts use [TradingView Lightweight Charts](https://www.tradingview.com/), copyright TradingView, Inc., Apache 2.0. See the package NOTICE and LICENSE.

## Market intelligence

The **Intelligence Center** reads the local research snapshot separately from the historical chart archive. See [research integration](docs/integration.md), [sources](docs/data-sources.md) and [methodology](docs/methodology.md). The independent Python package lives under `skinlab/`. Verify an export with `python -m skinlab validate --input research_data.json` in the activated environment.
