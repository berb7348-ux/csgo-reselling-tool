# Architecture

FastAPI serves the built React/TypeScript client and JSON endpoints from one loopback origin. Run a single worker. Import notifications use /ws. The client can also reload the local database manually or on an interval. Accent, heatmap and refresh preferences use browser storage.

- research.py validates research snapshots for the Intelligence Center. GET reads the local file and POST previews a separate file in memory. Neither route writes to SQLite or sends prices to the simulator.
- adapter.py validates the exchange before persistence.
- storage.py uses SQLAlchemy JSON tables with integer keys. Archive replacement is transactional. Item and source IDs are application-level references. Import logs and paper portfolios, orders and result curves survive replacement. Back up the SQLite database with the server stopped to preserve these records. Archive export contains only exchange data.
- analytics.py groups by source, venue and price type. Daily bars aggregate ordered UTC observations. A single observation produces a flat candle. Missing days are not filled. Volatility is population standard deviation of interval percentage changes. Bands use 20 closes and two population standard deviations. RSI uses simple rolling gains and losses over 14 changes. Anomalies compare each change with the previous 20.
- src/model.ts rebases each item to 100 on the first shared date and averages the rebased prices on shared dates. Different series coverage can shorten this benchmark relative to a simulation.
- Simulations use whole units, one position and symmetric fees. Trend targets long only above the trailing 20-close mean. Hold targets long from the first signal. Fills use a later close, never the signal bar. Drawdown measures peak-to-equity loss. Wins and losses count closed non-flat trades. Liquidity, slippage and gaps in calendar time are not modeled.

SQLite is the tested default. For PostgreSQL install psycopg and set DATABASE_URL in a private .env to a SQLAlchemy postgresql+psycopg URL. PostgreSQL has not been tested. The app creates missing tables, with no schema migration system. Reserved sentiment and event tables have no feed yet. Local use only. Large imports and synchronous calculations can temporarily block requests.
