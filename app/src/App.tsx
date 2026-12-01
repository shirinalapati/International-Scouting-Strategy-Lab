import { lazy, Suspense } from "react";
import { Loading } from "./components/ui";
import type { Meta } from "./lib/data";
import { int } from "./lib/format";
import { useData, useRoute, type Route } from "./lib/hooks";
import MarketOverview from "./pages/MarketOverview";

const PlayerOutcomes = lazy(() => import("./pages/PlayerOutcomes"));
const ScoutingPlanner = lazy(() => import("./pages/ScoutingPlanner"));
const Methodology = lazy(() => import("./pages/Methodology"));

const TABS: { route: Route; label: string }[] = [
  { route: "market", label: "Market Overview" },
  { route: "outcomes", label: "Player Outcomes" },
  { route: "planner", label: "Scouting Planner" },
];

function fmtDate(iso: string) {
  const d = new Date(`${iso}T12:00:00`);
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

export default function App() {
  const route = useRoute();
  const { data: meta, error } = useData<Meta>("meta");
  return (
    <>
      <header className="site-header">
        <div className="shell">
          <div className="brand-row">
            <div className="brand">
              <h1>International Scouting Strategy Lab</h1>
              <p>Understanding international talent markets, player development, and scouting resource allocation.</p>
            </div>
            {meta && (
              <span className="data-chip" title="Coverage of the research data">
                <strong>{int(meta.signings)}</strong> recorded signings · through {fmtDate(meta.transactions_through)} · outcomes through 2026 season
              </span>
            )}
          </div>
          <nav className="nav-row" aria-label="Primary">
            <div className="tabs">
              {TABS.map((t) => (
                <a key={t.route} href={`#/${t.route}`} aria-current={route === t.route ? "page" : undefined}>
                  {t.label}
                </a>
              ))}
            </div>
            <a className="method-link" href="#/methodology" aria-current={route === "methodology" ? "page" : undefined}>
              Methodology &amp; sources
            </a>
          </nav>
        </div>
      </header>
      <main className="shell">
        {!meta ? (
          <Loading error={error} />
        ) : (
          <Suspense fallback={<Loading />}>
            {route === "market" && <MarketOverview meta={meta} />}
            {route === "outcomes" && <PlayerOutcomes />}
            {route === "planner" && <ScoutingPlanner />}
            {route === "methodology" && <Methodology meta={meta} />}
          </Suspense>
        )}
        {meta && (
          <footer className="site-footer">
            <span>Independent research using public data. Not affiliated with MLB or any club.</span>
            <span>
              <a href={meta.repo_url} target="_blank" rel="noreferrer">
                Source code
              </a>{" "}
              ·{" "}
              <a href={meta.report_url} target="_blank" rel="noreferrer">
                Research report
              </a>{" "}
              · <a href="#/methodology">Methodology</a>
            </span>
          </footer>
        )}
      </main>
    </>
  );
}
