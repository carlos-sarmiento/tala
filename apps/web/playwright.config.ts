import { defineConfig, devices } from "@playwright/test";

const mcpToken = "playwright-mcp-token-0123456789";
const stamp = Date.now();
const databasePath = `/tmp/tala-playwright-${stamp}.db`;
const configPath = `/tmp/tala-playwright-${stamp}.yaml`;

// The e2e suite runs with authentication ON. Trusting the loopback interface +
// local Host lets the browser (and Playwright) authenticate through the same
// trusted-proxy path production uses — no auth kill-switch. TALA_CONFIG points
// the API at this generated file.
const apiConfig = [
  `database_url: "sqlite:///${databasePath}"`,
  `cors_origins: ["http://127.0.0.1:5173"]`,
  `profile_timezone: "America/Chicago"`,
  `static_dir: null`,
  `auth:`,
  `  mcp_bearer_token: "${mcpToken}"`,
  `  trusted_proxies:`,
  `    - networks: ["127.0.0.1/32", "::1/128"]`,
  `      hosts: ["127.0.0.1", "localhost"]`,
  ``,
].join("\n");
// A single-quoted heredoc writes the YAML verbatim (no shell interpolation of
// its quotes or colons), avoiding Node-only encoders in this config file.
const writeConfig = `cat > ${configPath} <<'YAML'\n${apiConfig}YAML\n`;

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
        `${writeConfig}` +
        `export TALA_CONFIG=${configPath} && ` +
        `cd ../api && uv run alembic upgrade head && ` +
        `uv run tala-seed && ` +
        `uv run uvicorn tala_api.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers`,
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
