import { useMemo, useState } from "react";
import { DotIntervals, HBars, Lines, type BarRow, type DotRow } from "../components/charts";
import { ChartCard, FindingCard, Legend, Loading, Segmented, Stat } from "../components/ui";
import type { MarketData, Meta } from "../lib/data";
import { int, money, pct, periodLabel, share } from "../lib/format";
import { useData } from "../lib/hooks";
import { mulberry32 } from "../lib/rng";

type Row = MarketData["rows"][number];
const Y = 0, M = 1, O = 2, P = 3, D = 4, B = 5, R = 6, T = 7, C = 8;

function quantile(sorted: number[], q: number) {
  if (!sorted.length) return NaN;
  const pos = (sorted.length - 1) * q;
  const lo = Math.floor(pos);
  return sorted[lo] + (sorted[Math.ceil(pos)] - sorted[lo]) * (pos - lo);
}

const CAT = ["var(--cat-1)", "var(--cat-2)", "var(--cat-3)"];

/** Expected share of the three most active clubs if n signings were spread at random across 30
 *  clubs (seeded simulation, cached by n). Small markets look concentrated by chance alone. */
const benchCache = new Map<number, number>();
function randomTop3Share(n: number): number {
  if (n <= 0) return 0;
  const hit = benchCache.get(n);
  if (hit !== undefined) return hit;
  const rand = mulberry32(1000 + n);
  const sims = 300;
  let total = 0;
  const counts = new Array(30).fill(0);
  for (let s = 0; s < sims; s++) {
    counts.fill(0);
    for (let k = 0; k < n; k++) counts[Math.floor(rand() * 30)] += 1;
    const sorted = counts.slice().sort((a, b) => b - a);
    total += (sorted[0] + sorted[1] + sorted[2]) / n;
  }
  const v = total / sims;
  benchCache.set(n, v);
  return v;
}

export default function MarketOverview({ meta }: { meta: Meta }) {
  const { data, error } = useData<MarketData>("market");
  const years = meta.periods.map((p) => p.period_open_year);
  const [from, setFrom] = useState(years[0]);
  const [to, setTo] = useState(years[years.length - 1]);
  const [org, setOrg] = useState(-1);
  const [pos, setPos] = useState<"all" | "0" | "1">("all");
  const [view1, setView1] = useState<"country" | "time">("country");
  const [view2, setView2] = useState<"period" | "pools">("pools");
  const [view3, setView3] = useState<"timing" | "participation">("timing");

  const rows = useMemo<Row[]>(() => {
    if (!data) return [];
    return data.rows.filter(
      (r) => r[Y] >= Math.min(from, to) && r[Y] <= Math.max(from, to) && (org < 0 || r[O] === org) && (pos === "all" || r[P] === Number(pos)),
    );
  }, [data, from, to, org, pos]);

  if (!data) return <Loading error={error} />;
  const orgName = org >= 0 ? data.orgNames[data.orgs[org]] : null;
  const scope = `${periodLabel(Math.min(from, to))} to ${periodLabel(Math.max(from, to))}${orgName ? ` · ${orgName}` : ""}${pos === "0" ? " · pitchers" : pos === "1" ? " · position players" : ""}`;
  const n = rows.length;
  const reported = rows.filter((r) => r[B] !== null);

  // ---- chart 1: by birth-country market ----
  const byMarket = data.markets
    .map((m, i) => ({ m, i, rows: rows.filter((r) => r[M] === i) }))
    .filter((x) => x.rows.length > 0)
    .sort((a, b) => b.rows.length - a.rows.length);
  const marketBars: BarRow[] = byMarket.map(({ m, rows: rs }) => {
    const orgs = new Set(rs.map((r) => r[O])).size;
    return {
      key: m,
      label: m,
      value: rs.length,
      display: `${int(rs.length)} · ${share(rs.length / n)}`,
      tooltip: (
        <div>
          <div className="tt-value">{int(rs.length)} recorded signings</div>
          <div className="tt-title">{m}</div>
          <div>{pct(rs.length / n, 1)} of signings in view</div>
          <div>{orgs} organization{orgs === 1 ? "" : "s"} signed at least one player</div>
        </div>
      ),
      aria: `${m}: ${rs.length} recorded signings, ${pct(rs.length / n, 1)}`,
    };
  });
  const periodsInView = years.filter((y) => y >= Math.min(from, to) && y <= Math.max(from, to));
  const shareSeries = [
    { name: "Dominican Republic", test: (r: Row) => data.markets[r[M]] === "Dominican Republic" },
    { name: "Venezuela", test: (r: Row) => data.markets[r[M]] === "Venezuela" },
    { name: "All other birth countries", test: (r: Row) => !["Dominican Republic", "Venezuela"].includes(data.markets[r[M]]) },
  ].map((s, si) => ({
    name: s.name,
    color: CAT[si],
    points: periodsInView.map((y, xi) => {
      const pr = rows.filter((r) => r[Y] === y);
      return { x: xi, y: pr.length ? pr.filter(s.test).length / pr.length : 0 };
    }),
  }));

  // ---- chart 2: reported bonuses ----
  const thr = reported.filter((r) => r[T] === 1);
  const bonusRow = (key: string, label: string, vals: number[]): DotRow => {
    const s = vals.slice().sort((a, b) => a - b);
    const med = quantile(s, 0.5);
    return {
      key,
      label,
      value: med,
      lo: quantile(s, 0.25),
      hi: quantile(s, 0.75),
      display: `${money(med)} · n=${s.length}`,
      tooltip: (
        <div>
          <div className="tt-value">Median {money(med, 2)}</div>
          <div className="tt-title">{label}</div>
          <div>Middle half: {money(quantile(s, 0.25))}–{money(quantile(s, 0.75))}</div>
          <div>{s.length} reported bonuses</div>
        </div>
      ),
      aria: `${label}: median reported bonus ${money(med)}, ${s.length} reported`,
    };
  };
  const byPeriodBonus = periodsInView
    .map((y) => ({ y, vals: thr.filter((r) => r[Y] === y).map((r) => r[B] as number) }))
    .filter((x) => x.vals.length >= 5)
    .map((x) => bonusRow(String(x.y), periodLabel(x.y), x.vals));
  const poolRows: BarRow[] = Object.keys(data.pools)
    .map(Number)
    .filter((y) => periodsInView.includes(y))
    .map((y) => {
      const pools = data.pools[String(y)];
      const denom = org >= 0 ? pools[data.orgs[org]] ?? 0 : Object.values(pools).reduce((a, b) => a + b, 0);
      const num = thr.filter((r) => r[Y] === y).reduce((s, r) => s + (r[B] as number), 0);
      const share = denom > 0 ? num / denom : 0;
      return {
        key: String(y),
        label: periodLabel(y),
        value: share,
        display: denom > 0 ? `≥ ${pct(share)}` : "no pool",
        tooltip: (
          <div>
            <div className="tt-value">{denom > 0 ? `At least ${pct(share)}` : "No initial pool"}</div>
            <div className="tt-title">{periodLabel(y)}</div>
            <div>Reported bonuses {money(num)} of {money(denom)} initial pool{org >= 0 ? "" : "s (league)"}</div>
          </div>
        ),
        aria: `${periodLabel(y)}: reported bonuses are at least ${pct(share)} of initial pools`,
      };
    });

  // ---- chart 3: timing / participation ----
  const groups = [
    { name: "Ranked Top 30/50", color: CAT[0], test: (r: Row) => r[R] === 1 },
    { name: "Other reported $300K+", color: CAT[1], test: (r: Row) => r[R] === 0 && r[B] !== null },
    { name: "Bonus not reported", color: CAT[2], test: (r: Row) => r[R] === 0 && r[B] === null },
  ];
  const checkpoints = [0, 1, 7, 14, 30, 45, 60, 90, 120, 150, 180, 210, 240, 270, 300, 334];
  // Timing groups are compared only in periods with complete $300K+ lists (2018-19 onward), so
  // "bonus not reported" means the same thing in every compared period.
  const timingRows = rows.filter((r) => r[T] === 1);
  const timingSeries = groups
    .map((g) => {
      const d = timingRows.filter(g.test).map((r) => r[D]);
      return { name: `${g.name} (n=${int(d.length)})`, color: g.color, points: checkpoints.map((c) => ({ x: c, y: d.length ? d.filter((v) => v <= c).length / d.length : 0 })), n: d.length };
    })
    .filter((s) => s.n > 0);
  const partRows: BarRow[] = byMarket
    .filter((x) => x.rows.length >= 30 || org >= 0)
    .map(({ m, i }) => {
      const all = data.rows.filter((r) => r[M] === i && r[Y] >= Math.min(from, to) && r[Y] <= Math.max(from, to) && (pos === "all" || r[P] === Number(pos)));
      const counts = new Map<number, number>();
      all.forEach((r) => counts.set(r[O], (counts.get(r[O]) ?? 0) + 1));
      const sorted = [...counts.values()].sort((a, b) => b - a);
      const top3 = sorted.slice(0, 3).reduce((a, b) => a + b, 0) / Math.max(all.length, 1);
      const orgShare = org >= 0 ? (counts.get(org) ?? 0) / Math.max(all.length, 1) : 0;
      const value = org >= 0 ? orgShare : top3;
      const bench = org >= 0 ? 1 / 30 : randomTop3Share(all.length);
      return {
        key: m,
        label: m,
        value,
        tick: bench,
        display: org >= 0 ? pct(orgShare, 1) : `${pct(top3)} vs ${pct(bench)}`,
        tooltip: (
          <div>
            <div className="tt-value">{org >= 0 ? `${pct(orgShare, 1)} of ${m} signings` : `Top 3 organizations: ${pct(top3, 1)}`}</div>
            <div className="tt-title">{m}</div>
            <div>{org >= 0 ? "Even share: 1 in 30 (3.3%)" : `Expected if signings were spread at random across 30 clubs: ${pct(bench, 1)}`}</div>
            <div>{int(all.length)} recorded signings by {counts.size} organizations</div>
          </div>
        ),
        aria: `${m}: ${org >= 0 ? `${orgName} made ${pct(orgShare, 1)} of signings` : `top three organizations made ${pct(top3, 1)} of signings, versus ${pct(bench, 1)} expected at random`}`,
      };
    });

  const countryCount = new Set(rows.map((r) => r[C])).size;
  const orgCount = new Set(rows.map((r) => r[O])).size;
  const findings = data.findings.filter((f) => f.id === "market-composition" || f.id === "pool-concentration");

  return (
    <>
      <div className="page-head">
        <h2>Where are international amateurs signed, and what do public bonus figures show?</h2>
        <p>Every international amateur signing recorded in MLB's transaction log since the 2015-16 signing period, with publicly reported bonuses where they exist.</p>
      </div>
      <div className="filters" role="group" aria-label="Filters for this page">
        <div className="field">
          <label htmlFor="f-from">From</label>
          <select id="f-from" value={from} onChange={(e) => setFrom(Number(e.target.value))}>
            {meta.periods.map((p) => (
              <option key={p.period_open_year} value={p.period_open_year}>
                {p.period_label}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="f-to">To</label>
          <select id="f-to" value={to} onChange={(e) => setTo(Number(e.target.value))}>
            {meta.periods.map((p) => (
              <option key={p.period_open_year} value={p.period_open_year}>
                {p.period_label}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="f-org">Signing organization</label>
          <select id="f-org" value={org} onChange={(e) => setOrg(Number(e.target.value))}>
            <option value={-1}>All 30 organizations</option>
            {data.orgs
              .map((o, i) => ({ o, i }))
              .sort((a, b) => data.orgNames[a.o].localeCompare(data.orgNames[b.o]))
              .map(({ o, i }) => (
                <option key={o} value={i}>
                  {data.orgNames[o]}
                </option>
              ))}
          </select>
        </div>
        <div className="field">
          <span>Position group</span>
          <Segmented
            label="Position group"
            value={pos}
            onChange={setPos}
            options={[
              { value: "all", label: "All" },
              { value: "0", label: "Pitchers" },
              { value: "1", label: "Position players" },
            ]}
          />
        </div>
      </div>

      <div className="stats">
        <Stat label="Recorded signings" value={int(n)} note={scope} />
        <Stat label="Birth countries represented" value={int(countryCount)} />
        <Stat label="Signing organizations" value={int(orgCount)} />
        <Stat label="Publicly reported bonuses" value={int(reported.length)} note={`${pct(reported.length / Math.max(n, 1))} of signings in view`} />
      </div>

      <div className="grid two">
        <ChartCard
          id="card-signings"
          title={view1 === "country" ? "Recorded signings by birth country" : "Share of recorded signings by signing period"}
          sub={scope}
          tools={
            <Segmented small label="Chart view" value={view1} onChange={setView1} options={[{ value: "country", label: "By country" }, { value: "time", label: "Over time" }]} />
          }
          table={
            view1 === "country"
              ? { columns: ["Birth country", "Recorded signings", "Share"], rows: byMarket.map((x) => [x.m, int(x.rows.length), pct(x.rows.length / n, 1)]), numeric: [1, 2] }
              : { columns: ["Signing period", ...shareSeries.map((s) => s.name)], rows: periodsInView.map((y, i) => [periodLabel(y), ...shareSeries.map((s) => pct(s.points[i].y, 1))]), numeric: [1, 2, 3] }
          }
          caveat={
            <>
              <strong>Coverage:</strong> the transaction log captures 98–99% of internationally born players who debuted from 2016 on. Birth country stands in for signing market; the two differ for some players (for example, born in the U.S. and signed out of the Dominican Republic).
            </>
          }
        >
          {n === 0 ? (
            <p className="muted">No recorded signings match these filters.</p>
          ) : view1 === "country" ? (
            <HBars rows={marketBars} tickFormat={(v) => int(v)} axisLabel="Recorded signings" />
          ) : (
            <>
              <Legend items={shareSeries.map((s) => ({ label: s.name, color: s.color, kind: "line" }))} />
              <Lines
                series={shareSeries}
                xTicks={periodsInView.map((y, i) => ({ value: i, label: periodLabel(y) })).filter((_, i, arr) => arr.length <= 6 || i % 2 === 0)}
                xLabel={(i) => `${periodLabel(periodsInView[i])} signing period`}
                yFormat={(v) => pct(v)}
                yMax={0.7}
              />
            </>
          )}
        </ChartCard>

        <ChartCard
          id="card-bonuses"
          title={view2 === "pools" ? "Reported bonuses as a share of initial bonus pools" : "Reported signing bonuses (median and middle half)"}
          sub={view2 === "pools" ? `Lower bound · ${orgName ?? "all organizations"}` : `Among signings reported at about $300K or more (the visible top of the market) · ${scope}`}
          tools={
            <Segmented
              small
              label="Chart view"
              value={view2}
              onChange={setView2}
              options={[
                { value: "pools", label: "Pool share" },
                { value: "period", label: "Reported prices" },
              ]}
            />
          }
          table={
            view2 === "pools"
              ? { columns: ["Signing period", "Reported bonuses / initial pool"], rows: poolRows.map((r) => [r.label, r.display]), numeric: [1] }
              : {
                  columns: ["Signing period", "Median", "25th pct.", "75th pct.", "Reported"],
                  rows: byPeriodBonus.map((r) => [r.label, money(r.value, 2), money(r.lo, 2), money(r.hi, 2), r.display.split("n=")[1]]),
                  numeric: [1, 2, 3, 4],
                }
          }
          caveat={
            <>
              <strong>Disclosure:</strong> bonuses are public for only about 10–15% of signings: ranked prospects and other deals of roughly $300,000 or more listed on MLB.com signing-day trackers (2018-19 onward). Unreported bonuses are unknown, not zero, so pool shares are lower bounds and initial pools exclude traded money.
            </>
          }
        >
          {view2 === "period" &&
            (byPeriodBonus.length ? (
              <DotIntervals rows={byPeriodBonus} tickFormat={(v) => money(v)} axisLabel="Reported bonus (line spans the middle half)" />
            ) : (
              <p className="muted">Bonus lists covering all $300K+ signings exist from 2018-19 onward; choose a range that includes those periods.</p>
            ))}
          {view2 === "pools" &&
            (poolRows.length ? (
              <HBars rows={poolRows} tickFormat={(v) => pct(v)} max={1} axisLabel="Reported bonuses ÷ initial pool" refLine={{ value: 1, label: "100%" }} />
            ) : (
              <p className="muted">Initial pools are available for 2018-19 onward.</p>
            ))}
        </ChartCard>
      </div>

      <div className="grid two">
        <ChartCard
          id="card-timing"
          title={view3 === "timing" ? "When signings are completed" : orgName ? `${orgName}: share of each market's signings` : "How concentrated each market's signings are"}
          sub={
            view3 === "timing"
              ? `Cumulative share by days after the period opened · 2018-19 onward (complete $300K+ lists) within ${scope}`
              : orgName
                ? "Tick marks an even 1-in-30 share"
                : "Share made by the three most active clubs; tick = expected if signings were spread at random (markets with 30+ signings)"
          }
          tools={
            <Segmented
              small
              label="Chart view"
              value={view3}
              onChange={setView3}
              options={[
                { value: "timing", label: "Signing timing" },
                { value: "participation", label: "Organization participation" },
              ]}
            />
          }
          table={
            view3 === "timing"
              ? { columns: ["Days after opening", ...timingSeries.map((s) => s.name)], rows: checkpoints.map((c, i) => [c, ...timingSeries.map((s) => pct(s.points[i].y, 1))]), numeric: [0, 1, 2, 3] }
              : { columns: ["Birth country", orgName ? "Share of signings" : "Top three organizations vs. random expectation"], rows: partRows.map((r) => [r.label, r.display]), numeric: [1] }
          }
          caveat={
            view3 === "timing" ? (
              <>
                <strong>What dates mean:</strong> a date is when a signing was recorded as completed. It says nothing about when a player was first scouted or when any private agreement was reached.
              </>
            ) : (
              <>
                <strong>Interpretation:</strong> this describes recorded signings only; it is not a measure of scouting competition or bidding. Markets with few signings look concentrated by chance, which the tick accounts for. Mexican players acquired by purchase from Mexican League clubs are not in the signing log.
              </>
            )
          }
        >
          {view3 === "timing" ? (
            timingSeries.length ? (
              <>
                <Legend items={timingSeries.map((s) => ({ label: s.name, color: s.color, kind: "line" }))} />
                <Lines
                  series={timingSeries}
                  step
                  xTicks={[0, 60, 120, 180, 240, 300].map((v) => ({ value: v, label: v === 0 ? "Opening day" : `${v}` }))}
                  xLabel={(d) => (d === 0 ? "Opening day" : `Within ${d} days of opening`)}
                  yFormat={(v) => pct(v)}
                  yMax={1}
                  axisLabel="Days after the signing period opened"
                />
              </>
            ) : (
              <p className="muted">No signings in periods with complete $300K+ lists (2018-19 onward) match these filters.</p>
            )
          ) : partRows.length ? (
            <HBars rows={partRows} tickFormat={(v) => pct(v)} />
          ) : (
            <p className="muted">No market has 30 or more signings in this selection.</p>
          )}
        </ChartCard>

        <section className="card" aria-label="Research takeaways for this page">
          <div className="card-head">
            <div>
              <h3>Research takeaways</h3>
              <p className="sub">Computed across all recorded signings, 2015-16 to 2026 (filters above do not change these)</p>
            </div>
          </div>
          <div className="findings" style={{ marginTop: 4, gridTemplateColumns: "1fr" }}>
            {findings.map((f) => (
              <FindingCard key={f.id} f={f} />
            ))}
          </div>
        </section>
      </div>
    </>
  );
}
