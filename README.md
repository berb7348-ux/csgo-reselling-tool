# SKINLAB

Local historical research dashboard for CS2 item data. The first launch creates 12 fictional items with 120 daily records each. Nothing connects to a marketplace or executes real orders.

## Windows

Install Python 3.12 with the Windows launcher and Node.js 22.12+ (24 recommended). Run setup.bat, then start.bat. The browser opens after the API responds. Use stop.bat from the same folder to stop the server. Rebuild after frontend changes. Windows launchers have only been reviewed on Linux.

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

The **Intelligence Center** reads the local research snapshot separately from the historical chart archive. See [research integration](docs/integration.md), [sources](docs/data-sources.md), [live refresh](docs/live-refresh.md) and [methodology](docs/methodology.md). The independent Python package lives under `skinlab/`. Verify an export with `python -m skinlab validate --input research_data.json` in the activated environment.

Live public prices for skins and other cosmetics are stored in `data/live/latest.json.gz`. Refresh them with:

```sh
python3 -m skinlab refresh
python3 -m skinlab counts
python3 -m skinlab validate --input research_data.json
```

Wait at least 5.5 minutes between refreshes. Skinport caches `/v1/items` and `/v1/sales/history` for 5 minutes and limits those two endpoints to 8 requests per 5 minutes. A refresh uses two Skinport requests and one Waxpeer catalog request. Do not poll faster than that window. After HTTP 429, wait a full 5-minute window with no Skinport requests.
