import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { formatDateRange, presetDateRange } from "../src/dateRanges";

test("desktop timeline edits and skips a numeric value in place", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== "desktop-chromium", "desktop interaction");
  await page.goto("/");

  await expect(page).toHaveURL(/\/timeline$/);
  await expect(page.getByRole("link", { name: "Tala home" })).toBeVisible();
  await expect(page.getByRole("grid", { name: "Timeline habit grid" })).toBeVisible();
  await page.getByRole("button", { name: "7D", exact: true }).click();
  await expect(page.locator(".date-header")).toHaveCount(7);
  await page.locator(".top-nav").getByRole("link", { name: "Overview" }).click();
  await expect(page.locator(".overview-date")).toHaveCount(7);
  await page.locator(".top-nav").getByRole("link", { name: "Timeline" }).click();
  await expect(page.locator(".date-header")).toHaveCount(7);
  const todayHeader = page.locator('.date-header[data-today="true"]');
  await expect(todayHeader).toBeInViewport();
  const today = await todayHeader.getAttribute("data-date");
  expect(today).not.toBeNull();

  const water = page.locator(`[data-grid-cell][data-habit="Water"][data-date="${today}"]`);
  await water.click();
  const editor = water.getByRole("textbox");
  await editor.fill("0");
  await editor.press("Enter");

  await expect(water).toHaveAttribute("aria-label", /Water, .* 0 glasses/);

  // Skip via the keyboard shortcut on the focused cell — "s" only skips when the
  // target isn't an editable input (so it can still be typed into value fields).
  await water.focus();
  const skipSaved = page.waitForResponse(
    (response) =>
      response.url().includes("/api/habits/") &&
      response.url().includes(`/entries/${today}`) &&
      response.request().method() === "PUT",
  );
  await water.press("s");
  expect((await skipSaved).ok()).toBe(true);
  await expect(water).toHaveAttribute("data-state", "skip");
  await expect(water).toHaveAttribute("aria-label", /Water, .* skipped/);

  await water.click();
  const restored = page.waitForResponse(
    (response) =>
      response.url().includes("/api/habits/") &&
      response.url().includes(`/entries/${today}`) &&
      response.request().method() === "PUT",
  );
  await water.getByRole("textbox").fill("0");
  await water.getByRole("textbox").press("Enter");
  expect((await restored).ok()).toBe(true);
  await expect(water).toHaveAttribute("aria-label", /Water, .* 0 glasses/);
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test("logs an off-schedule completion on a non-scheduled day", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== "desktop-chromium", "desktop interaction");
  await page.goto("/");
  await expect(page.getByRole("grid", { name: "Timeline habit grid" })).toBeVisible();

  // Exercise is a Mon-Fri boolean habit, so its weekend cells are off-schedule
  // (rendered "excluded"). Logging one is deliberate: a single click does
  // nothing; a double-click opens the editor to mark it done.
  const excluded = page
    .locator('[data-grid-cell][data-habit="Exercise"][data-state="excluded"]')
    .first();
  await expect(excluded).toBeVisible();
  const cellDate = await excluded.getAttribute("data-date");
  // Re-target by habit+date so the locator stays stable once the state changes.
  const offCell = page.locator(`[data-grid-cell][data-habit="Exercise"][data-date="${cellDate}"]`);

  // A single click must NOT log an off-schedule marker.
  await offCell.click();
  await expect(offCell).toHaveAttribute("data-state", "excluded");

  // Double-click opens the editor; mark done there and save.
  await offCell.dblclick();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toBeVisible();
  await dialog.getByRole("button", { name: "Mark done" }).click();
  const saved = page.waitForResponse(
    (response) =>
      response.url().includes("/api/habits/") &&
      response.url().includes(`/entries/${cellDate}`) &&
      response.request().method() === "PUT",
  );
  await dialog.getByRole("button", { name: "Save" }).click();
  expect((await saved).ok()).toBe(true);

  await expect(offCell).toHaveAttribute("data-state", "done");
  await expect(offCell).toHaveClass(/is-off-schedule/);
  await expect(offCell).toHaveAttribute("aria-label", /Exercise, .* off-schedule/);
});

test("mobile home defaults to Today and logs from habit cards", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== "pixel-9-xl", "phone interaction");
  await page.goto("/");

  await expect(page).toHaveURL(/\/today$/);
  await expect(page.getByRole("heading", { name: "Today", exact: true })).toBeVisible();
  const todayList = page.locator(".today-list");
  await expect(todayList).toBeVisible();
  await expect(todayList.locator("[data-today-habit]").first()).toBeVisible();
  await expect(todayList.locator(".state-excluded")).toHaveCount(0);
  const progress = page.getByRole("progressbar", { name: "Today's habits accounted for" });
  const progressBefore = Number(await progress.getAttribute("aria-valuenow"));

  const mobileNavigation = page.getByRole("navigation", { name: "Primary navigation" }).last();
  await expect(mobileNavigation.getByRole("link")).toHaveCount(4);
  await expect(mobileNavigation.getByRole("link", { name: "Today" })).toHaveClass(/active/);

  const wakeCard = page.locator('[data-today-habit="Wake up"]');
  const wakeControl = wakeCard.getByRole("button", { name: /Wake up/ });
  await wakeControl.click();
  const dialog = page.getByRole("dialog", { name: "Edit Wake up" });
  await expect(dialog.getByRole("button", { name: "Mark skipped" })).toBeVisible();
  await dialog.getByLabel("Time of day").fill("06:45");
  await dialog.getByRole("button", { name: "Save" }).click();
  await expect(wakeControl).toHaveAttribute("aria-label", /Wake up, .* 6:45 AM/);
  await expect.poll(async () => Number(await progress.getAttribute("aria-valuenow"))).toBeGreaterThan(progressBefore);
  const accessibility = await new AxeBuilder({ page }).analyze();
  expect(accessibility.violations).toEqual([]);
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test("Pixel-sized overview uses the mobile time editor", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== "pixel-9-xl", "phone interaction");
  await page.goto("/overview");

  await expect(page.getByRole("grid", { name: "Overview day grid" })).toBeVisible();
  const today = await page.locator(".overview-date.is-today").getAttribute("data-date");
  expect(today).not.toBeNull();
  const wake = page.locator(`[data-grid-cell][data-habit="Wake up"][data-date="${today}"]`);
  await wake.click();

  const dialog = page.getByRole("dialog", { name: "Edit Wake up" });
  await expect(dialog).toBeVisible();
  const timeEditor = dialog.getByLabel("Time of day");
  await expect(timeEditor).toHaveAttribute("type", "time");
  await timeEditor.fill("07:30");
  await dialog.getByRole("button", { name: "Save" }).click();

  await expect(wake).toHaveAttribute("aria-label", /Wake up, .* 7:30 AM/);

  await wake.click();
  await expect(dialog).toBeVisible();
  const skipped = page.waitForResponse(
    (response) =>
      response.url().includes("/api/habits/") &&
      response.url().includes(`/entries/${today}`) &&
      response.request().method() === "PUT",
  );
  await dialog.getByRole("button", { name: "Mark skipped" }).click();
  expect((await skipped).ok()).toBe(true);
  await expect(wake).toHaveAttribute("data-state", "skip");
  await expect(wake).toHaveAttribute("aria-label", /Wake up, .* skipped/);

  await wake.click();
  const clearSkip = dialog.getByRole("button", { name: "Clear skip" });
  await expect(clearSkip).toBeVisible();
  const cleared = page.waitForResponse(
    (response) =>
      response.url().includes("/api/habits/") &&
      response.url().includes(`/entries/${today}`) &&
      response.request().method() === "DELETE",
  );
  await clearSkip.click();
  expect((await cleared).ok()).toBe(true);
  await expect(wake).not.toHaveAttribute("data-state", "skip");

  await wake.click();
  await expect(dialog).toBeVisible();
  const shortcutSkipped = page.waitForResponse(
    (response) =>
      response.url().includes("/api/habits/") &&
      response.url().includes(`/entries/${today}`) &&
      response.request().method() === "PUT",
  );
  // "s" skips from a non-input target in the dialog (the time input now keeps it).
  await dialog.getByRole("button", { name: "Mark skipped" }).press("s");
  expect((await shortcutSkipped).ok()).toBe(true);
  await expect(wake).toHaveAttribute("data-state", "skip");
  await expect(page.getByRole("navigation", { name: "Primary navigation" }).last()).toBeVisible();
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test("select entries, notes, and habit management work end to end", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== "desktop-chromium", "desktop management flow");
  await page.goto("/timeline");
  const today = await page.locator('.date-header[data-today="true"]').getAttribute("data-date");
  expect(today).not.toBeNull();

  const mood = page.locator(`[data-grid-cell][data-habit="Mood"][data-date="${today}"]`);
  await mood.click();
  const selectDialog = page.getByRole("dialog", { name: "Edit Mood" });
  await selectDialog.getByRole("button", { name: "Good" }).click();
  await selectDialog.getByLabel("Note").fill("E2E note");
  const moodSaved = page.waitForResponse(
    (response) =>
      response.url().includes("/api/habits/") &&
      response.url().includes("/entries/") &&
      response.request().method() === "PUT",
  );
  await selectDialog.getByRole("button", { name: "Save" }).click();
  expect((await moodSaved).ok()).toBe(true);
  await expect(mood).toHaveAttribute("aria-label", /Good, has note/);
  await expect(mood).not.toHaveClass(/is-pending/);

  await page.getByRole("button", { name: "Habits" }).click();
  const manager = page.getByRole("dialog", { name: "Habits & sections" });
  await expect(manager.getByRole("heading", { name: "Routines" })).toBeVisible();
  await manager.getByRole("button", { name: "New habit" }).click();
  await expect(manager.getByLabel("Section")).not.toHaveValue("");
  await manager.getByLabel("Name", { exact: true }).fill("Journal E2E");
  const habitCreated = page.waitForResponse(
    (response) => response.url().endsWith("/api/habits") && response.request().method() === "POST",
  );
  await manager.getByRole("button", { name: "Save habit" }).click();
  expect((await habitCreated).status()).toBe(201);
  await expect(manager.getByText("Journal E2E")).toBeVisible();
  await manager.getByLabel("New section name").fill("E2E section");
  await manager.getByRole("button", { name: "Add", exact: true }).click();
  await expect(manager.getByRole("heading", { name: "E2E section" })).toBeVisible();
  await manager.getByRole("button", { name: "Rename E2E section" }).click();
  await manager.getByLabel("Section name for E2E section").fill("E2E renamed");
  await manager.getByRole("button", { name: "Save", exact: true }).click();
  await expect(manager.getByRole("heading", { name: "E2E renamed" })).toBeVisible();
  await manager.getByRole("button", { name: "Move section E2E renamed up" }).click();
  await manager.getByRole("button", { name: "Close habit manager" }).click();
  const visibleDays = await page.locator(".date-header").count();
  await expect(page.locator('[data-habit="Journal E2E"]')).toHaveCount(visibleDays);
});

test("keyboard navigation, Boolean cycling, and network recovery preserve data", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== "desktop-chromium", "desktop resilience flow");
  await page.goto("/timeline");
  const today = await page.locator('.date-header[data-today="true"]').getAttribute("data-date");
  expect(today).not.toBeNull();

  const water = page.locator(`[data-grid-cell][data-habit="Water"][data-date="${today}"]`);
  await water.focus();
  await water.press("ArrowLeft");
  await expect(page.locator("[data-grid-cell]:focus")).not.toHaveAttribute("data-date", today!);

  const meditate = page.locator(`[data-grid-cell][data-habit="Meditate"][data-date="${today}"]`);
  await meditate.focus();
  const transitions: Record<string, string> = {
    done: "skip",
    skip: "empty",
    empty: "done",
    missed: "done",
  };
  for (let transition = 0; transition < 3; transition += 1) {
    await expect(meditate).not.toHaveClass(/is-pending/);
    const current = await meditate.getAttribute("data-state");
    expect(current).not.toBeNull();
    const entrySaved = page.waitForResponse(
      (response) =>
        response.url().includes("/api/habits/") &&
        response.url().includes(`/entries/${today}`) &&
        ["PUT", "DELETE"].includes(response.request().method()),
    );
    await meditate.press("Space");
    expect((await entrySaved).ok()).toBe(true);
    await expect(meditate).toHaveAttribute("data-state", transitions[current!]);
    await expect(meditate).not.toHaveClass(/is-pending/);
  }

  await page.route("**/api/habits/*/entries/*", async (route) => {
    if (route.request().method() === "PUT") {
      await route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Temporary write failure", code: "write_failed" }),
      });
      return;
    }
    await route.continue();
  }, { times: 1 });
  await water.click();
  const editor = water.getByRole("textbox");
  await editor.fill("5");
  await editor.press("Enter");
  await expect(water).toHaveAttribute("aria-label", /save failed: Temporary write failure/);
  await expect(water).toHaveAttribute("aria-label", /0 glasses/);
});

test("dashboard, settings, and accessibility are release-ready", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== "desktop-chromium", "desktop release flow");
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
  await expect(page.getByText("Steps trend")).toBeVisible();
  await expect(page.getByText("Sleep window")).toBeVisible();

  const contextResponse = await page.request.get("http://127.0.0.1:8000/api/context");
  const today = (await contextResponse.json()).today as string;
  await page.getByRole("button", { name: "14D", exact: true }).click();
  await expect(page.locator(".date-range-picker .range-label")).toHaveText(
    formatDateRange(presetDateRange(today, "14d")),
  );
  await page.getByRole("button", { name: "Custom", exact: true }).click();
  const rangePicker = page.locator(".date-range-picker");
  await rangePicker.getByLabel("From").fill("2026-07-20");
  await rangePicker.getByLabel("To").fill("2026-07-25");
  await rangePicker.getByRole("button", { name: "Apply" }).click();
  await expect(rangePicker.locator(".range-label")).toHaveText("Jul 20 – Jul 25, 2026");

  await page.getByRole("button", { name: "Edit Steps trend" }).click();
  const chartEditor = page.getByRole("dialog", { name: "Edit chart" });
  await chartEditor.getByLabel("Name", { exact: true }).fill("Steps trend E2E");
  await chartEditor.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Steps trend E2E")).toBeVisible();
  await page.getByRole("button", { name: "Move Steps trend E2E down" }).click();
  await expect(page.locator(".chart-card h3").nth(1)).toHaveText("Steps trend E2E");

  await page.getByRole("button", { name: "Open settings" }).click();
  const settings = page.getByRole("dialog", { name: "Settings" });
  await settings.getByLabel("Theme").selectOption("dark");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await settings.getByLabel("Token name").fill("E2E API client");
  await settings.getByRole("button", { name: "Create token" }).click();
  const createdToken = await settings.locator(".created-token code").textContent();
  expect(createdToken).toMatch(/^tala_/);
  const bearerResponse = await page.request.get("http://127.0.0.1:8000/api/context", {
    headers: { Authorization: `Bearer ${createdToken}` },
  });
  expect(bearerResponse.ok()).toBe(true);
  await settings.getByRole("button", { name: "Close settings" }).click();
  await page.getByRole("button", { name: "Open settings" }).click();
  await expect(settings.locator(".created-token")).toHaveCount(0);
  const tokenRow = settings.locator(".token-list article").filter({ hasText: "E2E API client" });
  await expect(tokenRow).toBeVisible();
  page.once("dialog", (dialog) => void dialog.accept());
  await tokenRow.getByRole("button", { name: "Revoke" }).click();
  await expect(tokenRow).toHaveCount(0);
  await settings.getByRole("button", { name: "Close settings" }).click();

  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations.filter((violation) => ["critical", "serious"].includes(violation.impact ?? ""))).toEqual([]);
});
