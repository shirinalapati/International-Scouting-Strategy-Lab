// Print a standalone HTML rendering of the research report to PDF with headless Chromium.
// Usage: node scripts/report_pdf.mjs <input.html> <output.pdf>
import { chromium } from "@playwright/test";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";

const [input, output] = process.argv.slice(2);
if (!input || !output) {
  console.error("usage: node scripts/report_pdf.mjs <input.html> <output.pdf>");
  process.exit(1);
}
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(pathToFileURL(resolve(input)).href, { waitUntil: "load" });
await page.pdf({
  path: output,
  format: "Letter",
  printBackground: true,
  margin: { top: "0.7in", bottom: "0.7in", left: "0.7in", right: "0.7in" },
  displayHeaderFooter: true,
  headerTemplate: "<span></span>",
  footerTemplate:
    '<div style="font-size:8px;color:#7c8187;width:100%;text-align:center;font-family:Helvetica,Arial,sans-serif">International Scouting Strategy Lab · <span class="pageNumber"></span> / <span class="totalPages"></span></div>',
});
await browser.close();
console.log(`wrote ${output}`);
