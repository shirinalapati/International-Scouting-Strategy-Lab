import { useMemo, useState } from "react";
import { DotIntervals, HBars, type BarRow, type DotRow } from "../components/charts";
import { ChartCard, FindingCard, Loading, Segmented } from "../components/ui";
import type { Convention, OutcomesData, PlayersData } from "../lib/data";
import { ciText, int, money, moneyFull, pct } from "../lib/format";
import { useData } from "../lib/hooks";

type WindowKey = "high_a_3" | "aa_5" | "mlb_7";
const WINDOWS: Record<WindowKey, { horizon: string; milestone: string; label: string; short: string }> = {
  high_a_3: { horizon: "3", milestone: "high_a", label: "Reached High-A within 3 seasons", short: "High-A · 3 seasons" },
  aa_5: { horizon: "5", milestone: "aa", label: "Reached Double-A within 5 seasons", short: "Double-A · 5 seasons" },
  mlb_7: { horizon: "7", milestone: "mlb", label: "Reached MLB within 7 seasons", short: "MLB · 7 seasons" },
};
const ORD = ["var(--ord-1)", "var(--ord-2)", "var(--ord-3)", "var(--ord-4)", "var(--ord-5)"];
const TIER_ORDER = ["$300K-$499K", "$500K-$999K", "$1M-$1.99M", "$2M+"];

function rateTip(title: string, r: { events: number; n: number; rate: number; ci_low: number; ci_high: number }, extra?: string) {
  return (
    <div>
      <div className="tt-value">{pct(r.rate, 1)}</div>
      <div className="tt-title">{title}</div>
      <div>
        {int(r.events)} of {int(r.n)} players
      </div>
      <div>{ciText(r.ci_low, r.ci_high, 1)}</div>
      {extra && <div>{extra}</div>}
    </div>
  );
}

export default function PlayerOutcomes() {
  const { data, error } = useData<OutcomesData>("outcomes");
  const [win, setWin] = useState<WindowKey>("aa_5");
  const [conv, setConv] = useState<Convention>("playable");
  const [view1, setView1] = useState<"milestones" | "cohorts">("milestones");
  if (!data) return <Loading error={error} />;
  const w = WINDOWS[win];
  const funnel = data.funnel[conv][w.horizon];
  const otherConv: Convention = conv === "playable" ? "calendar" : "playable";
  const funnelOther = data.funnel[otherConv][w.horizon];
  const cohortsText = funnel[0]?.cohorts ?? "";
  const cohortList = cohortsText.split(", ");
  const cohortRange = cohortList.length > 1 ? `${cohortList[0]} to ${cohortList[cohortList.length - 1]}` : cohortsText;
  const convText = conv === "playable" ? "2020 skipped" : "2020 counted as a season";
  const spanShare = funnel[0]?.share_spanning_2020 ?? 0;

  const funnelRows: BarRow[] = funnel.map((r, i) => ({
    key: r.milestone,
    label: r.label,
    value: r.rate,
    lo: r.ci_low,
    hi: r.ci_high,
    display: pct(r.rate, 1),
    color: ORD[i],
    tooltip: rateTip(`Reached ${r.label} or higher within ${w.horizon} seasons`, r, `With ${otherConv === "calendar" ? "2020 counted" : "2020 skipped"}: ${pct(funnelOther[i]?.rate, 1)}`),
    aria: `${r.label}: ${pct(r.rate, 1)} of ${r.n} players`,
  }));
  const cohortPlay = data.by_cohort.playable[win];
  const cohortCal = new Map(data.by_cohort.calendar[win].map((r) => [r.period_label, r]));
  const cohortRows: DotRow[] = cohortPlay.map((r) => {
    const c = cohortCal.get(r.period_label);
    return {
      key: r.period_label,
      label: r.period_label,
      value: r.rate,
      lo: r.ci_low,
      hi: r.ci_high,
      alt: c && c.share_spanning_2020 > 0.5 ? c.rate : undefined,
      display: c && c.share_spanning_2020 > 0.5 ? `${pct(r.rate, 1)} / ${pct(c.rate, 1)}` : pct(r.rate, 1),
      tooltip: rateTip(`${r.period_label} signing class (2020 skipped)`, r, c ? `2020 counted: ${pct(c.rate, 1)} · median age at window end ${r.median_age_end.toFixed(1)} vs ${c.median_age_end.toFixed(1)}` : undefined),
      aria: `${r.period_label}: ${pct(r.rate, 1)} with 2020 skipped${c ? `, ${pct(c.rate, 1)} with 2020 counted` : ""}`,
    };
  });
  const tiersAll = data.tiers[conv].filter((t) => t.outcome === win);
  const tiers = tiersAll.filter((t) => !t.suppressed);
  const tiersHidden = tiersAll.filter((t) => t.suppressed);
  const tierRows: BarRow[] = tiers.map((t) => ({
    key: t.bonus_group,
    label: t.bonus_group === "Not reported" ? "No reported bonus" : t.bonus_group,
    value: t.rate,
    lo: t.ci_low,
    hi: t.ci_high,
    display: `${pct(t.rate)} · n=${int(t.n)}`,
    color: t.bonus_group === "Not reported" ? "var(--neutral-mark)" : ORD[1 + TIER_ORDER.indexOf(t.bonus_group)],
    tooltip: rateTip(t.bonus_group === "Not reported" ? "No publicly reported bonus" : `Reported bonus ${t.bonus_group}`, t, t.median_bonus ? `Median reported bonus ${money(t.median_bonus)}` : undefined),
    aria: `${t.bonus_group}: ${pct(t.rate)} of ${t.n}`,
  }));
  const markets = data.by_market[conv][win];
  const shown = markets.filter((m) => !m.suppressed).sort((a, b) => b.rate - a.rate);
  const hidden = markets.filter((m) => m.suppressed);
  const marketRows: DotRow[] = shown.map((m) => ({
    key: m.market,
    label: m.market,
    value: m.rate,
    lo: m.ci_low,
    hi: m.ci_high,
    display: `${pct(m.rate)} · n=${int(m.n)}`,
    tooltip: rateTip(m.market, m),
    aria: `${m.market}: ${pct(m.rate, 1)} of ${m.n}`,
  }));
  const findings = data.findings.filter((f) => ["bonus-gradient", "playing-time-source", "cohort-comparison"].includes(f.id));

  return (
    <>
      <div className="page-head">
        <h2>What happened to players after they signed?</h2>
        <p>Development milestones over fixed follow-up windows. Only players whose full window has been observed are counted, so recent signings are never treated as unsuccessful.</p>
      </div>
      <div className="filters">
        <div className="field">
          <span>Outcome and follow-up window</span>
          <Segmented label="Outcome and follow-up window" value={win} onChange={setWin} options={(Object.keys(WINDOWS) as WindowKey[]).map((k) => ({ value: k, label: WINDOWS[k].short }))} />
        </div>
        <div className="field">
          <span>Cancelled 2020 minor league season</span>
          <Segmented
            label="How to count the cancelled 2020 season"
            value={conv}
            onChange={setConv}
            options={[
              { value: "playable", label: "Skip it" },
              { value: "calendar", label: "Count it as a season" },
            ]}
          />
        </div>
      </div>

      <div className="grid two">
        <ChartCard
          title={view1 === "milestones" ? `Share reaching each level within ${w.horizon} seasons` : `${w.label}, by signing class`}
          sub={
            view1 === "milestones"
              ? `${int(funnel[0]?.n)} players signed ${cohortRange} · ${convText}`
              : "Filled dot: 2020 skipped · open dot: 2020 counted (classes whose window spans 2020)"
          }
          tools={<Segmented small label="Chart view" value={view1} onChange={setView1} options={[{ value: "milestones", label: "Milestones" }, { value: "cohorts", label: "By signing class" }]} />}
          table={
            view1 === "milestones"
              ? { columns: ["Level reached (or higher)", "Players", "Reached", "Rate", "95% interval", conv === "playable" ? "2020 counted" : "2020 skipped"], rows: funnel.map((r, i) => [r.label, int(r.n), int(r.events), pct(r.rate, 1), `${pct(r.ci_low, 1)}–${pct(r.ci_high, 1)}`, pct(funnelOther[i]?.rate, 1)]), numeric: [1, 2, 3, 5] }
              : { columns: ["Signing class", "Players", "2020 skipped", "95% interval", "2020 counted", "Median age at window end"], rows: cohortPlay.map((r) => { const c = cohortCal.get(r.period_label); return [r.period_label, int(r.n), pct(r.rate, 1), `${pct(r.ci_low, 1)}–${pct(r.ci_high, 1)}`, c ? pct(c.rate, 1) : "–", `${r.median_age_end.toFixed(1)} / ${c ? c.median_age_end.toFixed(1) : "–"}`]; }), numeric: [1, 2, 4] }
          }
          caveat={
            <>
              <strong>Fair comparison:</strong> {pct(spanShare)} of these players had the cancelled 2020 season inside their window. Skipping it gives everyone the same number of seasons with games but makes those players a year older at the end; counting it keeps ages aligned but leaves them a season short. Neither is neutral, so comparisons across 2020 are shown both ways. Different windows include different signing classes. Single-A is not comparable across eras because the 2021 restructuring removed short-season leagues; High-A and above are.
            </>
          }
        >
          {view1 === "milestones" ? (
            <HBars rows={funnelRows} tickFormat={(v) => pct(v)} axisLabel="Share of players reaching the level or higher (95% intervals)" />
          ) : (
            <DotIntervals rows={cohortRows} tickFormat={(v) => pct(v)} axisLabel={`${w.label} (95% interval, 2020 skipped)`} />
          )}
        </ChartCard>

        <ChartCard
          title="Development by reported signing bonus"
          sub={`${w.label} · signing classes ${tiersAll[0]?.periods.split(", ")[0]} to ${tiersAll[0]?.periods.split(", ").slice(-1)[0]} · ${convText}`}
          table={{ columns: ["Bonus group", "Players", "Reached", "Rate", "95% interval"], rows: tiersAll.map((t) => [t.bonus_group, int(t.n), int(t.events), t.suppressed ? "not shown (n<30)" : pct(t.rate, 1), t.suppressed ? "" : `${pct(t.ci_low, 1)}–${pct(t.ci_high, 1)}`]), numeric: [1, 2, 3] }}
          caveat={
            <>
              <strong>Read with care:</strong> bonuses are public only for deals of roughly $300,000 or more. "No reported bonus" is mostly smaller deals but also some unreported large ones (often Cuban players who signed later in a period).
              {win === "mlb_7" && " For this window, bonuses before 2018-19 were reported only for ranked prospects, so the no-reported-bonus group also includes some unranked deals above $300,000."}{" "}
              This is an association, not proof that money causes development.
              {tiersHidden.length > 0 && <> Not shown (fewer than 30 players): {tiersHidden.map((t) => `${t.bonus_group} (n=${t.n})`).join(", ")}.</>}
            </>
          }
        >
          <HBars rows={tierRows} tickFormat={(v) => pct(v)} axisLabel="Share reaching the milestone (95% intervals)" />
        </ChartCard>
      </div>

      <div className="grid two">
        <ChartCard
          title="Comparison by birth country"
          sub={`${w.label} · groups with at least 30 players · ${convText}`}
          table={{ columns: ["Birth country", "Players", "Reached", "Rate", "95% interval"], rows: markets.map((m) => [m.market, int(m.n), int(m.events), m.suppressed ? "not shown (n<30)" : pct(m.rate, 1), m.suppressed ? "" : `${pct(m.ci_low, 1)}–${pct(m.ci_high, 1)}`]), numeric: [1, 2, 3] }}
          caveat={
            <>
              <strong>Not a talent ranking:</strong> these rates describe the players clubs chose to sign in each country, who differ in age, experience and prominence. They must not be applied to individual players.
              {hidden.length > 0 && <> Not shown (fewer than 30 players): {hidden.map((m) => m.market).join(", ")}.</>}
            </>
          }
        >
          <DotIntervals rows={marketRows} tickFormat={(v) => pct(v)} axisLabel={`${w.label} (95% interval)`} />
        </ChartCard>

        <section className="card" aria-label="Research takeaways for this page">
          <div className="card-head">
            <div>
              <h3>Research takeaways</h3>
              <p className="sub">Each finding states its denominator and how confident we are</p>
            </div>
          </div>
          <div className="findings" style={{ marginTop: 4, gridTemplateColumns: "1fr" }}>
            {findings.map((f) => (
              <FindingCard key={f.id} f={f} />
            ))}
          </div>
        </section>
      </div>

      <PlayerExplorer />

      <section className="card" style={{ marginTop: 16 }} aria-label="Player examples">
        <div className="card-head">
          <div>
            <h3>Four documented examples</h3>
            <p className="sub">Individual cases illustrate the population results above; they are not evidence on their own</p>
          </div>
        </div>
        <div className="examples">
          {data.examples.map((e) => (
            <article className="example" key={e.mlbam_id}>
              <div className="role">{e.role}</div>
              <h4>
                <a href={e.player_url} target="_blank" rel="noreferrer">
                  {e.name}
                </a>
              </h4>
              <p>{e.signed}</p>
              <p>
                Bonus: <span className="bonus">{moneyFull(e.bonus_usd)}</span>{" "}
                (<a href={e.bonus_url} target="_blank" rel="noreferrer">
                  {e.bonus_source}
                </a>
                )
              </p>
              <p>{e.outcome}</p>
              <p className="muted">{e.note}</p>
            </article>
          ))}
        </div>
      </section>
    </>
  );
}

const STATUS_TEXT: Record<number, string> = { 0: "Reached MLB", 1: "Active", 2: "Left affiliated ball", 3: "No affiliated games" };
type SortKey = "name" | "country" | "org" | "year" | "bonus" | "level";

function PlayerExplorer() {
  const { data, error } = useData<PlayersData>("players");
  const [q, setQ] = useState("");
  const [country, setCountry] = useState("");
  const [org, setOrg] = useState("");
  const [period, setPeriod] = useState("");
  const [status, setStatus] = useState("");
  const [sort, setSort] = useState<{ key: SortKey; dir: 1 | -1 }>({ key: "level", dir: -1 });
  const [page, setPage] = useState(0);
  const PAGE = 25;

  const options = useMemo(() => {
    if (!data) return { countries: [], orgs: [], periods: [] as [string, number][] };
    const countries = [...new Set(data.rows.map((r) => r[2]))].sort();
    const orgs = [...new Set(data.rows.map((r) => r[3]))].filter(Boolean).sort();
    const periods = [...new Map(data.rows.map((r) => [r[4], r[5]] as [string, number])).entries()].sort((a, b) => a[1] - b[1]);
    return { countries, orgs, periods };
  }, [data]);

  const filtered = useMemo(() => {
    if (!data) return [];
    const needle = q.trim().toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
    const rows = data.rows.filter(
      (r) =>
        (!needle || r[1].toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").includes(needle)) &&
        (!country || r[2] === country) &&
        (!org || r[3] === org) &&
        (!period || r[4] === period) &&
        (!status || String(r[10]) === status),
    );
    const idx: Record<SortKey, number> = { name: 1, country: 2, org: 3, year: 5, bonus: 6, level: 8 };
    const k = idx[sort.key];
    return rows.sort((a, b) => {
      const av = a[k] ?? -1;
      const bv = b[k] ?? -1;
      if (av < bv) return -1 * sort.dir;
      if (av > bv) return 1 * sort.dir;
      return a[1].localeCompare(b[1]);
    });
  }, [data, q, country, org, period, status, sort]);

  if (!data) return <section className="card" style={{ marginTop: 16 }}><Loading error={error} /></section>;
  const pages = Math.max(1, Math.ceil(filtered.length / PAGE));
  const cur = Math.min(page, pages - 1);
  const slice = filtered.slice(cur * PAGE, cur * PAGE + PAGE);
  const sortBtn = (key: SortKey, label: string) => (
    <button type="button" onClick={() => { setSort((s) => ({ key, dir: s.key === key ? ((-s.dir) as 1 | -1) : key === "name" || key === "country" || key === "org" ? 1 : -1 })); setPage(0); }} aria-label={`Sort by ${label}`}>
      {label}
      <span aria-hidden="true">{sort.key === key ? (sort.dir === 1 ? "▲" : "▼") : "↕"}</span>
    </button>
  );
  const reset = () => {
    setQ(""); setCountry(""); setOrg(""); setPeriod(""); setStatus(""); setPage(0);
  };

  return (
    <section className="card" style={{ marginTop: 16 }} aria-labelledby="explorer-h">
      <div className="card-head">
        <div>
          <h3 id="explorer-h">Player explorer</h3>
          <p className="sub">{int(data.rows.length)} recorded signings, 2015-16 to 2026 · outcomes through the 2026 season</p>
        </div>
      </div>
      <div className="filters" style={{ paddingTop: 0 }}>
        <div className="field">
          <label htmlFor="x-search">Search player</label>
          <input id="x-search" className="input" type="search" value={q} placeholder="Name" onChange={(e) => { setQ(e.target.value); setPage(0); }} />
        </div>
        <div className="field">
          <label htmlFor="x-country">Birth country</label>
          <select id="x-country" value={country} onChange={(e) => { setCountry(e.target.value); setPage(0); }}>
            <option value="">All</option>
            {options.countries.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        <div className="field">
          <label htmlFor="x-org">Organization</label>
          <select id="x-org" value={org} onChange={(e) => { setOrg(e.target.value); setPage(0); }}>
            <option value="">All</option>
            {options.orgs.map((o) => <option key={o} value={o}>{o}</option>)}
          </select>
        </div>
        <div className="field">
          <label htmlFor="x-period">Signing period</label>
          <select id="x-period" value={period} onChange={(e) => { setPeriod(e.target.value); setPage(0); }}>
            <option value="">All</option>
            {options.periods.map(([p]) => <option key={p} value={p}>{p}</option>)}
          </select>
        </div>
        <div className="field">
          <label htmlFor="x-status">Current status</label>
          <select id="x-status" value={status} onChange={(e) => { setStatus(e.target.value); setPage(0); }}>
            <option value="">All</option>
            {Object.entries(STATUS_TEXT).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </div>
        <button type="button" className="btn" onClick={reset}>Clear</button>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th scope="col">{sortBtn("name", "Player")}</th>
              <th scope="col">{sortBtn("country", "Birth country")}</th>
              <th scope="col">{sortBtn("org", "Org.")}</th>
              <th scope="col">{sortBtn("year", "Signing period")}</th>
              <th scope="col" className="num">{sortBtn("bonus", "Reported bonus")}</th>
              <th scope="col">{sortBtn("level", "Highest level")}</th>
              <th scope="col">Follow-up</th>
            </tr>
          </thead>
          <tbody>
            {slice.map((r) => {
              const [id, name, c, o, p, , bonus, bonusStatus, level, debut, st, follow] = r;
              const incomplete = st !== 0 && follow < 7;
              return (
                <tr key={id}>
                  <td><a href={`https://www.mlb.com/player/${id}`} target="_blank" rel="noreferrer">{name}</a></td>
                  <td>{c}</td>
                  <td>{o}</td>
                  <td>{p}</td>
                  <td className="num">{bonus !== null ? money(bonus, 2) : <span className="muted">{bonusStatus === 1 ? "Ranked; not reported" : "Not reported"}</span>}</td>
                  <td>{data.levels[String(level)]}{debut ? ` (${debut})` : ""}</td>
                  <td>
                    <span className={`pill${st === 0 ? " mlb" : ""}`}>{STATUS_TEXT[st]}</span>{" "}
                    <span className="muted">{incomplete ? `${follow} season${follow === 1 ? "" : "s"} observed · still open` : `${Math.min(follow, 99)} seasons observed`}</span>
                  </td>
                </tr>
              );
            })}
            {slice.length === 0 && (
              <tr><td colSpan={7} className="muted">No players match these filters.</td></tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="pager">
        <span>{int(filtered.length)} players · page {cur + 1} of {pages}</span>
        <span style={{ display: "flex", gap: 8 }}>
          <button type="button" onClick={() => setPage(Math.max(cur - 1, 0))} disabled={cur === 0}>Previous</button>
          <button type="button" onClick={() => setPage(Math.min(cur + 1, pages - 1))} disabled={cur >= pages - 1}>Next</button>
        </span>
      </div>
      <p className="caveat">
        <strong>Reading the table:</strong> "Active" players are still in affiliated ball; "still open" means their development window has not finished, so they are not classified as unsuccessful. "Left affiliated ball" means no affiliated game in 2025 or 2026. "Not reported" means no public bonus figure exists in the sources used, not a zero bonus.
      </p>
    </section>
  );
}
