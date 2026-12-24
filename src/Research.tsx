import { useEffect, useState } from "react";

type Quote = {
  usd: number | null;
  volume: number | null;
  source: string;
  observed: string;
  retrieved: string;
};
type Snapshot = {
  generated: string;
  disclaimer: string;
  skins: { id: string; name: string; prices: Record<string, Quote> }[];
  gaps: string[];
};
const money = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 3,
});
function QuoteCell({
  value,
  sales = false,
}: {
  value?: Quote;
  sales?: boolean;
}) {
  return (
    <td>
      <span className={sales ? "median" : ""}>
        {value?.usd == null ? "—" : money.format(value.usd)}
      </span>
      {sales && (
        <small>
          {value?.volume == null
            ? "Count unavailable"
            : value.volume.toLocaleString("en-US") + " sales"}
        </small>
      )}
      {value && (
        <small>{value.observed.replace("T", " ").replace("Z", " UTC")}</small>
      )}
    </td>
  );
}
export default function Research() {
  const [snapshot, setSnapshot] = useState<Snapshot>();
  const [range, setRange] = useState("7d");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [label, setLabel] = useState("");
  async function load(file?: File) {
    setBusy(true);
    setError("");
    try {
      if (file && file.size > 8 * 1024 * 1024)
        throw Error("Maximum file size is 8 MiB");
      const res = await fetch(
        "/api/research",
        file
          ? {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: file,
            }
          : { cache: "no-store" },
      );
      const data = await res.json();
      if (!res.ok) throw Error(data.detail);
      setSnapshot(data);
      setLabel(file ? "Preview · " + file.name : "Local research_data.json");
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    void load();
  }, []);
  const age = snapshot
    ? Math.floor((Date.now() - Date.parse(snapshot.generated)) / 3600000)
    : 0;
  return (
    <>
      <section className="research">
        <h3>
          Skin price snapshot <small>USD · PROVISIONAL EXPORT</small>
        </h3>
        <div className="toolbar">
          <button disabled={busy} onClick={() => load()}>
            Reload local snapshot
          </button>
          <label>
            Preview research JSON
            <input
              type="file"
              disabled={busy}
              accept=".json"
              onChange={(e) => {
                const file = e.target.files?.[0];
                e.target.value = "";
                if (file) void load(file);
              }}
            />
          </label>
        </div>
        {busy && <p>Reading snapshot…</p>}
        {error && (
          <p role="alert" className="red">
            {error} {snapshot && "Previous snapshot still displayed."}
          </p>
        )}
        {snapshot && (
          <>
            <p>
              {label} · {snapshot.generated} ·{" "}
              {age < 0
                ? "Future timestamp — verify clock"
                : age >= 24
                  ? Math.floor(age / 24) + " days old"
                  : age + " hours old"}
            </p>
            <div className="toolbar" aria-label="Sales window">
              {["24h", "7d", "30d", "90d"].map((w) => (
                <button
                  key={w}
                  aria-pressed={w === range}
                  className={w === range ? "active" : ""}
                  onClick={() => setRange(w)}
                >
                  {w}
                </button>
              ))}
            </div>
            <p>
              The sales median covers one wear variant. Windows
              overlap. The other columns show separately reported listing and
              wallet values.
            </p>
            <div className="overflow-auto">
              <table>
                <thead>
                  <tr>
                    <th>Skin · {snapshot.skins.length}</th>
                    <th>Skinport · {range} median sale</th>
                    <th>Skinport · median ask</th>
                    <th>Waxpeer · reported minimum</th>
                    <th>Wallet · via Waxpeer</th>
                  </tr>
                </thead>
                <tbody>
                  {snapshot.skins.map(({ id, name, prices }) => (
                    <tr key={id}>
                      <td>{name}</td>
                      <QuoteCell value={prices[range]} sales />
                      <QuoteCell value={prices.ask} />
                      <QuoteCell value={prices.minimum} />
                      <QuoteCell value={prices.wallet} />
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!snapshot.skins.length && <p>No skin records in this file.</p>}
            <p>
              Sale timestamps show when the totals were collected. Dashes mean
              unavailable. Individual floats, patterns and stickers can affect
              prices.
            </p>
            <details>
              <summary>Data gaps ({snapshot.gaps.length})</summary>
              {snapshot.gaps.map((topic, i) => (
                <p key={i}>{topic}</p>
              ))}
            </details>
            <p>{snapshot.disclaimer}</p>
          </>
        )}
      </section>
    </>
  );
}
