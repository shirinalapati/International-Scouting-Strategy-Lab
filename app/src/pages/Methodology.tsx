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
        The share of internationally born, undrafted players debuting each season who have a recorded signing estimates how complete the transaction log is. It is {pct(meta.capture_range_2016_on[0], 1)}-{pct(meta.capture_range_2016_on[1], 1)} for every debut class from 2016 on, but erratic before that ({early}). In those early years, players with a recorded signing reached MLB {meta.selection_mlb_ratio_range[0].toFixed(1)} to {meta.selection_mlb_ratio_range[1].toFixed(1)} times as often as debutants without one, so early records over-represent eventual big leaguers. A period counts as comprehensive only if it and every later period clear 85%, so analysis starts with the 2015-16 signing period.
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
        Signing records and rankings both carry MLB player ids, so linkage from signing to professional record is exact. Tracker entries without an embedded player link are matched in confidence tiers: "exact" (the entry links to the player's MLB page), "high" (same list year and rank, names agree), "medium" (a unique name within the list year, or name plus club plus signing period against the transaction log) and "reviewed" (name variants checked by hand with written evidence). Names are compared after removing accents, punctuation and suffixes, and dropped middle or maternal names are tolerated. Results for ranked-list entries: {Object.entries(meta.tracker_matching).map(([k, v]) => `${k} ${v}`).join(", ")}. $300K+ list entries: {Object.entries(meta.threshold_matching).map(([k, v]) => `${k} ${v}`).join(", ")}. Unmatched and ambiguous entries stay in the audit file and are never used. Bonuses parsed from scouting-bio text agreed with tracker figures in only {pct(meta.bio_validation.agreement_rate)} of {meta.bio_validation.overlap} overlapping cases, so they are not used. Missing bonuses are never treated as zero.
      </p>

      <h3>Outcome definitions</h3>
      <ul>
        <li>Levels are mapped to one ladder across the 2021 restructuring: Rookie/DSL; Rookie Advanced or short-season A (before 2021); Single-A; High-A; Double-A; Triple-A; MLB. Only MLB-affiliated teams count (the Mexican League, classified as Triple-A in the data through 2020, is excluded).</li>
        <li>Follow-up is counted in seasons after signing: July signings start the next season and January signings the same season. The cancelled 2020 minor league season is handled two ways, selectable on the Player Outcomes page: skipped (every player gets the same number of seasons with games, but players whose window spans 2020 are a year older at its end) or counted (ages align, but those players have one fewer season with games). Neither is neutral, and results that change between them are reported as ranges.</li>
        <li>A rate within H seasons includes only players whose H-th season is complete (through 2026): {int(meta.eligible["3"])} players for 3 seasons, {int(meta.eligible["5"])} for 5, {int(meta.eligible["7"])} for 7.</li>
        <li>"Left affiliated ball" means no affiliated game in 2025 or 2026. MLB playing time is plate appearances plus batters faced (a playing-time proxy, not a value measure).</li>
      </ul>

      <h3>Statistical methods</h3>
      <ul>
        <li>Proportions use Wilson 95% intervals; groups with fewer than 30 players are not shown separately. The app shows these raw rates with their intervals.</li>
        <li>The research report also uses beta-binomial partial pooling for organization comparisons (no organization ranking is shown in the app) and discrete-time cumulative incidence for time to Double-A and MLB (leaving affiliated ball as a competing event; still-active players censored).</li>
        <li>Associations are estimated with multivariable logistic regression (age, position, birth-country market, prominence group, signing class). They are associations, not causal effects.</li>
        <li>Concentration of signings is compared with what would happen if the same number of signings were spread at random across 30 clubs, because small markets look concentrated by chance alone.</li>
        <li>MLB playing time is measured inside each player's seven-season window so that older classes do not accumulate more time simply by being older.</li>
      </ul>

      <h3>Predictive validation</h3>
      <p>
        Regularized logistic models used only signing-time information (age, position, market, ranking, reported bonus, opening-day signing) and were validated chronologically, never with random splits. Two measures are reported: AUC, the chance that a randomly chosen player who reached the milestone was given a higher probability than one who did not (0.5 is a coin flip); and Brier skill, how much the model's probability errors shrink relative to predicting every player at the historical average rate (0% means no improvement). In the primary, strict real-time test (High-A within three seasons, training only on outcomes observable when each test class signed), AUC was {rt?.auc.toFixed(2)} but Brier skill was {pct(rt?.brier_skill, 1)}: the model ranked players but did not beat the average rate, because development rates shifted between classes. In secondary out-of-time tests (Double-A within five seasons), AUC was {aa?.auc.toFixed(2)} and the Brier score {aa?.brier.toFixed(4)} versus {aaBase?.brier.toFixed(4)} for the base rate (skill {pct(aa?.brier_skill, 1)}). The meaning of "bonus reported" changes in 2018-19 when $300K+ lists begin, which is one more reason not to rely on these models. Adding market did not improve accuracy reliably, and no predictive player model is used in this application.
      </p>

      <h3>Scouting Planner formulation</h3>
      <div className="math">{`U_m(x) = v_m · N_m · (1 − f_m) · (1 − exp(−r · x / N_m)),   v_m = 1 + β · u_m

maximize   Σ_m U_m(x_m)
subject to Σ_m c_m · x_m ≤ B,   L_m ≤ x_m ≤ H_m,   x_m integer scout-days`}</div>
      <p>
        N = assumed prospect pool, f = existing coverage (20/50/80%), r = prospects evaluated per scout-day, u = uncertainty (0, 0.5, 1), β = value of learning about less-understood markets, c = cost per scout-day, B = budget. Each scout-day evaluates prospects at random from the pool, so returns diminish as coverage grows. The objective counts unseen prospects that get evaluated, weighted by the learning value; it does not model talent yield, price, signability or timing. The optimized plan is the exact integer optimum (dynamic programming over 0.05-day budget units), checked against exhaustive enumeration; rule-based strategies are scored with the same objective. The answer depends strongly on the overall pool size relative to scouting capacity (budget × r): with larger pools, extra days keep finding new players everywhere and effort shifts toward less-covered markets. Robustness therefore re-solves perturbed scenarios (300 in the app, 2,000 in the report) that vary the overall pool size (common factor, ±50% on a log scale), each market's pool by its uncertainty level, coverage (one level, 30% of the time), costs (±10%) and the evaluation rate (±20%), and reports how many scout-days move. Defaults: pool sizes proportional to each market's share of recorded signings (2020-21 to 2026) scaled to 1,000 prospects, and uncertainty from the thinness of the public record; these derive from public signing records, which show where clubs sign players, not where talent is. All other defaults are hypothetical.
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
