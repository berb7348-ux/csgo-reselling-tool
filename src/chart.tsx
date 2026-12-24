import React, { useEffect, useRef } from "react";
import {
  createChart,
  AreaSeries,
  CandlestickSeries,
  LineSeries,
  HistogramSeries,
  ColorType,
} from "lightweight-charts";
import type { Bar } from "./model";
type Point = Pick<Bar, "time" | "close"> & Partial<Bar>;
export default function Chart({
  bars,
  candle = false,
  color,
  height = 310,
  metric = "close",
}: {
  bars: Point[];
  candle?: boolean;
  color: string;
  height?: number;
  metric?: "close" | "volume" | "rsi";
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!bars.length) return;
    const chart = createChart(ref.current!, {
      autoSize: true,
      layout: {
        background: { type: ColorType.Solid, color: "transparent" },
        textColor: "#92999f",
        fontSize: 11,
      },
      grid: { vertLines: { visible: false }, horzLines: { color: "#262a30" } },
      rightPriceScale: { borderVisible: false },
      timeScale: { borderVisible: false },
    });
    if (candle) {
      chart
        .addSeries(CandlestickSeries, {
          upColor: "#42d6a2",
          downColor: "#f06769",
          borderVisible: false,
        })
        .setData(bars as Bar[]);
      for (const key of ["sma", "upper", "lower"] as const)
        chart
          .addSeries(LineSeries, {
            color: key === "sma" ? color : "#7689ad",
            lineWidth: 1,
            lastValueVisible: false,
            priceLineVisible: false,
          })
          .setData(
            bars
              .filter((b) => b[key] != null)
              .map((b) => ({ time: b.time, value: b[key]! })),
          );
    } else {
      const points = bars.map((b) =>
        b[metric] == null
          ? { time: b.time }
          : { time: b.time, value: b[metric]! },
      );
      if (metric === "volume")
        chart.addSeries(HistogramSeries, { color }).setData(points);
      else
        chart
          .addSeries(AreaSeries, {
            lineColor: color,
            topColor: color + "40",
            bottomColor: color + "00",
            lineWidth: 2,
          })
          .setData(points);
    }
    chart.timeScale().fitContent();
    return () => chart.remove();
  }, [bars, candle, color, metric]);
  return bars.length ? (
    <div ref={ref} style={{ height }} />
  ) : (
    <p>No common observation dates</p>
  );
}
