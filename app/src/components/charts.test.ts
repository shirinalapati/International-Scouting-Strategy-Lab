import { describe, expect, it } from "vitest";
import { axisLines, tickLabelShown, twoLines } from "./charts";

describe("chart text layout", () => {
  it("splits a long label into two lines only when one break makes it fit", () => {
    expect(twoLines("Single-A (full-season)", 17)).toEqual(["Single-A", "(full-season)"]);
    expect(twoLines("Supercalifragilistic expialidocious", 10)).toBeNull();
  });

  it("wraps axis titles that are wider than the chart", () => {
    const title = "Share of players reaching the level or higher (95% intervals)";
    expect(axisLines(title, 900)).toEqual([title]);
    const lines = axisLines(title, 320);
    expect(lines).toHaveLength(2);
    lines.forEach((l) => expect(l.length * 6.3).toBeLessThanOrEqual(320));
  });

  it("always labels the first and last tick and drops crowded labels in between", () => {
    const ticks = [0, 2000, 4000, 6000];
    const fmt = (v: number) => v.toLocaleString("en-US");
    expect(ticks.map((_, i) => tickLabelShown(i, ticks, 100, fmt))).toEqual([true, false, false, true]);
    expect(ticks.map((_, i) => tickLabelShown(i, ticks, 600, fmt))).toEqual([true, true, true, true]);
  });
});
