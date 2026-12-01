/** Types and cached loaders for the precomputed research outputs in /public/data. */

export interface Period {
  period_open_year: number;
  period_label: string;
  period_era: string;
  signings: number;
}

export interface Meta {
  generated: string;
  outcome_cutoff: string;
  transactions_through: string;
  signings: number;
  players: number;
  markets: number;
  birth_countries: number;
  organizations: number;
  disclosed_bonuses: number;
  periods: Period[];
  repo_url: string;
  report_url: string;
  report_pdf_url: string;
  coverage: {
    period_label: string;
    recorded_signings: number;
    debut_capture_rate: number | null;
    coverage_class: string;
    disclosed_bonuses: number;
    ranked_prospects_listed: number;
  }[];
  early_coverage: { debut_season: number; international_debutants: number; with_recorded_signing: number; capture_rate: number }[];
  scope_audit: { rule: string; excluded: number; remaining: number }[];
  tracker_matching: Record<string, number>;
  threshold_matching: Record<string, number>;
  bio_validation: { overlap: number; agree: number; agreement_rate: number };
  eligible: Record<string, number>;
  all_signings: number;
  models: { validation: string; model: string; n: number; events: number; brier: number; brier_skill: number; log_loss: number; auc: number }[];
  model_market_delta: Record<string, [number, number, number]>;
  pool_periods: number[];
}

export interface Finding {
  id: string;
  page: string;
  confidence: string;
  title: string;
  observed: string;
  why: string;
  next: string;
  denominator: string;
}

export interface MarketData {
  markets: string[];
  orgs: string[];
  orgNames: Record<string, string>;
  positions: string[];
  /** [year, market, org, position, days from opening, reported bonus|null, ranked, $300K-list period, country] */
  rows: [number, number, number, number, number, number | null, number, number, number][];
  countries: string[];
  pools: Record<string, Record<string, number>>;
  concentration: {
    market: string;
    signings: number;
    organizations: number;
    top3_org_share: number;
    org_hhi: number;
    hhi_random_benchmark: number;
  }[];
  bonus: {
    pool_share: {
      period_open_year: number;
      league_initial_pools: number;
      documented_bonuses: number;
      ranked_bonuses: number;
      documented_share_of_pools: number;
      ranked_share_of_pools: number;
    }[];
  };
  findings: Finding[];
}

export interface RateRow {
  events: number;
  n: number;
  rate: number;
  ci_low: number;
  ci_high: number;
  suppressed?: boolean;
}

export interface OutcomesData {
  funnel: Record<string, (RateRow & { milestone: string; label: string; horizon: number; cohorts: string })[]>;
  by_cohort: Record<string, (RateRow & { period_open_year: number; period_label: string })[]>;
  by_market: Record<string, (RateRow & { market: string })[]>;
  tiers: (RateRow & { outcome: string; bonus_group: string; median_bonus: number | null; periods: string })[];
  efficiency: { outcome: string; bonus_group: string; n: number; events: number; milestones_per_million: number; per_million_ci_low: number; per_million_ci_high: number; bonus_per_milestone: number }[];
  playing_time: {
    split: { pt_group: string; signings: number; mlb_players: number; playing_time: number; share_signings: number; share_playing_time: number }[];
    top10pct_share: number;
    mlb_players: number;
    signings: number;
  };
  examples: {
    mlbam_id: number;
    name: string;
    role: string;
    signed: string;
    birth_place: string;
    bonus_usd: number | null;
    bonus_source: string;
    bonus_url: string;
    highest_level: string;
    pathway_status: string;
    followup_seasons: number;
    outcome: string;
    note: string;
    player_url: string;
  }[];
  findings: Finding[];
}

export interface PlannerData {
  markets: {
    name: string;
    pool: number;
    coverage: "Limited" | "Moderate" | "Extensive";
    uncertainty: "Low" | "Medium" | "High";
    cost: number;
    lo: number;
    hi: number | null;
  }[];
  budget: number;
  r: number;
  beta: number;
  n_periods: number;
  context: {
    market: string;
    recorded_signings_2021_26: number;
    per_period: number;
    share_2021_26: number;
    aa_5?: { rate: number; low: number; high: number; n: number; suppressed: boolean };
    mlb_7?: { rate: number; low: number; high: number; n: number; suppressed: boolean };
    organizations?: number;
    top3_org_share?: number;
  }[];
  findings: Finding[];
}

export interface PlayersData {
  columns: string[];
  rows: [number, string, string, string, string, number, number | null, number, number, number | null, number, number][];
  levels: Record<string, string>;
  statuses: Record<string, string>;
  bonusStatuses: Record<string, string>;
}

const cache = new Map<string, Promise<unknown>>();

export function load<T>(name: string): Promise<T> {
  if (!cache.has(name)) {
    const url = `${import.meta.env.BASE_URL}data/${name}.json`;
    cache.set(
      name,
      fetch(url).then((r) => {
        if (!r.ok) throw new Error(`Could not load ${name} (${r.status})`);
        return r.json();
      }),
    );
  }
  return cache.get(name) as Promise<T>;
}
