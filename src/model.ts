export type Bar = {
  time: string;
  close: number;
  open: number;
  high: number;
  low: number;
  sma: number | null;
  upper: number | null;
  lower: number | null;
  rsi: number | null;
  volume: number | null;
};
export type Row = {
  anomalies: { time: string; move: number }[];
  id: string;
  name: string;
  category: string;
  collection?: string;
  wear?: string;
  rarity?: string;
  float_value?: number;
  group: string[];
  bars: Bar[];
  change: number | null;
  volatility: number | null;
  last: string;
};
export function benchmark(rows: Row[]) {
  const days = new Map<string, number[]>();
  for (const r of rows)
    for (const b of r.bars) {
      if (!days.has(b.time)) days.set(b.time, []);
      days.get(b.time)!.push(b.close);
    }
  const shared = [...days]
    .filter(([, v]) => v.length === rows.length)
    .sort(([a], [b]) => a.localeCompare(b));
  return shared.map(([time, v]) => ({
    time,
    close: (v.reduce((a, p, i) => a + p / shared[0][1][i], 0) * 100) / v.length,
  }));
}
export function sum(values: (number | null)[]) {
  return values.length && !values.includes(null)
    ? (values as number[]).reduce((a, b) => a + b, 0)
    : null;
}
