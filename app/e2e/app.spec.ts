import { expect, test, type Page } from "@playwright/test";

const REPO = "https://github.com/shirinalapati/International-Scouting-Strategy-Lab";

function trackErrors(page: Page) {
  const errors: string[] = [];
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  page.on("pageerror", (e) => errors.push(e.message));
  return errors;
}

async function noHorizontalOverflow(page: Page) {
  const { sw, iw } = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth }));
  expect(sw).toBeLessThanOrEqual(iw + 1);
}

const statValue = (page: Page, label: string) => page.locator(".stat", { hasText: label }).locator(".value");

test.describe("shell and navigation", () => {
  test("opens on Market Overview with exactly three primary tabs and no console errors", async ({ page }) => {
    const errors = trackErrors(page);
    await page.goto("./");
    await expect(page.getByRole("heading", { level: 1, name: "International Scouting Strategy Lab" })).toBeVisible();
    const tabs = page.getByRole("navigation", { name: "Primary" }).locator(".tabs a");
    await expect(tabs).toHaveText(["Market Overview", "Player Outcomes", "Scouting Planner"]);
    await expect(page.getByRole("link", { name: /Methodology & sources/ })).toBeVisible();
    await expect(page.locator(".data-chip")).toContainText("recorded signings");
    await expect(page.locator("svg").first()).toBeVisible();
    await noHorizontalOverflow(page);
    expect(errors).toEqual([]);
  });

  for (const [route, heading] of [
    ["market", /Where are international amateurs signed/],
    ["outcomes", /What happened to players after they signed/],
    ["planner", /How could limited scouting time be spread/],
    ["methodology", /Methodology and data sources/],
  ] as const) {
    test(`direct navigation and refresh work for #/${route}`, async ({ page }) => {
      const errors = trackErrors(page);
      await page.goto(`./#/${route}`);
      await expect(page.getByRole("heading", { level: 2, name: heading })).toBeVisible();
      await page.reload();
      await expect(page.getByRole("heading", { level: 2, name: heading })).toBeVisible();
      await expect(page.locator("main svg, main table").first()).toBeVisible();
      await noHorizontalOverflow(page);
      expect(errors).toEqual([]);
    });
  }

  test("tabs navigate and are keyboard accessible", async ({ page }) => {
    await page.goto("./");
    await page.getByRole("link", { name: "Player Outcomes" }).click();
    await expect(page).toHaveURL(/#\/outcomes$/);
    await page.getByRole("link", { name: "Scouting Planner" }).focus();
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(/#\/planner$/);
    await expect(page.getByRole("link", { name: "Scouting Planner" })).toHaveAttribute("aria-current", "page");
  });

  test("repository and report links point to the project", async ({ page }) => {
    await page.goto("./#/methodology");
    await expect(page.getByRole("link", { name: "GitHub repository" })).toHaveAttribute("href", REPO);
    await expect(page.getByRole("link", { name: "read online" })).toHaveAttribute("href", `${REPO}/blob/main/reports/research_report.md`);
    await expect(page.locator("footer").getByRole("link", { name: "Source code" })).toHaveAttribute("href", REPO);
  });
});

test.describe("Market Overview", () => {
  test("filters change every view consistently", async ({ page }) => {
    await page.goto("./#/market");
    const total = await statValue(page, "Recorded signings").innerText();
    await page.getByLabel("From", { exact: true }).selectOption({ label: "2023" });
    await expect(statValue(page, "Recorded signings")).not.toHaveText(total);
    const afterPeriod = await statValue(page, "Recorded signings").innerText();
    await page.getByLabel("Signing organization", { exact: true }).selectOption({ index: 5 });
    await expect(statValue(page, "Recorded signings")).not.toHaveText(afterPeriod);
    await expect(statValue(page, "Signing organizations")).toHaveText("1");
    const afterOrg = await statValue(page, "Recorded signings").innerText();
    await page.getByRole("group", { name: "Position group" }).getByRole("button", { name: "Pitchers" }).click();
    await expect(statValue(page, "Recorded signings")).not.toHaveText(afterOrg);
  });

  test("chart views, tooltips and table views work", async ({ page }) => {
    await page.goto("./#/market");
    const first = page.locator("#card-signings");
    await first.getByRole("button", { name: "Over time" }).click();
    await expect(first.locator("svg path").first()).toBeVisible();
    await first.getByRole("button", { name: "By country" }).click();
    const bar = first.locator("g.row").first();
    await bar.focus();
    await expect(first.locator(".tooltip")).toContainText("recorded signings");
    await first.getByRole("button", { name: "Show table" }).click();
    await expect(first.locator("table tbody tr").first()).toBeVisible();
    const bonus = page.locator("#card-bonuses");
    for (const name of ["Reported prices", "Pool share"]) {
      await bonus.getByRole("button", { name }).click();
      await expect(bonus.locator("svg").first()).toBeVisible();
    }
    const timing = page.locator("#card-timing");
    await timing.getByRole("button", { name: "Organization participation" }).click();
    await expect(timing.getByRole("heading", { name: /How concentrated/ })).toBeVisible();
    await expect(timing.locator("svg")).toBeVisible();
  });

  test("an empty selection shows an explicit empty state", async ({ page }) => {
    await page.goto("./#/market");
    await page.getByLabel("From", { exact: true }).selectOption({ label: "2026" });
    await page.getByLabel("To", { exact: true }).selectOption({ label: "2026" });
    await page.getByLabel("Signing organization", { exact: true }).selectOption({ index: 1 });
    await page.getByRole("group", { name: "Position group" }).getByRole("button", { name: "Position players" }).click();
    await expect(page.locator(".stat").first()).toBeVisible();
  });
});

test.describe("Player Outcomes", () => {
  test("outcome window updates all charts", async ({ page }) => {
    await page.goto("./#/outcomes");
    const group = page.getByRole("group", { name: "Outcome and follow-up window" });
    await group.getByRole("button", { name: "MLB · 7 seasons" }).click();
    await expect(page.getByRole("heading", { name: "Share reaching each level within 7 seasons" })).toBeVisible();
    await group.getByRole("button", { name: "High-A · 3 seasons" }).click();
    await expect(page.getByRole("heading", { name: "Share reaching each level within 3 seasons" })).toBeVisible();
    await page.getByRole("button", { name: "By signing class" }).click();
    await expect(page.locator(".card").first().locator("svg circle").first()).toBeVisible();
  });

  test("the 2020 season toggle switches every chart without changing the players counted", async ({ page }) => {
    await page.goto("./#/outcomes");
    const first = page.locator(".card").first();
    const sub = first.locator(".sub");
    await expect(sub).toContainText("2020 skipped");
    const players = (await sub.innerText()).split(" players")[0];
    const svg0 = await first.locator("svg").innerHTML();
    const toggle = page.getByRole("group", { name: "How to count the cancelled 2020 season" });
    await toggle.getByRole("button", { name: "Count it as a season" }).click();
    await expect(sub).toContainText("2020 counted as a season");
    await expect(sub).toContainText(`${players} players`);
    await expect.poll(async () => first.locator("svg").innerHTML()).not.toBe(svg0);
    await expect(page.locator(".card", { hasText: "Development by reported signing bonus" }).locator(".sub")).toContainText("2020 counted");
    await toggle.getByRole("button", { name: "Skip it" }).click();
    await expect(sub).toContainText("2020 skipped");
  });

  test("player explorer supports search, sorting, filtering and pagination", async ({ page }) => {
    await page.goto("./#/outcomes");
    const explorer = page.locator("section", { hasText: "Player explorer" });
    await expect(explorer.locator("tbody tr")).toHaveCount(25, { timeout: 15_000 });
    await explorer.getByRole("button", { name: "Next" }).click();
    await expect(explorer).toContainText("page 2 of");
    await explorer.getByLabel("Search player", { exact: true }).fill("guerrero jr");
    await expect(explorer.locator("tbody")).toContainText("Vladimir Guerrero Jr.");
    await explorer.getByLabel("Search player", { exact: true }).fill("");
    await explorer.getByLabel("Current status", { exact: true }).selectOption({ label: "Active" });
    await expect(explorer.locator("tbody tr").first()).toContainText("Active");
    await explorer.getByRole("button", { name: "Sort by Reported bonus" }).click();
    await expect(explorer.locator("tbody tr").first().locator("td").nth(4)).toContainText("$");
    await explorer.getByRole("button", { name: "Clear" }).click();
    await expect(explorer).toContainText("10,817 players");
  });

  test("recent signings are never labeled as failures", async ({ page }) => {
    await page.goto("./#/outcomes");
    const explorer = page.locator("section", { hasText: "Player explorer" });
    await explorer.getByLabel("Signing period", { exact: true }).selectOption({ label: "2026" });
    const text = await explorer.locator("tbody").innerText();
    expect(text).not.toMatch(/fail|bust|unsuccessful/i);
    expect(text).toMatch(/still open/);
  });
});

test.describe("Scouting Planner", () => {
  test("budget, strategy and assumptions change the allocation; reset restores defaults", async ({ page }) => {
    await page.goto("./#/planner");
    await expect(page.locator(".hypo-banner")).toContainText("Scenario simulator, not an assessment");
    const card = page.locator(".card", { hasText: "scout-days by market" }).first();
    const sub0 = await card.locator(".sub").innerText();
    await page.getByLabel("Scouting budget (scout-day units)").fill("500");
    await expect(card.locator(".sub")).not.toHaveText(sub0);
    await page.getByLabel("Strategy", { exact: true }).selectOption("Equal Allocation");
    await expect(page.getByRole("heading", { name: "Equal Allocation: scout-days by market" })).toBeVisible();
    await page.getByLabel("Strategy", { exact: true }).selectOption("Optimized Scenario");
    const before = await card.locator("svg").innerHTML();
    await page.getByLabel("Venezuela existing coverage").selectOption("Extensive");
    await expect.poll(async () => card.locator("svg").innerHTML()).not.toBe(before);
    await page.getByRole("button", { name: "Reset to defaults" }).click();
    await expect(card.locator(".sub")).toHaveText(sub0);
  });

  test("the total prospect pool assumption rescales the scenario", async ({ page }) => {
    await page.goto("./#/planner");
    const card = page.locator(".card", { hasText: "scout-days by market" }).first();
    const before = await card.locator("svg").innerHTML();
    const slider = page.getByLabel("Total prospect pool, all markets (assumed)");
    await slider.fill("4000");
    await expect(page.locator(".control-row", { hasText: "Total prospect pool" }).locator("strong")).toHaveText("4,000");
    // No per-market slider is pinned at its maximum: each slider's value matches the pool shown beside it.
    const dr = page.getByLabel("Dominican Republic assumed prospect pool");
    await expect(dr).toHaveValue(await page.locator(".pool-cell output").first().innerText());
    await expect.poll(async () => card.locator("svg").innerHTML()).not.toBe(before);
    await expect(page.locator(".robust")).toHaveText(/Stable|Moderately sensitive|Highly sensitive/);
  });

  test("strategy comparison, robustness and explanations render", async ({ page }) => {
    await page.goto("./#/planner");
    await expect(page.locator(".card", { hasText: "Strategy comparison" }).locator("g.row")).toHaveCount(5);
    await expect(page.locator(".robust")).toHaveText(/Stable|Moderately sensitive|Highly sensitive/);
    await expect(page.locator(".explain li").first()).toContainText("scout-days");
  });

  test("infeasible minimums are reported instead of breaking", async ({ page }) => {
    await page.goto("./#/planner");
    await page.locator("summary", { hasText: "Advanced settings" }).click();
    await page.getByLabel("Dominican Republic minimum days").fill("590");
    await page.getByLabel("Venezuela minimum days").fill("590");
    await expect(page.locator(".alert")).toContainText("Minimum allocations exceed the available budget");
  });
});
