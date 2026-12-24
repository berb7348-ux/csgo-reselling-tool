import { test, expect } from "vitest";
import { benchmark, sum, type Row } from "./model";
test("missing volume is not zero", () => {
  expect(sum([1, null])).toBeNull();
  expect(sum([0, 2])).toBe(2);
});
test("common dates and equal weight", () => {
  const rows = [
    {
      bars: [
        { time: "a", close: 1 },
        { time: "b", close: 10 },
        { time: "c", close: 20 },
      ],
    },
    {
      bars: [
        { time: "b", close: 100 },
        { time: "c", close: 50 },
      ],
    },
  ] as Row[];
  expect(benchmark(rows)).toEqual([
    { time: "b", close: 100 },
    { time: "c", close: 125 },
  ]);
});
