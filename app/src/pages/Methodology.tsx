import { DataTable } from "../components/ui";
import type { Meta } from "../lib/data";
import { int, pct } from "../lib/format";

const SOURCES: [string, string, string][] = [
  ["MLB Stats API: transactions", "https://statsapi.mlb.com/api/v1/transactions", "Signing records (player id, club, date) for 2010-2026."],
  ["MLB Stats API: people and statistics", "https://statsapi.mlb.com/api/v1/people", "Birth country and date, position, draft history, minor league and MLB statistics, MLB debut dates."],
  ["MLB Stats API: season rosters", "https://statsapi.mlb.com/api/v1/sports/16/players?season=2016", "Independent population of debutants used for the coverage audit."],
  ["MLB Pipeline international prospect rankings", "https://www.mlb.com/milb/prospects/2026/international/", "Pre-period Top 30/50 lists, 2012-2026 (no list for 2011 or 2020)."],
  ["MLB.com signing-day trackers", "https://www.mlb.com/news/mlb-international-prospects-signing-day-2026", "Reported bonuses for ranked prospects (2014-2026) and all other reported $300K+ signings (2018-19 onward)."],
  ["MLB.com bonus pool tables", "https://www.mlb.com/glossary/transactions/international-amateur-free-agency-bonus-pool-money", "Initial pools by club, 2018-19 to 2026 (transcribed with sources in config/bonus_pools.csv)."],
  ["Prior research: FanGraphs", "https://blogs.fangraphs.com/we-analyzed-the-value-of-international-signing-bonus-money/", "Bonus-value research this project builds on; this project focuses on market structure, fair follow-up and scouting allocation."],
];

export default function Methodology({ meta }: { meta: Meta }) {
  const m = (v: string, d: string) => meta.models.find((r) => r.validation === v && r.model === d);
  const aa = m("aa_5_out_of_time", "signing_time");
  const aaBase = m("aa_5_out_of_time", "base");
  const rt = m("high_a_3_realtime", "signing_time");
  const early = meta.early_coverage.map((r) => `${r.debut_season}: ${pct(r.capture_rate)}`).join(", ");
  return (
    <div className="prose">
      <div className="page-head">
        <h2>Methodology and data sources</h2>
        <p>How the dataset was built, how outcomes are defined, how uncertainty is handled and what the public data cannot tell us.</p>
      </div>

      <h3>Research questions</h3>
      <ol>
        <li>What can public records tell us about historical international amateur acquisitions?</li>
        <li>Where do reported acquisition costs and development outcomes point to questions worth investigating?</li>
        <li>How could an organization allocate limited scouting time under uncertainty?</li>
      </ol>

      <h3>Scope</h3>
      <p>
        International amateur free agents signed by the 30 MLB organizations: first free-agent (non-major-league) contracts with an MLB club for undrafted players born outside the Rule 4 draft jurisdictions (or born inside them and signed before age 17.5), aged 15.5 to 22 at signing. Established professionals from NPB, KBO or similar leagues are excluded by the age and contract rules. Of {int(meta.all_signings)} in-scope signings since July 2010, {int(meta.signings)} fall in the analysis window (2015-16 onward).
      </p>
      <DataTable spec={{ columns: ["Scope rule", "Excluded", "Remaining"], rows: meta.scope_audit.map((r) => [r.rule, int(r.excluded), int(r.remaining)]), numeric: [1, 2] }} />

      <h3>Data sources</h3>
      <ul>
        {SOURCES.map(([name, url, what]) => (
          <li key={name}>
            <a href={url} target="_blank" rel="noreferrer">
              {name}
            </a>
            : {what}
          </li>
        ))}
      </ul>
      <p>
        Not used: Baseball-Reference WAR (Sports Reference's terms prohibit building tools from its data without permission) and paywalled Baseball America trackers. MLB data is used for individual, non-commercial research; raw responses are not redistributed (the repository ships acquisition scripts and derived tables).
      </p>

      <h3>Coverage audit (done before any analysis)</h3>
      <p>
        The share of internationally born, undrafted players debuting each season who have a recorded signing estimates how complete the transaction log is. It is 98-99% for every debut class from 2016 on, but erratic before that ({early}). In those early years, players with a recorded signing reached MLB two to nine times as often as debutants without one, so early records over-represent eventual big leaguers. Analysis therefore starts with the 2015-16 signing period.
      </p>
      <DataTable
        spec={{
          columns: ["Signing period", "Recorded signings", "Debut-class capture", "Coverage", "Ranked prospects", "Ranked bonuses reported"],
          rows: meta.coverage.map((c) => [
            c.period_label,
            int(c.recorded_signings),
            c.debut_capture_rate === null ? "–" : pct(c.debut_capture_rate, 1),
            c.coverage_class.startsWith("Relatively") ? "Comprehensive" : "Partial",
            int(c.ranked_prospects_listed),
            int(c.disclosed_bonuses),
          ]),
          numeric: [1, 2, 4, 5],
        }}
      />

      <h3>Player identity and bonus matching</h3>
      <p>
        Signing records and rankings both carry MLB player ids, so linkage from signing to professional record is exact. Tracker entries without an embedded player link are matched by list year and rank with a name check, by a unique name within the list year, or by name, club and signing period against the transaction log; names are compared after removing accents, punctuation and suffixes, and dropped middle or maternal names are tolerated. Results for ranked-list entries: {Object.entries(meta.tracker_matching).map(([k, v]) => `${k} ${v}`).join(", ")}. $300K+ list entries: {Object.entries(meta.threshold_matching).map(([k, v]) => `${k} ${v}`).join(", ")}. Unmatched and ambiguous entries stay in the audit file and are never used. Bonuses parsed from scouting-bio text agreed with tracker figures in only {pct(meta.bio_validation.agreement_rate)} of {meta.bio_validation.overlap} overlapping cases, so they are not used. Missing bonuses are never treated as zero.
      </p>

      <h3>Outcome definitions</h3>
      <ul>
        <li>Levels are mapped to one ladder across the 2021 restructuring: Rookie/DSL; Rookie Advanced or short-season A (before 2021); Single-A; High-A; Double-A; Triple-A; MLB. Only MLB-affiliated teams count (the Mexican League, classified as Triple-A in the data through 2020, is excluded).</li>
        <li>Follow-up is counted in playable seasons after signing. July signings start the next season; January signings start the same season; the cancelled 2020 minor league season is skipped.</li>
        <li>A rate within H seasons includes only players whose H-th season is complete (through 2026): {int(meta.eligible["3"])} players for 3 seasons, {int(meta.eligible["5"])} for 5, {int(meta.eligible["7"])} for 7.</li>
        <li>"Left affiliated ball" means no affiliated game in 2025 or 2026. MLB playing time is plate appearances plus batters faced (a playing-time proxy, not a value measure).</li>
      </ul>

      <h3>Statistical methods</h3>
      <ul>
        <li>Proportions use Wilson 95% intervals; groups with fewer than 30 players are not shown separately.</li>
        <li>Organization and market comparisons use beta-binomial partial pooling to avoid unstable rankings of small groups.</li>
        <li>Time to Double-A and MLB is summarized with discrete-time cumulative incidence, treating leaving affiliated ball as a competing event and still-active players as censored.</li>
        <li>Associations are estimated with multivariable logistic regression (age, position, birth-country market, prominence, signing class). They are associations, not causal effects.</li>
        <li>Concentration of signings uses the Herfindahl-Hirschman index against a benchmark of signings spread at random across 30 clubs.</li>
      </ul>

      <h3>Predictive validation</h3>
      <p>
        Regularized logistic models used only signing-time information (age, position, market, ranking, reported bonus, opening-day signing) and were validated chronologically. For Double-A within five seasons (forward-chained by signing class), AUC was {aa?.auc.toFixed(2)} and the Brier score {aa?.brier.toFixed(4)} versus {aaBase?.brier.toFixed(4)} for the base rate (skill {pct(aa?.brier_skill, 1)}). In a strict real-time test (High-A within three seasons, training only on outcomes observable when each test period opened), AUC was {rt?.auc.toFixed(2)} but the model over-predicted because development rates fell for recent classes. Adding market did not improve accuracy reliably. Because the gain over simple rates is small, no predictive player model is used in this application.
      </p>

      <h3>Scouting Planner formulation</h3>
      <div className="math">{`U_m(x) = v_m · N_m · (1 − f_m) · (1 − exp(−r · x / N_m)),   v_m = 1 + β · u_m

maximize   Σ_m U_m(x_m)
subject to Σ_m c_m · x_m ≤ B,   L_m ≤ x_m ≤ H_m,   x_m integer scout-days`}</div>
      <p>
        N = assumed prospect pool, f = existing coverage (20/50/80%), r = prospects evaluated per scout-day, u = uncertainty (0, 0.5, 1), β = value of learning about less-understood markets, c = cost per scout-day, B = budget. Each scout-day evaluates prospects at random from the pool, so returns diminish as coverage grows. The optimized plan is the exact integer optimum (dynamic programming over 0.05-day budget units), checked against exhaustive enumeration; rule-based strategies are scored with the same objective. Robustness re-solves 300 perturbed scenarios (pool sizes by uncertainty level, coverage shifted a level 30% of the time, costs ±10%, evaluation rate ±20%) and reports how many scout-days move. All defaults are documented assumptions; pool sizes default to recorded-signing shares and uncertainty to the thinness of the public record.
      </p>

      <h3>Limitations</h3>
      <ul>
        <li>Public data has no scouting hours, evaluations, unsigned players, internal grades or full bonus records. Absence from the signing record is not absence of talent.</li>
        <li>Birth country stands in for signing market. It differs for some players.</li>
        <li>Bonuses are public only for roughly the top 10-15% of signings; "not reported" includes some large later-period deals.</li>
        <li>Transaction dates show when signings were recorded, not when players were first seen or when any agreement was reached.</li>
        <li>Mexican players purchased from Mexican League clubs are not captured as signings.</li>
        <li>Development outcomes reflect selection, opportunity and organization policy together; no estimate here is causal.</li>
      </ul>

      <h3>Code and report</h3>
      <p>
        Full pipeline, tests and documentation: <a href={meta.repo_url}>GitHub repository</a>. Research report: <a href={meta.report_url}>read online</a> or <a href={meta.report_pdf_url}>PDF</a>. Data generated {meta.generated}; transactions through {meta.transactions_through}; outcomes through the 2026 season.
      </p>
    </div>
  );
}
