import { defineConfig, devices } from "@playwright/test";

const webToken = "playwright-web-token-0123456789";
const mcpToken = "playwright-mcp-token-0123456789";
const homeAssistantToken = "playwright-ha-token-0123456789";
const databasePath = `/tmp/tala-playwright-${Date.now()}.db`;

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  // Both projects share one SQLite-backed API server, so serialize browser flows.
  workers: 1,
  retries: 0,
  reporter: "list",
  expect: { timeout: 15_000 },
  use: {
    baseURL: "http://127.0.0.1:5173",
    trace: "retain-on-failure",
  },
  projects: [
    {
      name: "desktop-chromium",
      use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } },
    },
    {
      name: "pixel-9-xl",
      use: {
        ...devices["Pixel 7"],
        viewport: { width: 412, height: 915 },
      },
    },
  ],
  webServer: [
    {
      command:
        `env HABIT_LEDGER_DATABASE_URL=sqlite:///${databasePath} ` +
        `HABIT_LEDGER_WEB_ACCESS_TOKEN=${webToken} ` +
        `HABIT_LEDGER_MCP_BEARER_TOKEN=${mcpToken} ` +
        `HABIT_LEDGER_HOME_ASSISTANT_BEARER_TOKEN=${homeAssistantToken} ` +
        `HABIT_LEDGER_CORS_ORIGINS='["http://127.0.0.1:5173"]' ` +
        `HABIT_LEDGER_PROFILE_TIMEZONE=America/Chicago ` +
        `sh -c 'cd ../api && uv run alembic upgrade head && ` +
        `uv run uvicorn habit_ledger_api.main:app --host 127.0.0.1 --port 8000'`,
      url: "http://127.0.0.1:8000/health",
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command:
        `env VITE_API_BASE_URL=http://127.0.0.1:8000 ` +
        `VITE_API_TOKEN=${webToken} bun dev --host 127.0.0.1`,
      url: "http://127.0.0.1:5173",
      reuseExistingServer: false,
      timeout: 120_000,
    },
  ],
});
