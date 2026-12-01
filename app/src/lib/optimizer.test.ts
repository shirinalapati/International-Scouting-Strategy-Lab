import { describe, expect, it } from "vitest";
import cases from "./__fixtures__/optimizer_cases.json";
import {
  type Market,
  monteCarlo,
  optimize,
  optimizeFast,
  proportional,
  sensitivity,
  strategies,
  totalValue,
  STRATEGY_NAMES,
} from "./optimizer";

type Case = {
  markets: Market[];
  budget: number;
  r: number;
  beta: number;
  optimize: number[];
  optimize_fast: number[];
  strategies: Record<string, number[]>;
  values: Record<string, number>;
};

const spent = (ms: Market[], d: number[]) => d.reduce((s, x, i) => s + x * ms[i].cost, 0);

describe("browser optimizer matches the Python reference implementation", () => {
  (cases as Case[]).forEach((c, idx) => {
    it(`case ${idx}: exact solver, fast solver and rule-based strategies agree`, () => {
      const exact = optimize(c.markets, c.budget, c.r, c.beta);
      expect(totalValue(c.markets, exact.days, c.r, c.beta)).toBeCloseTo(c.values["Optimized Scenario"], 6);
      expect(optimizeFast(c.markets, c.budget, c.r, c.beta).days).toEqual(c.optimize_fast);
      const st = strategies(c.markets, c.budget, c.r, c.beta);
      for (const k of ["Equal Allocation", "Established Market Emphasis", "Exploration Emphasis", "Balanced Strategy"]) {
        expect(st[k as keyof typeof st].days).toEqual(c.strategies[k]);
      }
    });
  });
});

describe("optimizer invariants", () => {
  const ms: Market[] = [
    { name: "A", pool: 400, coverage: "Extensive", uncertainty: "Low", cost: 1, lo: 0, hi: null },
    { name: "B", pool: 300, coverage: "Moderate", uncertainty: "Low", cost: 1.3, lo: 0, hi: null },
    { name: "C", pool: 40, coverage: "Limited", uncertainty: "Medium", cost: 1.1, lo: 2, hi: 15 },
    { name: "D", pool: 15, coverage: "Limited", uncertainty: "High", cost: 2, lo: 0, hi: null },
  ];

  it("never exceeds the budget and respects bounds", () => {
    for (const B of [0, 5, 60, 300, 2000]) {
      const st = strategies(ms, B, 4, 1);
      for (const k of STRATEGY_NAMES) {
        const a = st[k];
        if (!a.feasible) continue;
        expect(spent(ms, a.days)).toBeLessThanOrEqual(B + 1e-9);
        a.days.forEach((d, i) => {
          expect(d).toBeGreaterThanOrEqual(ms[i].lo);
          if (ms[i].hi !== null) expect(d).toBeLessThanOrEqual(ms[i].hi as number);
        });
      }
    }
  });

  it("reports infeasible minimums", () => {
    const tight = ms.map((m) => ({ ...m, lo: 100 }));
    expect(optimize(tight, 50, 4, 1).feasible).toBe(false);
    expect(proportional(tight, [1, 1, 1, 1], 50).feasible).toBe(false);
  });

  it("optimized value is never below a rule-based strategy and never falls as budget grows", () => {
    let prev = -1;
    for (const B of [10, 50, 100, 200, 400]) {
      const st = strategies(ms, B, 4, 1);
      const opt = totalValue(ms, st["Optimized Scenario"].days, 4, 1);
      for (const k of STRATEGY_NAMES) expect(totalValue(ms, st[k].days, 4, 1)).toBeLessThanOrEqual(opt + 1e-9);
      expect(opt).toBeGreaterThanOrEqual(prev - 1e-9);
      prev = opt;
    }
  });

  it("treats identical markets identically", () => {
    const same: Market[] = [0, 1, 2, 3].map((i) => ({ name: `M${i}`, pool: 120, coverage: "Moderate", uncertainty: "Medium", cost: 1.2, lo: 0, hi: null }));
    const d = optimize(same, 241, 4, 1).days;
    expect(Math.max(...d) - Math.min(...d)).toBeLessThanOrEqual(1);
  });

  it("Monte Carlo is reproducible and ordered", () => {
    const a = monteCarlo(ms, 300, 4, 1, 120, 7);
    const b = monteCarlo(ms, 300, 4, 1, 120, 7);
    expect(a).toEqual(b);
    a.p10.forEach((v, i) => expect(v).toBeLessThanOrEqual(a.p90[i]));
    expect(["Stable", "Moderately sensitive", "Highly sensitive"]).toContain(a.label);
  });

  it("sensitivity rows are sorted and non-negative", () => {
    const rows = sensitivity(ms, 300, 4, 1);
    expect(rows.length).toBeGreaterThan(0);
    rows.forEach((r, i) => {
      expect(r.daysMoved).toBeGreaterThanOrEqual(0);
      if (i > 0) expect(r.daysMoved).toBeLessThanOrEqual(rows[i - 1].daysMoved);
    });
    // The overall pool size is always tested, matching the Python reference.
    const global = rows.filter((r) => r.market === "All markets").map((r) => r.change);
    expect(global).toEqual(expect.arrayContaining(["all prospect pools half as large", "all prospect pools twice as large"]));
  });

  it("Monte Carlo spread grows when pools are uncertain overall", () => {
    // With the common pool-scale factor, allocations vary even if every market is labeled low-uncertainty.
    const calm = ms.map((m) => ({ ...m, uncertainty: "Low" as const }));
    const r = monteCarlo(calm, 300, 4, 1, 200, 11);
    const spread = r.p90.reduce((s, v, i) => s + (v - r.p10[i]), 0);
    expect(spread).toBeGreaterThan(0);
  });

  it("handles extreme inputs", () => {
    const ext: Market[] = [
      { name: "tiny", pool: 1, coverage: "Extensive", uncertainty: "Low", cost: 0.05, lo: 0, hi: null },
      { name: "huge", pool: 5000, coverage: "Limited", uncertainty: "High", cost: 5, lo: 0, hi: null },
    ];
    for (const B of [0, 1, 1000]) {
      const a = optimizeFast(ext, B, 10, 2);
      expect(a.feasible).toBe(true);
      expect(spent(ext, a.days)).toBeLessThanOrEqual(B + 1e-9);
    }
  });
});
