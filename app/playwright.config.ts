import { defineConfig, devices } from "@playwright/test";

// Local: tests the production build via `vite preview`.
// Production: E2E_BASE_URL=https://<host>/International-Scouting-Strategy-Lab/ npx playwright test
const external = process.env.E2E_BASE_URL;
const baseURL = external ?? "http://localhost:4317/International-Scouting-Strategy-Lab/";

export default defineConfig({
  testDir: "./e2e",
  timeout: 45_000,
  retries: external ? 1 : 0,
  reporter: [["list"]],
  use: { baseURL, trace: "off" },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } },
    { name: "mobile", use: { ...devices["Pixel 7"] } },
  ],
  webServer: external
    ? undefined
    : { command: "npm run preview", url: baseURL, reuseExistingServer: true, timeout: 60_000 },
});
