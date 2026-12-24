import React, { useState as state, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  PanelsTopLeft,
  Search,
  ChartCandlestick,
  Globe,
  FlaskConical,
  Radio,
  Settings,
  Layers,
  ArrowUpRight,
  RefreshCw,
} from "lucide-react";
import Chart from "./chart";
import { benchmark, sum, type Row } from "./model";
import "./style.css";
const pages = [
  "Command Center",
  "Skin Explorer",
  "Analytics Terminal",
  "Market Economics",
  "Strategy Laboratory",
  "Intelligence Center",
  "Settings",
];
const icons = [
  PanelsTopLeft,
  Search,
  ChartCandlestick,
  Globe,
  FlaskConical,
  Radio,
  Settings,
];
const fmt = (n?: number | null) =>
  n == null
    ? "—"
    : n.toLocaleString("en-US", {
        maximumFractionDigits: 2,
        minimumFractionDigits: 2,
      });
const delta = (n?: number | null) => (
  <span className={(n ?? 0) < 0 ? "red" : "green"}>
    {n == null ? "—" : (n >= 0 ? "+" : "") + fmt(n) + "%"}
  </span>
);
const end = (r: Row) => r.bars.at(-1)!;
const group = (r: Row) => JSON.stringify(r.group);
type Data = {
  mode: string;
  generated: string;
  database: string;
  rows: Row[];
  logs: { action: string; items: number; generated: string }[];
  sources: { id: string; name: string }[];
};
type Result = {
  percent: number;
  pnl: number;
  drawdown: number;
  wins: number;
  losses: number;
  curve: { time: string; close: number }[];
  orders: { time: string; side: string; units: number; price: number }[];
};
async function api(path: string, body?: string) {
  const res = await fetch(
    "/api/" + path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body,
        }
      : undefined,
  );
  if (!res.ok) throw Error(String((await res.json()).detail));
  return res.json();
}
function Stats({ values }: { values: Record<string, React.ReactNode> }) {
  return (
    <div className="stats">
      {Object.entries(values).map(([k, v]) => (
        <section key={k}>
          <small>{k}</small>
          <strong>{v}</strong>
        </section>
      ))}
    </div>
  );
}
function App() {
  const [data, set] = state<Data>(),
    [page, go] = state(0),
    [sel, pick] = state(0),
    [err, error] = state(""),
    [q, query] = state(""),
    [filters, filter] = state<Record<string, string>>({}),
    [candles, toggle] = state(false),
    [result, report] = state<Result>(),
    [prefs, save] = state(() =>
      JSON.parse(
        localStorage.skinlab || '{"color":"#ff912e","heat":true,"refresh":0}',
      ),
    );
  const color = prefs.color;
  async function load() {
    try {
      const d = await api("data");
      set(d);
      error("");
    } catch (e) {
      error(String(e));
    }
  }
  useEffect(() => {
    load();
    const ws = new WebSocket("ws://" + location.host + "/ws");
    ws.onmessage = () => {
      report(undefined);
      load();
    };
    return () => ws.close();
  }, []);
  useEffect(() => {
    localStorage.skinlab = JSON.stringify(prefs);
    if (prefs.refresh) {
      const id = setInterval(load, prefs.refresh * 1000);
      return () => clearInterval(id);
    }
  }, [prefs]);
  if (!data) return <p>{err || "Loading local archive…"}</p>;
  const all = data.rows,
    r = all[sel] || all[0],
    rows = all.filter((x) => group(x) === group(r)),
    idx = benchmark(rows),
    b = end(r),
    bars = r.bars;
  const latest = idx.at(-1)?.close,
    change =
      latest != null && idx.length > 1
        ? 100 * (latest / idx.at(-2)!.close - 1)
        : null;
  const sorted = [...rows].sort(
    (a, b) => Math.abs(b.change ?? 0) - Math.abs(a.change ?? 0),
  );
  const fields = ["category", "collection", "rarity", "wear"] as const;
  const matches = all.filter(
    (x) =>
      (x.name + " " + x.category).toLowerCase().includes(q.toLowerCase()) &&
      fields.every((k) => !filters[k] || x[k] === filters[k]) &&
      (!filters.max || (x.float_value ?? 2) <= +filters.max),
  );
  function open(x: Row) {
    pick(all.indexOf(x));
    report(undefined);
    go(2);
  }
  const prices = bars.map((x) => x.close),
    min = Math.min(...prices),
    max = Math.max(...prices);
  const volume = sum(bars.map((x) => x.volume));
  const counts = new Map<string, number>();
  for (const x of rows)
    counts.set(
      x.collection || "Unspecified",
      (counts.get(x.collection || "Unspecified") || 0) + 1,
    );
  const basket = idx.length > 1 ? idx.at(-1)!.close - 100 : null;
  return (
    <div style={{ "--accent": color } as React.CSSProperties}>
      <aside>
        <h1>
          <Layers />
          SKIN<span>LAB</span>
        </h1>
        <small>WORKSPACE</small>
        <nav>
          {pages.map((p, i) => {
            const Icon = icons[i];
            return (
              <button
                key={p}
                className={i === page ? "active" : ""}
                onClick={() => go(i)}
              >
                <Icon size={17} />
                {p}
              </button>
            );
          })}
        </nav>
        <footer>
          <small>● LOCAL ARCHIVE</small>
          <p>{data.database} / v1.0</p>
          <a href="https://www.tradingview.com/">Charts by TradingView ↗</a>
        </footer>
      </aside>
      <main>
        <header>
          <div>
            <small>SKINLAB &nbsp; / &nbsp; 0{page + 1}</small>
            <h2>{pages[page]}</h2>
          </div>
          <div className="flex items-center gap-3">
            <mark>
              {data.mode === "synthetic" ? "SYNTHETIC DATA" : "HISTORICAL DATA"}
            </mark>
            <button aria-label="Reload" onClick={load}>
              <RefreshCw size={16} />
            </button>
          </div>
        </header>
        {err && (
          <p role="alert" className="red">
            {err}
          </p>
        )}
        <div className="toolbar">
          <select
            aria-label="Active series"
            value={all.indexOf(r)}
            onChange={(e) => {
              pick(+e.target.value);
              report(undefined);
            }}
          >
            {all.map((x, i) => (
              <option key={i} value={i}>
                {x.category} | {x.name} · {x.group.join(" / ")}
              </option>
            ))}
          </select>
          <small>
            {data.sources.find((s) => s.id === r.group[0])?.name} · {b.time} UTC
            · {Math.floor((Date.now() - Date.parse(r.last)) / 86400000)} days
            old
          </small>
        </div>
        {page === 0 && (
          <>
            <Stats
              values={{
                "Market index": fmt(latest),
                "Last interval": delta(change),
                "Latest volume":
                  sum(rows.map((x) => end(x).volume))?.toLocaleString() ?? "—",
                "Mean volatility": rows.every((x) => x.volatility != null)
                  ? fmt(
                      rows.reduce((a, x) => a + x.volatility!, 0) / rows.length,
                    ) + "%"
                  : "—",
              }}
            />
            <div className="split">
              <section>
                <h3>
                  Skin market index{" "}
                  <small>{rows.length} ITEMS · BASE 100</small>
                </h3>
                <Chart color={color} bars={idx} />
              </section>
              <section>
                <h3>
                  Largest moves <small>LAST INTERVAL</small>
                </h3>
                {sorted.slice(0, 6).map((x) => (
                  <button key={x.id} className="line" onClick={() => open(x)}>
                    <i>{x.category}</i>
                    {x.name}
                    {delta(x.change)}
                  </button>
                ))}
              </section>
            </div>
            {prefs.heat && (
              <section>
                <h3>
                  Market heatmap <small>CHANGE % · SELECT TO INSPECT</small>
                </h3>
                <div className="heat">
                  {rows.map((x) => (
                    <button
                      key={x.id}
                      onClick={() => open(x)}
                      style={{
                        background:
                          x.change == null
                            ? "#24272b"
                            : "rgba(" +
                              (x.change < 0 ? "208,65,70" : "20,170,122") +
                              "," +
                              Math.min(0.6, 0.12 + Math.abs(x.change) * 0.05) +
                              ")",
                      }}
                    >
                      <small>{x.category}</small>
                      {x.name}
                      {delta(x.change)}
                    </button>
                  ))}
                </div>
              </section>
            )}
            <section>
              <h3>
                Historical anomalies{" "}
                <small>BEYOND 2σ · PRIOR 20 INTERVALS</small>
              </h3>
              {rows
                .flatMap((x) => x.anomalies.map((a) => ({ ...a, x })))
                .sort((a, b) => b.time.localeCompare(a.time))
                .slice(0, 5)
                .map(({ time, move, x }) => (
                  <button
                    className="line"
                    key={x.id + time}
                    onClick={() => open(x)}
                  >
                    {time} · {x.name}
                    {delta(move)}
                  </button>
                ))}
              {!rows.some((x) => x.anomalies.length) && (
                <p>No qualifying observations</p>
              )}
            </section>
            <button onClick={() => go(5)}>
              Intelligence feed · Awaiting reports <ArrowUpRight size={14} />
            </button>
          </>
        )}
        {page === 1 && (
          <section>
            <h3>
              Archive <small>{matches.length} SERIES</small>
            </h3>
            <div className="toolbar">
              <input
                placeholder="Search skins"
                value={q}
                onChange={(e) => query(e.target.value)}
              />
              {fields.map((k) => (
                <select
                  key={k}
                  aria-label={k}
                  value={filters[k] || ""}
                  onChange={(e) => filter({ ...filters, [k]: e.target.value })}
                >
                  <option value="">All {k}</option>
                  {[...new Set(all.map((x) => x[k]))]
                    .filter(Boolean)
                    .map((x) => (
                      <option key={x}>{x}</option>
                    ))}
                </select>
              ))}
              <input
                placeholder="Max float"
                type="number"
                min="0"
                max="1"
                step=".01"
                value={filters.max || ""}
                onChange={(e) => filter({ ...filters, max: e.target.value })}
              />
            </div>
            <div className="overflow-auto">
              <table>
                <thead>
                  <tr>
                    {[
                      "Skin",
                      "Collection",
                      "Wear",
                      "Close USD",
                      "Volume",
                      "Change",
                      "Source / venue / type",
                    ].map((x) => (
                      <th key={x}>{x}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {matches.map((x, i) => (
                    <tr key={i}>
                      <td>
                        <button onClick={() => open(x)}>
                          {x.category} | {x.name}
                        </button>
                      </td>
                      <td>{x.collection || "—"}</td>
                      <td>
                        {x.wear || "—"} · {x.float_value ?? "—"}
                      </td>
                      <td>{fmt(end(x).close)}</td>
                      <td>{end(x).volume ?? "—"}</td>
                      <td>{delta(x.change)}</td>
                      <td>{x.group.join(" / ")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}
        {page === 2 && (
          <>
            <Stats
              values={{
                "Close USD": fmt(b.close),
                "Low / High": fmt(min) + " / " + fmt(max),
                "RSI 14": fmt(b.rsi),
                "Volatility %": fmt(r.volatility),
              }}
            />
            <section>
              <h3>
                {r.name}
                <button onClick={() => toggle(!candles)}>
                  {candles ? "Line" : "Candles + SMA20 + bands"}
                </button>
              </h3>
              <Chart bars={bars} color={color} candle={candles} />
            </section>
            <div className="split">
              <section>
                <h3>
                  Volume <small>TOTAL {volume ?? "—"}</small>
                </h3>
                <Chart bars={bars} metric="volume" height={170} color={color} />
              </section>
              <section>
                <h3>RSI · 14 intervals</h3>
                <Chart bars={bars} metric="rsi" height={170} color={color} />
              </section>
            </div>
            <section>
              <h3>Close distribution</h3>
              {Array.from({ length: min === max ? 1 : 8 }, (_, i) => {
                const n = prices.filter(
                  (p) =>
                    Math.min(
                      7,
                      Math.floor((8 * (p - min)) / (max - min || 1)),
                    ) === i,
                ).length;
                return (
                  <p key={i}>
                    {fmt(min + (i * (max - min)) / 8)}{" "}
                    <progress value={n} max={bars.length} /> {n}
                  </p>
                );
              })}
            </section>
          </>
        )}
        {page === 3 && (
          <>
            <section>
              <h3>
                Collection concentration <small>SHARE OF ITEMS</small>
              </h3>
              {[...counts].map(([k, v]) => (
                <p key={k}>
                  {k} <progress value={v} max={rows.length} />{" "}
                  {fmt((v * 100) / rows.length)}%
                </p>
              ))}
            </section>
            <section>
              <h3>Market history · equal weight</h3>
              <Chart color={color} bars={idx} />
              <p>
                Supply, player counts, events, sentiment and macro series are
                unavailable in exchange v1.0.
              </p>
            </section>
          </>
        )}
        {page === 4 && (
          <section>
            <h3>
              Historical paper portfolio <mark>SIMULATION ONLY</mark>
            </h3>
            <form
              className="toolbar"
              onChange={() => report(undefined)}
              onSubmit={async (e) => {
                e.preventDefault();
                const f = new FormData(e.currentTarget);
                try {
                  report(
                    await api(
                      "run",
                      JSON.stringify({
                        item: r.id,
                        group: r.group,
                        ...Object.fromEntries(f),
                      }),
                    ),
                  );
                  error("");
                } catch (e) {
                  error(String(e));
                }
              }}
            >
              <label>
                Strategy
                <select name="strategy">
                  <option value="trend">Above SMA20</option>
                  <option value="hold">Buy & hold</option>
                </select>
              </label>
              {["capital", "fee", "delay"].map((k, i) => (
                <label key={k}>
                  {["Capital USD", "Fee % per side", "Delay in bars"][i]}
                  <input
                    name={k}
                    type="number"
                    required
                    min={[0.01, 0, 1][i]}
                    max={[1e9, 99.99, 1000][i]}
                    step={i === 2 ? 1 : 0.01}
                    defaultValue={[1000, 1, 1][i]}
                  />
                </label>
              ))}
              <button className="primary">Run simulation</button>
            </form>
            <p>
              Whole units at delayed closing prices. Open positions marked at
              final close. Market comparison uses common dates.
            </p>
            {result && (
              <>
                <Stats
                  values={{
                    "P&L USD": (
                      <>
                        {" "}
                        {fmt(result.pnl)} {delta(result.percent)}
                      </>
                    ),
                    "Drawdown %": fmt(result.drawdown),
                    "Wins / losses": result.wins + " / " + result.losses,
                    "Market return": delta(basket),
                  }}
                />
                <Chart bars={result.curve} color={color} />
                <h3>{result.orders.length} simulated fills</h3>
                {result.orders.map((o) => (
                  <p key={o.time}>
                    {o.time} · {o.side} {o.units} @ USD {fmt(o.price)}
                  </p>
                ))}
              </>
            )}
          </section>
        )}
        {page === 5 && (
          <section>
            <h3>
              Grok research <mark>OFFLINE</mark>
            </h3>
            {[
              "Research reports",
              "Community sentiment",
              "Valve announcements",
              "Supply changes",
              "Data reliability",
              "Economic events",
            ].map((k) => (
              <p key={k}>{k} · Awaiting integration</p>
            ))}
          </section>
        )}
        {page === 6 && (
          <>
            <section>
              <h3>
                Data exchange <small>{data.database} · DATABASE_URL</small>
              </h3>
              <p>Import replaces the active archive. Export a backup first.</p>
              <div className="toolbar">
                <input
                  type="file"
                  accept=".json"
                  onChange={async (e) => {
                    const file = e.target.files?.[0];
                    e.target.value = "";
                    if (file && confirm("Replace active archive?"))
                      try {
                        await api("import", await file.text());
                        pick(0);
                        report(undefined);
                        await load();
                      } catch (e) {
                        error(String(e));
                      }
                  }}
                />
                <a href="/api/export" download="research_data.json">
                  Export JSON ↓
                </a>
              </div>
            </section>
            <section>
              <h3>Workspace</h3>
              <div className="toolbar">
                <label>
                  Accent
                  <input
                    type="color"
                    value={color}
                    onChange={(e) => save({ ...prefs, color: e.target.value })}
                  />
                </label>
                <label>
                  Heatmap
                  <input
                    type="checkbox"
                    checked={prefs.heat}
                    onChange={() => save({ ...prefs, heat: !prefs.heat })}
                  />
                </label>
                <label>
                  Local refresh
                  <select
                    value={prefs.refresh}
                    onChange={(e) =>
                      save({ ...prefs, refresh: +e.target.value })
                    }
                  >
                    <option value="0">Manual</option>
                    <option value="60">1 minute</option>
                    <option value="300">5 minutes</option>
                  </select>
                </label>
              </div>
            </section>
            <section>
              <h3>Import log</h3>
              {data.logs.map((l, i) => (
                <p key={i}>
                  {l.action} · {l.items} items · generated {l.generated}
                </p>
              ))}
            </section>
          </>
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
