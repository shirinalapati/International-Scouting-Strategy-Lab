/**
 * Scouting resource allocation — browser implementation of research/optimization/allocator.py.
 *
 * All inputs are assumptions the user can change. Default pool sizes and uncertainty levels are
 * derived from public signing records (where clubs have signed players, not where talent is); all
 * other defaults are hypothetical. The objective counts unseen prospects that get evaluated
 * (weighted by a learning value), not talent yield, price or signability. For market m:
 *   U_m(x) = v_m · N_m · (1 − f_m) · (1 − exp(−r·x / N_m)),   v_m = 1 + β·u_m
 * N_m = assumed prospect pool, f_m = share already covered, u_m = uncertainty (0, 0.5, 1),
 * r = prospects evaluated per scout-day, β = weight on learning about less-understood markets.
 * Maximize Σ U_m(x_m) subject to Σ c_m·x_m ≤ B and L_m ≤ x_m ≤ H_m (integer scout-days).
 *
 * The displayed allocation is the exact integer optimum (dynamic programming over 0.05-day budget
 * units). Monte Carlo and sensitivity use a fast greedy + exchange solver. Outputs are modeled
 * "information value" units — never WAR, revenue or probabilities of finding an MLB player.
 */

import { mulberry32, normal } from "./rng";

export type Coverage = "Limited" | "Moderate" | "Extensive";
export type Uncertainty = "Low" | "Medium" | "High";

export interface Market {
  name: string;
  pool: number;
  coverage: Coverage;
  uncertainty: Uncertainty;
  cost: number;
  lo: number;
  hi: number | null;
}

export interface Allocation {
  days: number[];
  spent: number;
  unallocated: number;
  feasible: boolean;
  message: string;
}

export const COVERAGE_LEVELS: Record<Coverage, number> = { Limited: 0.2, Moderate: 0.5, Extensive: 0.8 };
export const UNCERTAINTY_LEVELS: Record<Uncertainty, number> = { Low: 0, Medium: 0.5, High: 1 };
export const UNCERTAINTY_SIGMA: Record<Uncertainty, number> = { Low: 0.15, Medium: 0.35, High: 0.6 };
export const UNITS_PER_DAY = 20;
export const POOL_SCALE_SIGMA = 0.5;
export const STRATEGY_NAMES = [
  "Optimized Scenario",
  "Balanced Strategy",
  "Exploration Emphasis",
  "Established Market Emphasis",
  "Equal Allocation",
] as const;
export type StrategyName = (typeof STRATEGY_NAMES)[number];

const units = (v: number) => Math.round(v * UNITS_PER_DAY);

/** Guard user input: costs on the 0.05 grid and at least 0.05, bounds non-negative with hi >= lo. */
export function sanitize(ms: Market[]): Market[] {
  return ms.map((m) => {
    const lo = Math.max(0, Math.floor(m.lo || 0));
    const hi = m.hi === null || m.hi === undefined || Number.isNaN(m.hi) ? null : Math.max(lo, Math.floor(m.hi));
    const cost = Math.max(0.05, Math.round((m.cost || 1) * UNITS_PER_DAY) / UNITS_PER_DAY);
    return { ...m, lo, hi, cost, pool: Math.max(m.pool || 0, 0) };
  });
}

export function marketValue(m: Market, x: number, r: number, beta: number): number {
  if (m.pool <= 0) return 0;
  const v = 1 + beta * UNCERTAINTY_LEVELS[m.uncertainty];
  return v * m.pool * (1 - COVERAGE_LEVELS[m.coverage]) * (1 - Math.exp((-r * x) / m.pool));
}

export function totalValue(ms: Market[], x: number[], r: number, beta: number): number {
  let s = 0;
  for (let i = 0; i < ms.length; i++) s += marketValue(ms[i], x[i], r, beta);
  return s;
}

function marginal(m: Market, x: number, r: number, beta: number): number {
  return marketValue(m, x + 1, r, beta) - marketValue(m, x, r, beta);
}

function infeasible(ms: Market[], cap: number, loSpend: number): Allocation {
  return {
    days: ms.map((m) => m.lo),
    spent: loSpend / UNITS_PER_DAY,
    unallocated: (cap - loSpend) / UNITS_PER_DAY,
    feasible: false,
    message: "Minimum allocations exceed the available budget.",
  };
}

/** Exact optimum by dynamic programming over integer budget units. */
export function exactDP(ms: Market[], budget: number, r: number, beta: number): { days: number[]; value: number } {
  const cap = units(budget);
  const NEG = -1e18;
  let best = new Float64Array(cap + 1).fill(NEG);
  best[0] = 0;
  const choices: Int32Array[] = [];
  for (const m of ms) {
    const c = units(m.cost);
    const fit = Math.floor(cap / c);
    const xmax = Math.min(m.hi ?? fit, fit);
    const vals = new Float64Array(xmax + 1);
    for (let x = 0; x <= xmax; x++) vals[x] = marketValue(m, x, r, beta);
    const next = new Float64Array(cap + 1).fill(NEG);
    const arg = new Int32Array(cap + 1);
    for (let x = m.lo; x <= xmax; x++) {
      const shift = x * c;
      const vx = vals[x];
      for (let b = shift; b <= cap; b++) {
        const cand = best[b - shift] + vx;
        if (cand > next[b]) {
          next[b] = cand;
          arg[b] = x;
        }
      }
    }
    best = next;
    choices.push(arg);
  }
  let b = 0;
  for (let i = 1; i <= cap; i++) if (best[i] > best[b]) b = i;
  const value = best[b];
  const days = new Array(ms.length).fill(0);
  for (let i = ms.length - 1; i >= 0; i--) {
    const x = choices[i][b];
    days[i] = x;
    b -= x * units(ms[i].cost);
  }
  return { days, value };
}

export function optimize(ms: Market[], budget: number, r: number, beta: number): Allocation {
  const cost = ms.map((m) => units(m.cost));
  const cap = units(budget);
  const loSpend = ms.reduce((s, m, i) => s + cost[i] * m.lo, 0);
  if (loSpend > cap) return infeasible(ms, cap, loSpend);
  const { days } = exactDP(ms, budget, r, beta);
  const spent = days.reduce((s, d, i) => s + d * cost[i], 0);
  return { days, spent: spent / UNITS_PER_DAY, unallocated: (cap - spent) / UNITS_PER_DAY, feasible: true, message: "" };
}

function greedyFill(ms: Market[], cost: number[], x0: number[], spent0: number, cap: number, r: number, beta: number): [number[], number] {
  const x = x0.slice();
  let spent = spent0;
  for (;;) {
    let best = -1;
    let bestRatio = 0;
    for (let i = 0; i < ms.length; i++) {
      const m = ms[i];
      if (m.hi !== null && x[i] >= m.hi) continue;
      if (spent + cost[i] > cap) continue;
      const ratio = marginal(m, x[i], r, beta) / m.cost;
      if (ratio > bestRatio + 1e-15) {
        best = i;
        bestRatio = ratio;
      }
    }
    if (best < 0) return [x, spent];
    x[best] += 1;
    spent += cost[best];
  }
}

function exchangePolish(ms: Market[], cost: number[], x0: number[], spent0: number, cap: number, r: number, beta: number): [number[], number] {
  let x = x0.slice();
  let spent = spent0;
  for (let round = 0; round < 500; round++) {
    const baseVal = totalValue(ms, x, r, beta);
    let bestGain = 1e-12;
    let bestState: [number[], number] | null = null;
    for (let i = 0; i < ms.length; i++) {
      for (const out of [1, 2]) {
        if (x[i] - out < ms[i].lo) continue;
        for (let j = 0; j < ms.length; j++) {
          if (i === j) continue;
          const free = cap - spent + out * cost[i];
          const kmax = Math.min(4, Math.floor(free / cost[j]));
          for (let k = 1; k <= kmax; k++) {
            const mj = ms[j];
            if (mj.hi !== null && x[j] + k > mj.hi) break;
            const y = x.slice();
            y[i] -= out;
            y[j] += k;
            const s0 = spent - out * cost[i] + k * cost[j];
            const [y2, s2] = greedyFill(ms, cost, y, s0, cap, r, beta);
            const gain = totalValue(ms, y2, r, beta) - baseVal;
            if (gain > bestGain) {
              bestGain = gain;
              bestState = [y2, s2];
            }
          }
        }
      }
    }
    if (!bestState) break;
    [x, spent] = bestState;
  }
  return [x, spent];
}

/** Fast near-optimal solver used inside Monte Carlo and sensitivity loops. */
export function optimizeFast(ms: Market[], budget: number, r: number, beta: number): Allocation {
  const cost = ms.map((m) => units(m.cost));
  const cap = units(budget);
  const x0 = ms.map((m) => m.lo);
  const loSpend = ms.reduce((s, m, i) => s + cost[i] * m.lo, 0);
  if (loSpend > cap) return infeasible(ms, cap, loSpend);
  let [x, spent] = greedyFill(ms, cost, x0, loSpend, cap, r, beta);
  [x, spent] = exchangePolish(ms, cost, x, spent, cap, r, beta);
  return { days: x, spent: spent / UNITS_PER_DAY, unallocated: (cap - spent) / UNITS_PER_DAY, feasible: true, message: "" };
}

/** Spend the budget in proportion to weights (scout-days), respecting bounds and costs. */
export function proportional(ms: Market[], weights: number[], budget: number): Allocation {
  const n = ms.length;
  const lo = ms.map((m) => m.lo);
  const hi = ms.map((m) => (m.hi === null ? 1e9 : m.hi));
  const c = ms.map((m) => units(m.cost) / UNITS_PER_DAY);
  let w = weights.map((v) => Math.max(v, 0));
  const loSpend = lo.reduce((s, v, i) => s + c[i] * v, 0);
  if (loSpend > budget + 1e-9) {
    return { days: lo.slice(), spent: loSpend, unallocated: budget - loSpend, feasible: false, message: "Minimum allocations exceed the available budget." };
  }
  if (w.reduce((a, b) => a + b, 0) === 0) w = new Array(n).fill(1);
  const clip = (v: number, i: number) => Math.min(Math.max(v, lo[i]), hi[i]);
  const spend = (s: number) => w.reduce((acc, wi, i) => acc + c[i] * clip(s * wi, i), 0);
  let sLo = 0;
  let sHi = 1;
  while (spend(sHi) < budget && sHi < 1e12) sHi *= 2;
  for (let it = 0; it < 100; it++) {
    const mid = (sLo + sHi) / 2;
    if (spend(mid) <= budget) sLo = mid;
    else sHi = mid;
  }
  const cont = w.map((wi, i) => clip(sLo * wi, i));
  const days = cont.map((v) => Math.floor(v));
  let left = budget - days.reduce((s, d, i) => s + c[i] * d, 0);
  const rem = cont.map((v, i) => v - days[i]);
  const order = rem.map((_, i) => i).sort((a, b) => -rem[a] - -rem[b] || a - b);
  for (const i of order) {
    if (days[i] < hi[i] && c[i] <= left + 1e-9) {
      days[i] += 1;
      left -= c[i];
    }
  }
  return { days, spent: days.reduce((s, d, i) => s + c[i] * d, 0), unallocated: left, feasible: true, message: "" };
}

export function strategies(raw: Market[], budget: number, r: number, beta: number): Record<StrategyName, Allocation> {
  const ms = sanitize(raw);
  const f = (m: Market) => COVERAGE_LEVELS[m.coverage];
  const u = (m: Market) => UNCERTAINTY_LEVELS[m.uncertainty];
  const eq = proportional(ms, ms.map(() => 1), budget);
  const est = proportional(ms, ms.map((m) => m.pool * f(m)), budget);
  const expl = proportional(ms, ms.map((m) => m.pool * (1 - f(m)) * (0.5 + u(m))), budget);
  const bal = proportional(ms, est.days.map((d, i) => (d + expl.days[i]) / 2), budget);
  return {
    "Equal Allocation": eq,
    "Established Market Emphasis": est,
    "Exploration Emphasis": expl,
    "Balanced Strategy": bal,
    "Optimized Scenario": optimize(ms, budget, r, beta),
  };
}

const COV_ORDER: Coverage[] = ["Limited", "Moderate", "Extensive"];
const UNC_ORDER: Uncertainty[] = ["Low", "Medium", "High"];

function perturb(ms: Market[], rand: () => number): Market[] {
  return ms.map((m) => {
    const pool = m.pool * Math.exp(normal(rand) * UNCERTAINTY_SIGMA[m.uncertainty]);
    const p = rand();
    const shift = p < 0.15 ? -1 : p < 0.85 ? 0 : 1;
    const idx = Math.min(Math.max(COV_ORDER.indexOf(m.coverage) + shift, 0), 2);
    const cost = Math.max(0.05, Math.round(m.cost * Math.exp(normal(rand) * 0.1) * UNITS_PER_DAY) / UNITS_PER_DAY);
    return { ...m, pool, coverage: COV_ORDER[idx], cost };
  });
}

export interface MonteCarloResult {
  draws: number;
  p10: number[];
  p50: number[];
  p90: number[];
  shareAboveEqual: number[];
  medianReallocation: number;
  label: "Stable" | "Moderately sensitive" | "Highly sensitive";
  meanRegret: Record<StrategyName, number>;
}

function quantile(sorted: number[], q: number): number {
  const pos = (sorted.length - 1) * q;
  const lo = Math.floor(pos);
  const hi = Math.ceil(pos);
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
}

export function monteCarlo(raw: Market[], budget: number, r: number, beta: number, draws = 300, seed = 20261130): MonteCarloResult {
  const ms = sanitize(raw);
  const rand = mulberry32(seed);
  const base = strategies(ms, budget, r, beta);
  const baseOpt = base["Optimized Scenario"].days;
  const perMarket: number[][] = ms.map(() => []);
  const dists: number[] = [];
  const regrets = Object.fromEntries(STRATEGY_NAMES.map((k) => [k, 0])) as Record<StrategyName, number>;
  for (let d = 0; d < draws; d++) {
    const rr = r * Math.exp(normal(rand) * 0.2);
    // The overall size of the pools relative to scouting capacity is uncertain and strongly affects
    // the answer, so every draw also rescales all pools together (same as the Python reference).
    const common = Math.exp(normal(rand) * POOL_SCALE_SIGMA);
    const pm = perturb(ms, rand).map((m) => ({ ...m, pool: m.pool * common }));
    const best = optimizeFast(pm, budget, rr, beta);
    best.days.forEach((v, i) => perMarket[i].push(v));
    dists.push(best.days.reduce((s, v, i) => s + Math.abs(v - baseOpt[i]), 0) / (2 * Math.max(budget, 1e-9)));
    const bestVal = totalValue(pm, best.days, rr, beta);
    for (const k of STRATEGY_NAMES) {
      const val = totalValue(pm, base[k].days, rr, beta);
      regrets[k] += bestVal > 0 ? (bestVal - val) / bestVal : 0;
    }
  }
  const sortedD = dists.slice().sort((a, b) => a - b);
  const med = quantile(sortedD, 0.5);
  // Under 15% of the budget moving in a typical perturbed scenario = stable; 15-30% = moderately
  // sensitive; over 30% = highly sensitive (same thresholds as the Python reference).
  const label = med < 0.15 ? "Stable" : med < 0.3 ? "Moderately sensitive" : "Highly sensitive";
  const eqDays = base["Equal Allocation"].days;
  const p = (q: number) => perMarket.map((arr) => quantile(arr.slice().sort((a, b) => a - b), q));
  for (const k of STRATEGY_NAMES) regrets[k] /= draws;
  return {
    draws,
    p10: p(0.1),
    p50: p(0.5),
    p90: p(0.9),
    shareAboveEqual: perMarket.map((arr, i) => arr.filter((v) => v > eqDays[i]).length / draws),
    medianReallocation: med,
    label,
    meanRegret: regrets,
  };
}

export interface SensitivityRow {
  market: string;
  change: string;
  daysMoved: number;
  ownChange: number;
}

export function sensitivity(raw: Market[], budget: number, r: number, beta: number): SensitivityRow[] {
  const ms = sanitize(raw);
  const base = optimizeFast(ms, budget, r, beta).days;
  const rows: SensitivityRow[] = [];
  for (const [label, factor] of [
    ["all prospect pools half as large", 0.5],
    ["all prospect pools twice as large", 2],
  ] as const) {
    const nd = optimizeFast(ms.map((m) => ({ ...m, pool: m.pool * factor })), budget, r, beta).days;
    rows.push({ market: "All markets", change: label, daysMoved: Math.floor(nd.reduce((s, v, k) => s + Math.abs(v - base[k]), 0) / 2), ownChange: 0 });
  }
  ms.forEach((m, i) => {
    const variants: [string, Market][] = [
      ["prospect pool 25% smaller", { ...m, pool: m.pool * 0.75 }],
      ["prospect pool 33% larger", { ...m, pool: (m.pool * 4) / 3 }],
    ];
    const ci = COV_ORDER.indexOf(m.coverage);
    if (ci > 0) variants.push([`coverage ${COV_ORDER[ci - 1].toLowerCase()}`, { ...m, coverage: COV_ORDER[ci - 1] }]);
    if (ci < 2) variants.push([`coverage ${COV_ORDER[ci + 1].toLowerCase()}`, { ...m, coverage: COV_ORDER[ci + 1] }]);
    const ui = UNC_ORDER.indexOf(m.uncertainty);
    if (ui > 0) variants.push([`uncertainty ${UNC_ORDER[ui - 1].toLowerCase()}`, { ...m, uncertainty: UNC_ORDER[ui - 1] }]);
    if (ui < 2) variants.push([`uncertainty ${UNC_ORDER[ui + 1].toLowerCase()}`, { ...m, uncertainty: UNC_ORDER[ui + 1] }]);
    for (const [label, mv] of variants) {
      const alt = ms.slice();
      alt[i] = mv;
      const nd = optimizeFast(alt, budget, r, beta).days;
      const moved = Math.floor(nd.reduce((s, v, k) => s + Math.abs(v - base[k]), 0) / 2);
      rows.push({ market: m.name, change: label, daysMoved: moved, ownChange: nd[i] - base[i] });
    }
  });
  return rows.sort((a, b) => b.daysMoved - a.daysMoved);
}

/** Plain-language reasons for a market's allocation relative to an equal split. */
export function explainMarket(ms: Market[], i: number, days: number[], eqDays: number[], r: number, beta: number): string {
  const m = ms[i];
  const unseen = 1 - COVERAGE_LEVELS[m.coverage];
  const medianPool = ms.map((x) => x.pool).sort((a, b) => a - b)[Math.floor(ms.length / 2)];
  const diff = days[i] - eqDays[i];
  const reasons: string[] = [];
  if (diff >= 0) {
    if (unseen >= 0.5) reasons.push(`${Math.round(unseen * 100)}% of its assumed prospect pool is not yet covered`);
    if (m.pool >= medianPool * 2) reasons.push("its assumed pool is large, so extra evaluations keep finding new players");
    if (m.uncertainty !== "Low" && beta > 0) reasons.push("it is less understood, so each evaluation also adds learning about the market");
    if (m.cost <= 1) reasons.push("scout-days there are relatively inexpensive");
  } else {
    if (unseen < 0.5) reasons.push(`the organization is assumed to cover ${Math.round((1 - unseen) * 100)}% of its pool already`);
    if (m.pool <= medianPool) reasons.push("its assumed pool is small, so additional evaluations stop finding new players quickly");
    if (m.cost > 1.25) reasons.push("each scout-day there costs more");
    if (m.uncertainty === "Low") reasons.push("its public record is relatively well understood");
  }
  const why = reasons.slice(0, 2).join(" and ") || "its modeled marginal value per scout-day is close to the other markets'";
  const verb = diff > 0 ? `${diff} more than an equal split` : diff < 0 ? `${-diff} fewer than an equal split` : "the same as an equal split";
  void r;
  return `${m.name} receives ${days[i]} scout-days (${verb}) because ${why}.`;
}
