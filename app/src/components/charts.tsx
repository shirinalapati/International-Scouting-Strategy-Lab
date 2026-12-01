/**
 * Small SVG chart components. Specs: bars <= 16px thick with a 4px rounded data end, 2px lines,
 * >= 8px markers with a 2px surface ring, hairline solid grid, values in text inks, a tooltip on
 * hover and keyboard focus for every mark, and no dual axes.
 */
import { scaleLinear } from "d3-scale";
import { useState, type ReactNode } from "react";
import { useWidth } from "../lib/hooks";

interface Tip {
  x: number;
  y: number;
  content: ReactNode;
}

function TooltipBox({ tip, width }: { tip: Tip | null; width: number }) {
  if (!tip) return null;
  const left = Math.min(Math.max(tip.x + 12, 4), Math.max(width - 250, 4));
  return (
    <div className="tooltip" role="status" style={{ left, top: Math.max(tip.y - 10, 0) }}>
      {tip.content}
    </div>
  );
}

function roundedBar(x0: number, x1: number, yMid: number, h: number, r = 4): string {
  const w = Math.max(x1 - x0, 0);
  const rr = Math.min(r, w, h / 2);
  const y = yMid - h / 2;
  if (w <= 0) return "";
  return `M${x0},${y} H${x0 + w - rr} Q${x0 + w},${y} ${x0 + w},${y + rr} V${y + h - rr} Q${x0 + w},${y + h} ${x0 + w - rr},${y + h} H${x0} Z`;
}

/** Fit a label into `width` pixels (approx. 6.4px per character at 12px); full text stays in aria/tooltip. */
export function fitLabel(label: string, width: number): string {
  const maxChars = Math.max(Math.floor((width - 10) / 6.4), 4);
  return label.length <= maxChars ? label : `${label.slice(0, maxChars - 1).trimEnd()}…`;
}

/** Split a label into at most two lines of `maxChars`; null when no single break makes it fit. */
export function twoLines(label: string, maxChars: number): [string, string] | null {
  const words = label.split(" ");
  for (let i = words.length - 1; i > 0; i--) {
    const a = words.slice(0, i).join(" ");
    const b = words.slice(i).join(" ");
    if (a.length <= maxChars && b.length <= maxChars) return [a, b];
  }
  return null;
}

/** Right-aligned row label: one line if it fits, two lines if one break makes it fit, else truncated. */
function RowLabel({ label, x, y, width }: { label: string; x: number; y: number; width: number }) {
  const maxChars = Math.max(Math.floor((width - 10) / 6.4), 4);
  const split = label.length > maxChars ? twoLines(label, maxChars) : null;
  if (!split) {
    return (
      <text x={x} y={y + 4} textAnchor="end">
        {fitLabel(label, width)}
      </text>
    );
  }
  return (
    <text x={x} y={y - 2} textAnchor="end">
      <tspan x={x}>{split[0]}</tspan>
      <tspan x={x} dy={13}>
        {split[1]}
      </tspan>
    </text>
  );
}

/** Axis title lines: one line if it fits the chart width (~6.3px per character at 12px), otherwise two. */
export function axisLines(label: string | undefined, width: number): string[] {
  if (!label) return [];
  const maxChars = Math.max(Math.floor((width - 8) / 6.3), 8);
  if (label.length <= maxChars) return [label];
  return twoLines(label, maxChars) ?? [label];
}

/** Axis title centered under the plot but shifted, if needed, so every line stays inside the chart. */
function AxisTitle({ lines, cx, width, bottom }: { lines: string[]; cx: number; width: number; bottom: number }) {
  return (
    <>
      {lines.map((line, i) => {
        const half = (line.length * 6.3) / 2;
        const xPos = Math.max(Math.min(cx, width - half - 4), half + 4);
        return (
          <text key={i} x={xPos} y={bottom - (lines.length - 1 - i) * 14} textAnchor="middle">
            {line}
          </text>
        );
      })}
    </>
  );
}

function niceTicks(max: number, count = 4): number[] {
  return scaleLinear().domain([0, max]).nice(count).ticks(count);
}

/** Which tick labels to draw: the first and last always, in-between ones only where labels have room. */
export function tickLabelShown(i: number, ticks: number[], plotWidth: number, fmt: (v: number) => string): boolean {
  const n = ticks.length;
  if (n <= 2 || i === 0 || i === n - 1) return true;
  const need = Math.max(...ticks.map((t) => fmt(t).length)) * 6.6 + 10;
  const k = Math.max(1, Math.ceil(need / (plotWidth / (n - 1))));
  return i % k === 0 && n - 1 - i >= k;
}

/** Fewer axis ticks on narrow plots so labels never collide (~70px per tick label). */
function tickCount(plotWidth: number): number {
  return Math.max(2, Math.min(5, Math.floor(plotWidth / 70)));
}

export interface BarRow {
  key: string;
  label: string;
  value: number;
  display: string;
  color?: string;
  lo?: number;
  hi?: number;
  /** Optional per-row reference value drawn as a short vertical tick (e.g. a random benchmark). */
  tick?: number;
  tooltip: ReactNode;
  aria: string;
}

export function HBars(props: {
  rows: BarRow[];
  max?: number;
  tickFormat: (v: number) => string;
  rowHeight?: number;
  labelWidth?: number;
  refLine?: { value: number; label: string };
  axisLabel?: string;
}) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [tip, setTip] = useState<Tip | null>(null);
  const rowH = props.rowHeight ?? 30;
  const longest = Math.max(...props.rows.map((r) => r.label.length), 4);
  const labelW = props.labelWidth ?? Math.min(Math.max(longest * 6.6 + 10, 70), width < 480 ? 120 : 190);
  const valueW = Math.min(Math.max(...props.rows.map((r) => r.display.length), 3) * 7 + 12, 130);
  const top = 4;
  const titleLines = axisLines(props.axisLabel, width);
  const axisH = 24 + 14 * titleLines.length;
  const h = props.rows.length * rowH + top + axisH;
  const dataMax = Math.max(props.max ?? 0, ...props.rows.map((r) => Math.max(r.hi ?? r.value, r.value, r.tick ?? 0)), 1e-9);
  const ticks = niceTicks(dataMax, tickCount(width - valueW - labelW));
  const x = scaleLinear().domain([0, ticks[ticks.length - 1]]).range([labelW, Math.max(width - valueW, labelW + 40)]);
  return (
    <div className="chart" ref={ref} onPointerLeave={() => setTip(null)}>
      <svg width={width} height={h} role="img" aria-label={props.rows.map((r) => r.aria).join("; ")}>
        {ticks.map((t, i) => (
          <g key={t}>
            <line className="gridline" x1={x(t)} x2={x(t)} y1={top} y2={h - axisH} />
            {tickLabelShown(i, ticks, x.range()[1] - x.range()[0], props.tickFormat) && (
              <text className="tick" x={x(t)} y={h - axisH + 15} textAnchor="middle">
                {props.tickFormat(t)}
              </text>
            )}
          </g>
        ))}
        <line className="axisline" x1={labelW} x2={labelW} y1={top} y2={h - axisH} />
        {props.refLine && (
          <g>
            <line x1={x(props.refLine.value)} x2={x(props.refLine.value)} y1={top} y2={h - axisH} stroke="var(--ink-2)" strokeWidth={1} />
            <text x={x(props.refLine.value) + 4} y={top + 10} fontSize={11}>
              {props.refLine.label}
            </text>
          </g>
        )}
        {props.rows.map((r, i) => {
          const yMid = top + i * rowH + rowH / 2;
          const show = (cx: number) => setTip({ x: cx, y: yMid, content: r.tooltip });
          return (
            <g
              key={r.key}
              className="row"
              tabIndex={0}
              aria-label={r.aria}
              onFocus={() => show(x(r.value))}
              onBlur={() => setTip(null)}
              onPointerMove={(e) => show(e.nativeEvent.offsetX)}
            >
              <rect className="hit hitbox" x={0} y={yMid - rowH / 2} width={width} height={rowH} fill="transparent" />
              <RowLabel label={r.label} x={labelW - 8} y={yMid} width={labelW} />
              <path className="mark" d={roundedBar(x(0), x(r.value), yMid, 16)} fill={r.color ?? "var(--accent)"} />
              {r.tick !== undefined && (
                <line x1={x(r.tick)} x2={x(r.tick)} y1={yMid - 11} y2={yMid + 11} stroke="var(--ink-2)" strokeWidth={2} />
              )}
              {r.lo !== undefined && r.hi !== undefined && (
                <g stroke="var(--ink-2)" strokeWidth={1.25}>
                  <line x1={x(r.lo)} x2={x(r.hi)} y1={yMid} y2={yMid} />
                  <line x1={x(r.lo)} x2={x(r.lo)} y1={yMid - 4} y2={yMid + 4} />
                  <line x1={x(r.hi)} x2={x(r.hi)} y1={yMid - 4} y2={yMid + 4} />
                </g>
              )}
              <text className="val" x={x(Math.max(r.value, r.hi ?? 0, r.tick ?? 0)) + 6} y={yMid + 4}>
                {r.display}
              </text>
            </g>
          );
        })}
        <AxisTitle lines={titleLines} cx={(labelW + width - valueW) / 2} width={width} bottom={h - 4} />
      </svg>
      <TooltipBox tip={tip} width={width} />
    </div>
  );
}

export interface DotRow {
  key: string;
  label: string;
  value: number;
  lo: number;
  hi: number;
  display: string;
  tooltip: ReactNode;
  aria: string;
  color?: string;
  /** Optional second estimate drawn as an open circle (e.g. an alternative convention). */
  alt?: number;
}

export function DotIntervals(props: { rows: DotRow[]; tickFormat: (v: number) => string; axisLabel?: string; max?: number }) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [tip, setTip] = useState<Tip | null>(null);
  const rowH = 30;
  const longest = Math.max(...props.rows.map((r) => r.label.length), 4);
  const labelW = Math.min(Math.max(longest * 6.6 + 10, 70), width < 480 ? 130 : 220);
  const valueW = Math.min(Math.max(...props.rows.map((r) => r.display.length), 3) * 7 + 14, 130);
  const top = 4;
  const titleLines = axisLines(props.axisLabel, width);
  const axisH = 24 + 14 * titleLines.length;
  const h = props.rows.length * rowH + top + axisH;
  const ticks = niceTicks(Math.max(props.max ?? 0, ...props.rows.map((r) => Math.max(r.hi, r.alt ?? 0)), 1e-9), tickCount(width - valueW - labelW));
  const x = scaleLinear().domain([0, ticks[ticks.length - 1]]).range([labelW, Math.max(width - valueW, labelW + 40)]);
  return (
    <div className="chart" ref={ref} onPointerLeave={() => setTip(null)}>
      <svg width={width} height={h} role="img" aria-label={props.rows.map((r) => r.aria).join("; ")}>
        {ticks.map((t, i) => (
          <g key={t}>
            <line className="gridline" x1={x(t)} x2={x(t)} y1={top} y2={h - axisH} />
            {tickLabelShown(i, ticks, x.range()[1] - x.range()[0], props.tickFormat) && (
              <text className="tick" x={x(t)} y={h - axisH + 15} textAnchor="middle">
                {props.tickFormat(t)}
              </text>
            )}
          </g>
        ))}
        {props.rows.map((r, i) => {
          const yMid = top + i * rowH + rowH / 2;
          const show = (cx: number) => setTip({ x: cx, y: yMid, content: r.tooltip });
          return (
            <g key={r.key} className="row" tabIndex={0} aria-label={r.aria} onFocus={() => show(x(r.value))} onBlur={() => setTip(null)} onPointerMove={(e) => show(e.nativeEvent.offsetX)}>
              <rect className="hit hitbox" x={0} y={yMid - rowH / 2} width={width} height={rowH} fill="transparent" />
              <RowLabel label={r.label} x={labelW - 8} y={yMid} width={labelW} />
              <line x1={x(r.lo)} x2={x(r.hi)} y1={yMid} y2={yMid} stroke="var(--axis)" strokeWidth={3} strokeLinecap="round" />
              {r.alt !== undefined && (
                <circle cx={x(r.alt)} cy={yMid} r={4.5} fill="var(--surface)" stroke="var(--ink-2)" strokeWidth={2} />
              )}
              <circle className="mark" cx={x(r.value)} cy={yMid} r={5.5} fill={r.color ?? "var(--accent)"} stroke="var(--surface)" strokeWidth={2} />
              <text className="val" x={Math.max(x(r.hi), x(r.value), x(r.alt ?? 0)) + 8} y={yMid + 4}>
                {r.display}
              </text>
            </g>
          );
        })}
        <AxisTitle lines={titleLines} cx={(labelW + width - valueW) / 2} width={width} bottom={h - 4} />
      </svg>
      <TooltipBox tip={tip} width={width} />
    </div>
  );
}

export interface Series {
  name: string;
  color: string;
  points: { x: number; y: number }[];
}

/** Multi-series line (or step) chart with a crosshair tooltip that lists every series at the x. */
export function Lines(props: {
  series: Series[];
  xTicks: { value: number; label: string }[];
  xLabel: (x: number) => string;
  yFormat: (v: number) => string;
  yMax?: number;
  step?: boolean;
  height?: number;
  axisLabel?: string;
  endLabels?: boolean;
}) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [hoverX, setHoverX] = useState<number | null>(null);
  const h = props.height ?? 240;
  const titleLines = axisLines(props.axisLabel, width);
  const m = { l: 44, r: props.endLabels && width > 520 ? 120 : 14, t: 8, b: 28 + 14 * titleLines.length };
  const allX = props.series.flatMap((s) => s.points.map((p) => p.x));
  const xmin = Math.min(...allX);
  const xmax = Math.max(...allX);
  const yTop = props.yMax ?? Math.max(...props.series.flatMap((s) => s.points.map((p) => p.y)), 1e-9);
  const yTicks = niceTicks(yTop, 4);
  const x = scaleLinear().domain([xmin, xmax]).range([m.l, width - m.r]);
  const y = scaleLinear().domain([0, yTicks[yTicks.length - 1]]).range([h - m.b, m.t]);
  const path = (pts: { x: number; y: number }[]) =>
    pts
      .map((p, i) => {
        if (i === 0) return `M${x(p.x)},${y(p.y)}`;
        return props.step ? `H${x(p.x)} V${y(p.y)}` : `L${x(p.x)},${y(p.y)}`;
      })
      .join(" ");
  const xs = Array.from(new Set(allX)).sort((a, b) => a - b);
  const nearest = (px: number) => {
    const v = x.invert(px);
    return xs.reduce((best, c) => (Math.abs(c - v) < Math.abs(best - v) ? c : best), xs[0]);
  };
  const valueAt = (s: Series, xv: number) => {
    if (props.step) {
      let val = s.points[0]?.y ?? 0;
      for (const p of s.points) if (p.x <= xv) val = p.y;
      return val;
    }
    return s.points.find((p) => p.x === xv)?.y;
  };
  const tipX = hoverX === null ? null : x(hoverX);
  return (
    <div
      className="chart"
      ref={ref}
      onPointerMove={(e) => setHoverX(nearest(e.nativeEvent.offsetX))}
      onPointerLeave={() => setHoverX(null)}
      tabIndex={0}
      aria-label="Chart: use the left and right arrow keys to read values"
      onKeyDown={(e) => {
        if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
        const i = hoverX === null ? 0 : xs.indexOf(hoverX) + (e.key === "ArrowRight" ? 1 : -1);
        setHoverX(xs[Math.min(Math.max(i, 0), xs.length - 1)]);
      }}
      onBlur={() => setHoverX(null)}
    >
      <svg width={width} height={h} role="img" aria-label={props.series.map((s) => s.name).join(", ")}>
        {yTicks.map((t) => (
          <g key={t}>
            <line className="gridline" x1={m.l} x2={width - m.r} y1={y(t)} y2={y(t)} />
            <text className="tick" x={m.l - 6} y={y(t) + 4} textAnchor="end">
              {props.yFormat(t)}
            </text>
          </g>
        ))}
        <line className="axisline" x1={m.l} x2={width - m.r} y1={h - m.b} y2={h - m.b} />
        {props.xTicks.map((t) => (
          <text key={t.value} className="tick" x={x(t.value)} y={h - m.b + 16} textAnchor="middle">
            {t.label}
          </text>
        ))}
        {props.series.map((s) => (
          <path key={s.name} d={path(s.points)} fill="none" stroke={s.color} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
        ))}
        {props.endLabels &&
          width > 520 &&
          props.series.map((s) => {
            const last = s.points[s.points.length - 1];
            return (
              <text key={s.name} x={x(last.x) + 8} y={y(last.y) + 4}>
                {s.name}
              </text>
            );
          })}
        {tipX !== null && (
          <g>
            <line x1={tipX} x2={tipX} y1={m.t} y2={h - m.b} stroke="var(--ink-3)" strokeWidth={1} />
            {props.series.map((s) => {
              const v = valueAt(s, hoverX as number);
              return v === undefined ? null : <circle key={s.name} cx={tipX} cy={y(v)} r={4.5} fill={s.color} stroke="var(--surface)" strokeWidth={2} />;
            })}
          </g>
        )}
        <AxisTitle lines={titleLines} cx={(m.l + width - m.r) / 2} width={width} bottom={h - 6} />
      </svg>
      {hoverX !== null && (
        <TooltipBox
          width={width}
          tip={{
            x: tipX as number,
            y: m.t + 10,
            content: (
              <div>
                <div className="tt-title">{props.xLabel(hoverX)}</div>
                {props.series.map((s) => {
                  const v = valueAt(s, hoverX);
                  return (
                    <div className="tt-row" key={s.name}>
                      <i className="key-line" style={{ borderColor: s.color }} />
                      <span className="tt-value">{v === undefined ? "–" : props.yFormat(v)}</span>
                      <span>{s.name}</span>
                    </div>
                  );
                })}
              </div>
            ),
          }}
        />
      )}
    </div>
  );
}

export interface AllocRow {
  key: string;
  label: string;
  days: number;
  equal: number;
  p10?: number;
  p90?: number;
  tooltip: ReactNode;
  aria: string;
}

/** Planner allocation: bars = selected strategy, tick = equal split, line = 10th-90th percentile. */
export function AllocationChart({ rows, max }: { rows: AllocRow[]; max: number }) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [tip, setTip] = useState<Tip | null>(null);
  const rowH = 34;
  const labelW = width < 480 ? 104 : 140;
  const valueW = 64;
  const top = 4;
  const axisH = 36;
  const h = rows.length * rowH + top + axisH;
  const ticks = niceTicks(Math.max(max, 1));
  const x = scaleLinear().domain([0, ticks[ticks.length - 1]]).range([labelW, Math.max(width - valueW, labelW + 40)]);
  return (
    <div className="chart" ref={ref} onPointerLeave={() => setTip(null)}>
      <svg width={width} height={h} role="img" aria-label={rows.map((r) => r.aria).join("; ")}>
        {ticks.map((t) => (
          <g key={t}>
            <line className="gridline" x1={x(t)} x2={x(t)} y1={top} y2={h - axisH} />
            <text className="tick" x={x(t)} y={h - axisH + 15} textAnchor="middle">
              {t}
            </text>
          </g>
        ))}
        {rows.map((r, i) => {
          const yMid = top + i * rowH + rowH / 2;
          const show = (cx: number) => setTip({ x: cx, y: yMid, content: r.tooltip });
          return (
            <g key={r.key} className="row" tabIndex={0} aria-label={r.aria} onFocus={() => show(x(r.days))} onBlur={() => setTip(null)} onPointerMove={(e) => show(e.nativeEvent.offsetX)}>
              <rect className="hit hitbox" x={0} y={yMid - rowH / 2} width={width} height={rowH} fill="transparent" />
              <RowLabel label={r.label} x={labelW - 8} y={yMid} width={labelW} />
              <path className="mark" d={roundedBar(x(0), x(r.days), yMid, 16)} fill="var(--accent)" />
              {r.p10 !== undefined && r.p90 !== undefined && (
                <line x1={x(r.p10)} x2={x(r.p90)} y1={yMid} y2={yMid} stroke="var(--ink)" strokeOpacity={0.55} strokeWidth={2} strokeLinecap="round" />
              )}
              <line x1={x(r.equal)} x2={x(r.equal)} y1={yMid - 11} y2={yMid + 11} stroke="var(--ink-2)" strokeWidth={2} />
              <text className="val" x={x(Math.max(r.days, r.p90 ?? 0, r.equal)) + 8} y={yMid + 4}>
                {r.days}
              </text>
            </g>
          );
        })}
        <text x={(labelW + width - valueW) / 2} y={h - 4} textAnchor="middle">
          Scout-days allocated
        </text>
      </svg>
      <TooltipBox tip={tip} width={width} />
    </div>
  );
}
