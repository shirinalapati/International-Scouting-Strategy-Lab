import { useMemo, useState } from "react";
import { AllocationChart, HBars, type AllocRow, type BarRow } from "../components/charts";
import { ChartCard, Legend, Loading } from "../components/ui";
import type { PlannerData } from "../lib/data";
import { int, pct } from "../lib/format";
import { useData, useDebounced } from "../lib/hooks";
import {
  COVERAGE_LEVELS,
  explainMarket,
  monteCarlo,
  sensitivity,
  strategies,
  STRATEGY_NAMES,
  totalValue,
  type Coverage,
  type Market,
  type StrategyName,
  type Uncertainty,
} from "../lib/optimizer";

const STRATEGY_TEXT: Record<StrategyName, string> = {
  "Optimized Scenario": "Maximizes modeled information value under your assumptions (exact integer optimum).",
  "Balanced Strategy": "Halfway between the established-market and exploration rules.",
  "Exploration Emphasis": "Proportional to the uncovered part of each pool, weighted toward less-understood markets.",
  "Established Market Emphasis": "Proportional to pool size times existing coverage: invest where you are already strong.",
  "Equal Allocation": "The same number of scout-days in every market.",
};

interface Scenario {
  markets: Market[];
  budget: number;
  r: number;
  beta: number;
}

function defaults(p: PlannerData): Scenario {
  return { markets: p.markets.map((m) => ({ ...m })), budget: p.budget, r: p.r, beta: p.beta };
}

export default function ScoutingPlanner() {
  const { data, error } = useData<PlannerData>("planner");
  if (!data) return <Loading error={error} />;
  return <Planner data={data} />;
}

function Planner({ data }: { data: PlannerData }) {
  const [sc, setSc] = useState<Scenario>(() => defaults(data));
  const [strategy, setStrategy] = useState<StrategyName>("Optimized Scenario");
  // Upper end of the per-market pool sliders; it grows when the total pool is raised so no slider is pinned at its maximum.
  const [marketMax, setMarketMax] = useState(600);
  const quick = useDebounced(sc, 120);
  const slow = useDebounced(sc, 450);

  const result = useMemo(() => {
    const st = strategies(quick.markets, quick.budget, quick.r, quick.beta);
    const optVal = totalValue(quick.markets, st["Optimized Scenario"].days, quick.r, quick.beta);
    const rel = Object.fromEntries(
      STRATEGY_NAMES.map((k) => [k, optVal > 0 ? totalValue(quick.markets, st[k].days, quick.r, quick.beta) / optVal : 0]),
    ) as Record<StrategyName, number>;
    return { st, rel, optVal };
  }, [quick]);
  const robust = useMemo(() => {
    const mc = monteCarlo(slow.markets, slow.budget, slow.r, slow.beta, 300);
    const sens = sensitivity(slow.markets, slow.budget, slow.r, slow.beta).slice(0, 3);
    return { mc, sens, key: slow };
  }, [slow]);
  const stale = robust.key !== quick;

  const setMarket = (i: number, patch: Partial<Market>) =>
    setSc((s) => ({ ...s, markets: s.markets.map((m, j) => (j === i ? { ...m, ...patch } : m)) }));
  const reset = () => {
    setSc(defaults(data));
    setStrategy("Optimized Scenario");
    setMarketMax(600);
  };
  const poolTotal = Math.round(sc.markets.reduce((s, m) => s + m.pool, 0));
  const setPoolTotal = (total: number) => {
    const cur = sc.markets.reduce((acc, m) => acc + m.pool, 0) || 1;
    const markets = sc.markets.map((m) => ({ ...m, pool: Math.max(1, (m.pool * total) / cur) }));
    setSc((s) => ({ ...s, markets }));
    setMarketMax((mx) => Math.max(mx, Math.ceil((Math.max(...markets.map((m) => m.pool)) * 1.25) / 50) * 50));
  };

  const alloc = result.st[strategy];
  const eq = result.st["Equal Allocation"].days;
  const ms = quick.markets;
  const rows: AllocRow[] = ms.map((m, i) => ({
    key: m.name,
    label: m.name,
    days: alloc.days[i],
    equal: eq[i],
    p10: strategy === "Optimized Scenario" && !stale ? robust.mc.p10[i] : undefined,
    p90: strategy === "Optimized Scenario" && !stale ? robust.mc.p90[i] : undefined,
    tooltip: (
      <div>
        <div className="tt-value">{alloc.days[i]} scout-days</div>
        <div className="tt-title">{m.name}</div>
        <div>Equal split: {eq[i]}</div>
        {strategy === "Optimized Scenario" && !stale && (
          <div>
            Across simulations: {Math.round(robust.mc.p10[i])}–{Math.round(robust.mc.p90[i])} (10th–90th percentile)
          </div>
        )}
        <div>Cost per scout-day: {m.cost.toFixed(2)}</div>
      </div>
    ),
    aria: `${m.name}: ${alloc.days[i]} scout-days; equal split ${eq[i]}`,
  }));
  const maxDays = Math.max(...rows.map((r) => Math.max(r.days, r.p90 ?? 0, r.equal)), 10);
  const stratRows: BarRow[] = STRATEGY_NAMES.map((k) => ({
    key: k,
    label: k,
    value: result.rel[k],
    display: pct(result.rel[k]),
    color: k === strategy ? "var(--accent)" : "var(--neutral-mark)",
    tooltip: (
      <div>
        <div className="tt-value">{pct(result.rel[k], 1)} of the optimized value</div>
        <div className="tt-title">{k}</div>
        <div>{STRATEGY_TEXT[k]}</div>
        {!stale && <div>Average shortfall vs. the best plan across simulations: {pct(robust.mc.meanRegret[k], 1)}</div>}
      </div>
    ),
    aria: `${k}: ${pct(result.rel[k], 1)} of optimized modeled value`,
  }));

  const diffs = ms.map((_, i) => alloc.days[i] - eq[i]);
  const order = diffs.map((d, i) => [d, i] as const).sort((a, b) => b[0] - a[0]);
  const explainIdx = [order[0]?.[1], order[1]?.[1], order[order.length - 1]?.[1]].filter((v, k, arr) => v !== undefined && arr.indexOf(v) === k) as number[];
  const top = order[0]?.[1] ?? 0;
  const unseenTop = Math.round((1 - COVERAGE_LEVELS[ms[top].coverage]) * 100);
  const totalDays = alloc.days.reduce((a, b) => a + b, 0);
  const sensText = (s: { market: string; change: string; daysMoved: number }) => {
    const c = s.change;
    const what = s.market === "All markets"
      ? c.replace("all prospect pools", "all prospect pools were")
      : c.startsWith("coverage ")
        ? `${s.market}'s existing coverage were ${c.replace("coverage ", "")}`
        : c.startsWith("uncertainty ")
          ? `${s.market}'s uncertainty were ${c.replace("uncertainty ", "")}`
          : `${s.market}'s prospect pool were ${c.replace("prospect pool ", "")}`;
    return `If ${what}, ${s.daysMoved} scout-day${s.daysMoved === 1 ? "" : "s"} would shift between markets.`;
  };
  const spentUnits = alloc.spent;

  return (
    <>
      <div className="page-head">
        <h2>How could limited scouting time be spread across international markets?</h2>
        <p>Set your own assumptions and compare allocation strategies. The planner shows which assumptions drive the answer.</p>
      </div>
      <div className="hypo-banner" role="note">
        <div>
          <strong>Scenario simulator, not an assessment.</strong> Every input below is an assumption you can change. Default prospect-pool sizes and uncertainty levels are derived from public signing records, which show where clubs have signed players, not where talent is; all other defaults are hypothetical. Results are modeled "information value" (unseen prospects evaluated) for planning conversations, not estimates of any organization's real coverage, of WAR, or of the chance of finding an MLB player.
        </div>
      </div>

      <div className="grid planner">
        <section className="card" aria-labelledby="assump-h">
          <div className="card-head">
            <div>
              <h3 id="assump-h">Scenario assumptions</h3>
              <p className="sub">Defaults describe a hypothetical club with an established Dominican academy and moderate presence in Venezuela and Mexico</p>
            </div>
            <button type="button" className="btn" onClick={reset}>
              Reset to defaults
            </button>
          </div>
          <div className="controls">
            <div className="control-row">
              <label htmlFor="budget">Scouting budget (scout-day units)</label>
              <strong>{int(sc.budget)}</strong>
              <input id="budget" type="range" min={50} max={600} step={10} value={sc.budget} onChange={(e) => setSc((s) => ({ ...s, budget: Number(e.target.value) }))} style={{ gridColumn: "1 / -1" }} />
              <span className="hint">Discretionary evaluation time for one signing period. One unit buys one scout-day where cost is 1.0; a market with cost 1.3 uses 1.3 units per day.</span>
            </div>
            <div className="control-row">
              <label htmlFor="strategy">Strategy</label>
              <span />
              <select id="strategy" value={strategy} onChange={(e) => setStrategy(e.target.value as StrategyName)} style={{ gridColumn: "1 / -1" }}>
                {STRATEGY_NAMES.map((k) => (
                  <option key={k} value={k}>
                    {k}
                  </option>
                ))}
              </select>
              <span className="hint">{STRATEGY_TEXT[strategy]}</span>
            </div>
            <div className="control-row">
              <label htmlFor="beta">Value of learning about less-understood markets</label>
              <strong>{sc.beta === 0 ? "None" : sc.beta < 1 ? "Some" : sc.beta < 1.75 ? "Moderate" : "Strong"}</strong>
              <input id="beta" type="range" min={0} max={2} step={0.25} value={sc.beta} onChange={(e) => setSc((s) => ({ ...s, beta: Number(e.target.value) }))} style={{ gridColumn: "1 / -1" }} />
              <span className="hint">How much extra each evaluation is worth in a market you understand less well</span>
            </div>

            <div className="control-row">
              <label htmlFor="pooltotal">Total prospect pool, all markets (assumed)</label>
              <strong>{int(poolTotal)}</strong>
              <input id="pooltotal" type="range" min={250} max={4000} step={50} value={Math.min(4000, Math.max(250, poolTotal))} onChange={(e) => setPoolTotal(Number(e.target.value))} style={{ gridColumn: "1 / -1" }} />
              <span className="hint">
                Evaluation-worthy prospects per period relative to your scouting capacity. Moving this rescales every market below. Larger pools mean extra days keep finding new players everywhere, which shifts effort toward less-covered markets; this is usually the most influential assumption.
              </span>
            </div>

            <div className="mkt-table" role="group" aria-label="Market assumptions">
              <div className="mkt-row mkt-head">
                <span>Market</span>
                <span>Prospect pool (assumed)</span>
                <span>Existing coverage</span>
                <span>Uncertainty</span>
              </div>
              {sc.markets.map((m, i) => {
                const ctx = data.context.find((c) => c.market === m.name);
                return (
                  <div className="mkt-row" key={m.name}>
                    <span className="name">
                      {m.name}
                      {ctx && <small>{pct(ctx.share_2021_26)} of recent signings</small>}
                    </span>
                    <span className="pool-cell">
                      <input type="range" min={1} max={marketMax} step={1} value={Math.round(m.pool)} aria-label={`${m.name} assumed prospect pool`} onChange={(e) => setMarket(i, { pool: Number(e.target.value) })} />
                      <output>{Math.round(m.pool)}</output>
                    </span>
                    <label className="mini">
                      <span className="mini-label">Existing coverage</span>
                      <select aria-label={`${m.name} existing coverage`} value={m.coverage} onChange={(e) => setMarket(i, { coverage: e.target.value as Coverage })}>
                        <option value="Limited">Limited (20%)</option>
                        <option value="Moderate">Moderate (50%)</option>
                        <option value="Extensive">Extensive (80%)</option>
                      </select>
                    </label>
                    <label className="mini">
                      <span className="mini-label">Uncertainty</span>
                      <select aria-label={`${m.name} uncertainty`} value={m.uncertainty} onChange={(e) => setMarket(i, { uncertainty: e.target.value as Uncertainty })}>
                        <option value="Low">Low</option>
                        <option value="Medium">Medium</option>
                        <option value="High">High</option>
                      </select>
                    </label>
                  </div>
                );
              })}
            </div>
            <p className="muted" style={{ fontSize: 12.5, margin: 0 }}>
              Prospect pool: assumed number of evaluation-worthy prospects per period (default proportional to each market's share of recorded signings, which shows where clubs sign players, not how much talent exists). Existing coverage: share of that pool the club already sees. Uncertainty: default set by how thin the public record is.
            </p>

            <details className="advanced">
              <summary>Advanced settings</summary>
              <div className="control-row" style={{ paddingBottom: 10 }}>
                <label htmlFor="rate">Prospects evaluated per scout-day</label>
                <strong>{sc.r}</strong>
                <input id="rate" type="range" min={1} max={10} step={0.5} value={sc.r} onChange={(e) => setSc((s) => ({ ...s, r: Number(e.target.value) }))} style={{ gridColumn: "1 / -1" }} />
                <span className="hint">Controls how quickly additional evaluations stop finding new players</span>
              </div>
              <div className="adv-grid">
                <span className="mkt-head">Market</span>
                <span className="mkt-head">Cost / day</span>
                <span className="mkt-head">Min days</span>
                <span className="mkt-head">Max days</span>
                {sc.markets.map((m, i) => (
                  <AdvancedRow key={m.name} m={m} i={i} setMarket={setMarket} />
                ))}
              </div>
            </details>
          </div>
        </section>

        <div className="controls" style={{ gap: 16 }}>
          <ChartCard
            title={`${strategy}: scout-days by market`}
            sub={`${int(totalDays)} scout-days, using ${spentUnits.toFixed(spentUnits % 1 ? 1 : 0)} of ${int(quick.budget)} budget units${alloc.unallocated >= 1 ? ` · ${alloc.unallocated.toFixed(1)} units unused (day limits or costs prevent spending them)` : ""}`}
            table={{
              columns: ["Market", "Scout-days", "Equal split", "Difference", ...(strategy === "Optimized Scenario" ? ["10th–90th pct. across simulations"] : [])],
              rows: ms.map((m, i) => [m.name, alloc.days[i], eq[i], (diffs[i] > 0 ? "+" : "") + diffs[i], ...(strategy === "Optimized Scenario" && !stale ? [`${Math.round(robust.mc.p10[i])}–${Math.round(robust.mc.p90[i])}`] : [])]),
              numeric: [1, 2, 3],
            }}
          >
            {!alloc.feasible ? (
              <p className="alert">{alloc.message} Lower the minimum days in Advanced settings or raise the budget.</p>
            ) : (
              <>
                <Legend
                  items={[
                    { label: "Allocated scout-days", color: "var(--accent)" },
                    { label: "Equal split", color: "var(--ink-2)", kind: "line" },
                    ...(strategy === "Optimized Scenario" ? [{ label: "Range across 300 simulated variations", color: "var(--ink)", kind: "line" as const }] : []),
                  ]}
                />
                <AllocationChart rows={rows} max={maxDays} />
                <p style={{ margin: "8px 0 0", fontSize: 13.5 }}>
                  <strong>Takeaway:</strong> under these assumptions the largest addition goes to {ms[top].name} ({alloc.days[top]} scout-days), where {unseenTop}% of the assumed pool is not yet covered. An equal split would capture {pct(result.rel["Equal Allocation"])} of the optimized plan's modeled value.
                </p>
              </>
            )}
          </ChartCard>

          <ChartCard
            title="Strategy comparison"
            sub="Every strategy scored with the same objective: modeled information value, as a share of the optimized plan"
            table={{ columns: ["Strategy", "Share of optimized value", "Description"], rows: STRATEGY_NAMES.map((k) => [k, pct(result.rel[k], 1), STRATEGY_TEXT[k]]), numeric: [1] }}
          >
            <HBars rows={stratRows} tickFormat={(v) => pct(v)} max={1} labelWidth={Math.min(200, 190)} />
          </ChartCard>

          <section className="card" aria-labelledby="drivers-h" style={{ opacity: stale ? 0.6 : 1 }}>
            <div className="card-head">
              <div>
                <h3 id="drivers-h">What drives the allocation</h3>
                <p className="sub">Plain-language reasons, robustness and the assumptions that matter most</p>
              </div>
              <span className="robust" title="Median share of the budget that moves when assumptions are perturbed">
                <i className="dot" aria-hidden="true" /> {robust.mc.label}
              </span>
            </div>
            <ul className="explain">
              {alloc.feasible && explainIdx.map((i) => <li key={i}>{explainMarket(ms, i, alloc.days, eq, quick.r, quick.beta)}</li>)}
            </ul>
            <p style={{ fontSize: 13.5, margin: "10px 0 4px" }}>
              <strong>Robustness:</strong> across {robust.mc.draws} simulated variations of your assumptions (pool sizes, coverage, costs and evaluation rate perturbed), a median of {pct(robust.mc.medianReallocation)} of the scout-days would move to different markets.
            </p>
            <p style={{ fontSize: 13.5, margin: "6px 0 2px" }}>
              <strong>Most influential single assumptions:</strong>
            </p>
            <ul className="explain">
              {robust.sens.map((s) => (
                <li key={s.market + s.change}>{sensText(s)}</li>
              ))}
            </ul>
          </section>

          <ChartCard
            title="Historical context from public data"
            sub="Shown for reference; the model uses public data only for the documented defaults"
            table={undefined}
          >
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th scope="col">Market</th>
                    <th scope="col" className="num wrap">Recent signings (share)</th>
                    <th scope="col" className="num wrap">Double-A within 5 seasons</th>
                    <th scope="col" className="num wrap">Players followed</th>
                  </tr>
                </thead>
                <tbody>
                  {data.context.map((c) => (
                    <tr key={c.market}>
                      <td>{c.market}</td>
                      <td className="num">
                        {int(c.recorded_signings_2021_26)} ({pct(c.share_2021_26)})
                      </td>
                      <td className="num" title={c.aa_5 && !c.aa_5.suppressed ? `95% interval ${pct(c.aa_5.low)}–${pct(c.aa_5.high)}` : undefined}>
                        {c.aa_5 && !c.aa_5.suppressed ? `${pct(c.aa_5.rate)} (${pct(c.aa_5.low)}–${pct(c.aa_5.high)})` : "too few"}
                      </td>
                      <td className="num">{c.aa_5 ? int(c.aa_5.n) : "–"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="caveat">
              Recent signings: 2020-21 to 2026 signing periods. Double-A rates: players signed 2015-16 to 2021-22 with five completed seasons (95% interval in parentheses). Signing counts do not measure available talent, and attainment rates are not the probability that another scouting trip finds an MLB player; they are here to sanity-check assumptions.
            </p>
          </ChartCard>

          <details className="card advanced" style={{ padding: "0 18px" }}>
            <summary>How a club could replace these assumptions with internal data</summary>
            <ul className="explain" style={{ paddingBottom: 12 }}>
              <li><strong>Prospect pool</strong> → unique eligible players evaluated per market and period, plus eligible-but-unseen players from registration lists.</li>
              <li><strong>Existing coverage</strong> → share of a market's eligible players with at least one evaluation, from scout-day and report logs.</li>
              <li><strong>Prospects per scout-day</strong> → evaluations logged per scout-day, by market and trip type.</li>
              <li><strong>Uncertainty and value of learning</strong> → how often and how much grades change on re-evaluation, and how often a later look changed a decision.</li>
              <li><strong>Cost per scout-day</strong> → actual travel and evaluation costs.</li>
              <li><strong>Outcome link</strong> → eligible-but-unsigned players and internal grades at signing, to connect effort to later development.</li>
            </ul>
          </details>
        </div>
      </div>
    </>
  );
}

function AdvancedRow({ m, i, setMarket }: { m: Market; i: number; setMarket: (i: number, p: Partial<Market>) => void }) {
  return (
    <>
      <span>{m.name}</span>
      <input type="number" min={0.5} max={3} step={0.05} value={m.cost} aria-label={`${m.name} cost per scout-day`} onChange={(e) => setMarket(i, { cost: Math.min(3, Math.max(0.5, Number(e.target.value) || 1)) })} />
      <input type="number" min={0} max={600} step={1} value={m.lo} aria-label={`${m.name} minimum days`} onChange={(e) => setMarket(i, { lo: Math.max(0, Math.floor(Number(e.target.value) || 0)) })} />
      <input
        type="number"
        min={0}
        max={600}
        step={1}
        value={m.hi ?? ""}
        placeholder="none"
        aria-label={`${m.name} maximum days`}
        onChange={(e) => setMarket(i, { hi: e.target.value === "" ? null : Math.max(0, Math.floor(Number(e.target.value))) })}
      />
    </>
  );
}
