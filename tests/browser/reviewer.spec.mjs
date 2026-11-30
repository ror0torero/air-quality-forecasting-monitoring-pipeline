import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test("station, fallback, no forecast, Hindi, offline refresh, and keyboard access", async ({ page, context }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", {name:"PM2.5 forecast"})).toBeVisible();
  await expect(page.getByRole("status")).toContainText("Calibrated baseline forecast available");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link",{name:"Skip to forecasts"})).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("main")).toBeFocused();
  const axe = await new AxeBuilder({page}).withTags(["wcag2a","wcag2aa","wcag21a","wcag21aa"]).analyze();
  expect(axe.violations).toEqual([]);
  await page.getByLabel("Monitoring station").selectOption("Tiantan");
  await page.getByLabel("Replay scenario").selectOption("stale");
  await expect(page.getByRole("status")).toContainText("Stale inputs");
  await expect(page.locator("#prediction-rows tr")).toHaveCount(3);
  await page.getByLabel("Replay scenario").selectOption("missing");
  await expect(page.getByRole("status")).toContainText("Forecast withheld");
  await expect(page.locator("#prediction-rows tr")).toHaveCount(0);
  await page.getByLabel("Replay scenario").selectOption("fresh");
  await expect(page.locator("#prediction-rows tr")).toHaveCount(3);
  await page.evaluate(() => navigator.serviceWorker.ready.then(() => true));
  await page.waitForFunction(() => !!navigator.serviceWorker.controller);
  await context.setOffline(true);
  await page.reload();
  await expect(page.getByRole("status")).toContainText("Showing a saved forecast view");
  await expect(page.locator("#prediction-rows tr")).toHaveCount(3);
  await page.getByLabel("Language").selectOption("hi");
  await expect(page.locator("html")).toHaveAttribute("lang","hi");
  await expect(page.locator("h1")).toHaveText("PM2.5 का पूर्वानुमान");
});

test("360px viewport fits the document and preserves the readings table", async ({ page }) => {
  await page.setViewportSize({width:360,height:800});
  await page.goto("/");
  await expect(page.getByRole("status")).toContainText("Calibrated baseline");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  await page.getByText("Show hourly readings").click();
  await expect(page.locator("#observation-rows tr")).toHaveCount(25);
});
