export const pct = (x: number | null | undefined, digits = 0) =>
  x === null || x === undefined || Number.isNaN(x) ? "–" : `${(x * 100).toFixed(digits)}%`;

export const int = (x: number | null | undefined) =>
  x === null || x === undefined || Number.isNaN(x) ? "–" : Math.round(x).toLocaleString("en-US");

export function money(x: number | null | undefined, digits = 1): string {
  if (x === null || x === undefined || Number.isNaN(x)) return "–";
  if (Math.abs(x) >= 1e6) {
    const s = (x / 1e6).toFixed(digits);
    return `$${s.includes(".") ? s.replace(/0+$/, "").replace(/\.$/, "") : s}M`;
  }
  if (Math.abs(x) >= 1e3) return `$${Math.round(x / 1e3)}K`;
  return `$${Math.round(x)}`;
}

export const moneyFull = (x: number | null | undefined) =>
  x === null || x === undefined ? "Not reported" : `$${Math.round(x).toLocaleString("en-US")}`;

export function periodLabel(year: number): string {
  if (year <= 2019) return `${year}-${String(year + 1).slice(2)}`;
  if (year === 2021) return "2020-21";
  if (year === 2022) return "2021-22";
  return String(year);
}

export const ciText = (lo: number, hi: number, digits = 0) => `95% interval ${pct(lo, digits)}–${pct(hi, digits)}`;

/** Share label that never shows a small non-zero share as 0%. */
export function share(x: number): string {
  if (x > 0 && x < 0.005) return "<1%";
  return pct(x);
}
