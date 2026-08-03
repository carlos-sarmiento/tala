import { defineConfig, devices } from "@playwright/test";

const proxyToken = "playwright-proxy-token-0123456789";
const mcpToken = "playwright-mcp-token-0123456789";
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
        `env TALA_DATABASE_URL=sqlite:///${databasePath} ` +
        `TALA_DISABLE_AUTH=true ` +
        `TALA_PROXY_BEARER_TOKEN=${proxyToken} ` +
        `TALA_MCP_BEARER_TOKEN=${mcpToken} ` +
        `TALA_CORS_ORIGINS='["http://127.0.0.1:5173"]' ` +
        `TALA_PROFILE_TIMEZONE=America/Chicago ` +
        `sh -c 'cd ../api && uv run alembic upgrade head && ` +
        `uv run tala-seed && ` +
        `uv run uvicorn tala_api.main:app --host 127.0.0.1 --port 8000'`,
      url: "http://127.0.0.1:8000/health",
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: `env VITE_API_BASE_URL=http://127.0.0.1:8000 bun dev --host 127.0.0.1`,
      url: "http://127.0.0.1:5173",
      reuseExistingServer: false,
      timeout: 120_000,
    },
  ],
});
