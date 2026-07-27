import { expect, test } from "@playwright/test";

test("desktop timeline edits a numeric value in place", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== "desktop-chromium", "desktop interaction");
  await page.goto("/timeline");

  await expect(page.getByRole("link", { name: "Tala home" })).toBeVisible();
  await expect(page.getByRole("grid", { name: "Timeline habit grid" })).toBeVisible();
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

  const dialog = page.getByRole("dialog", { name: "Edit entry" });
  await expect(dialog).toBeVisible();
  await dialog.getByRole("textbox").fill("7:30am");
  await dialog.getByRole("button", { name: "Save" }).click();

  await expect(wake).toHaveAttribute("aria-label", /Wake up, .* 7:30 AM/);
  await expect(page.getByRole("navigation", { name: "Primary navigation" }).last()).toBeVisible();
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});
