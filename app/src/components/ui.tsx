import { useId, useState, type ReactNode } from "react";
import type { Finding } from "../lib/data";

export interface TableSpec {
  columns: string[];
  rows: (string | number)[][];
  numeric?: number[];
}

export function ChartCard(props: {
  title: string;
  sub?: ReactNode;
  tools?: ReactNode;
  caveat?: ReactNode;
  table?: TableSpec;
  children: ReactNode;
  id?: string;
}) {
  const [showTable, setShowTable] = useState(false);
  const headingId = useId();
  return (
    <section className="card" aria-labelledby={headingId} id={props.id}>
      <div className="card-head">
        <div>
          <h3 id={headingId}>{props.title}</h3>
          {props.sub && <p className="sub">{props.sub}</p>}
        </div>
        <div className="card-tools">
          {props.tools}
          {props.table && (
            <button type="button" className="linkish" aria-pressed={showTable} onClick={() => setShowTable((v) => !v)}>
              {showTable ? "Show chart" : "Show table"}
            </button>
          )}
        </div>
      </div>
      {showTable && props.table ? <DataTable spec={props.table} /> : props.children}
      {props.caveat && <p className="caveat">{props.caveat}</p>}
    </section>
  );
}

export function DataTable({ spec }: { spec: TableSpec }) {
  const numeric = new Set(spec.numeric ?? []);
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {spec.columns.map((c, i) => (
              <th key={c} className={numeric.has(i) ? "num" : undefined} scope="col">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {spec.rows.map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => (
                <td key={j} className={numeric.has(j) ? "num" : undefined}>
                  {v}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Segmented<T extends string>(props: {
  label: string;
  options: { value: T; label: string }[];
  value: T;
  onChange: (v: T) => void;
  small?: boolean;
}) {
  return (
    <div className={`seg${props.small ? " small" : ""}`} role="group" aria-label={props.label}>
      {props.options.map((o) => (
        <button key={o.value} type="button" aria-pressed={o.value === props.value} onClick={() => props.onChange(o.value)}>
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function Stat(props: { label: string; value: string; note?: string }) {
  return (
    <div className="stat">
      <div className="label">{props.label}</div>
      <div className="value">{props.value}</div>
      {props.note && <div className="note">{props.note}</div>}
    </div>
  );
}

export function FindingCard({ f }: { f: Finding }) {
  const hypo = f.confidence.startsWith("Hypothetical");
  return (
    <article className={`finding${hypo ? " hypothetical" : ""}`}>
      <div className="conf">{f.confidence}</div>
      <h4>{f.title}</h4>
      <p className="obs">{f.observed}</p>
      <p>
        <strong>Why it matters:</strong> {f.why}
      </p>
      <p>
        <strong>Next step:</strong> {f.next}
      </p>
    </article>
  );
}

export function Legend({ items }: { items: { label: string; color: string; kind?: "line" | "rect" }[] }) {
  return (
    <div className="legend" aria-hidden="true">
      {items.map((it) => (
        <span key={it.label}>
          {it.kind === "line" ? (
            <i className="key-line" style={{ borderColor: it.color }} />
          ) : (
            <i className="key-rect" style={{ background: it.color }} />
          )}
          {it.label}
        </span>
      ))}
    </div>
  );
}

export function Loading({ error }: { error?: string | null }) {
  return <p className="loading">{error ? `Could not load the research data: ${error}` : "Loading research data…"}</p>;
}
