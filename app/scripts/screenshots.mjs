// Capture full-page screenshots of every page at desktop, laptop and mobile widths.
// Usage: node scripts/screenshots.mjs <baseUrl> <outDir>
import { chromium } from "@playwright/test";
import { mkdirSync } from "node:fs";

const base = process.argv[2] ?? "http://localhost:4317/International-Scouting-Strategy-Lab/";
const out = process.argv[3] ?? "../reports/figures/app";
mkdirSync(out, { recursive: true });

const viewports = {
  desktop: { width: 1440, height: 900 },
  laptop: { width: 1280, height: 800 },
  mobile: { width: 390, height: 844 },
};
const pages = ["market", "outcomes", "planner", "methodology"];

const browser = await chromium.launch();
const errors = [];
for (const [name, vp] of Object.entries(viewports)) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: name === "mobile" ? 2 : 1 });
  const page = await ctx.newPage();
  page.on("console", (m) => m.type() === "error" && errors.push(`${name}: ${m.text()}`));
  page.on("pageerror", (e) => errors.push(`${name}: ${e.message}`));
  for (const p of pages) {
    await page.goto(`${base}#/${p}`, { waitUntil: "networkidle" });
    await page.waitForTimeout(900);
    await page.screenshot({ path: `${out}/${p}-${name}.png`, fullPage: true });
  }
  await ctx.close();
}
await browser.close();
console.log(errors.length ? `console errors:\n${errors.join("\n")}` : "no console errors");
