import { expect, test } from "@playwright/test";

test("dashboard analytics support level and custom date selection", async ({ page }) => {
  await page.goto("/dashboard");
  await page.getByRole("group", { name: "Organization level" }).getByRole("button", { name: "Team", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Employees by Team" })).toBeVisible();
  await page.getByRole("group", { name: "Trend period" }).getByRole("button", { name: "Custom", exact: true }).click();
  await page.getByLabel("Start date").fill("2024-01-01");
  await page.getByLabel("End date").fill("2024-02-01");
  const response = page.waitForResponse(r => r.url().includes("promotion-trend?period=custom&start=2024-01-01&end=2024-02-01") && r.ok());
  await page.getByRole("button", { name: "Apply" }).click();
  const data = await (await response).json();
  await expect(page.getByRole("dialog")).toBeHidden();
  await expect(page.locator(".dashboard-promotion-trend .chart-hollow-dot")).toHaveCount(data.buckets.length);
});

test("dashboard analytics fit a narrow screen and custom dialog closes with Escape", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Promotion trend" })).toBeVisible();
  await page.getByRole("group", { name: "Trend period" }).getByRole("button", { name: "Custom", exact: true }).click();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toBeHidden();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test("an older distribution response cannot replace the selected level", async ({ page }) => {
  let requested!: () => void;
  const started = new Promise<void>(resolve => { requested = resolve; });
  await page.route("**/api/dashboard/organization-distribution?level=department", async route => {
    requested();
    await new Promise(resolve => setTimeout(resolve, 900));
    await route.fulfill({ json: { items: [{ name: "Stale department", count: 10 }] } });
  });
  await page.goto("/dashboard");
  const level = page.getByRole("group", { name: "Organization level" });
  await level.getByRole("button", { name: "Department", exact: true }).click();
  await started;
  await level.getByRole("button", { name: "Team", exact: true }).click();
  await expect(page.getByText("Loading distribution...")).toBeHidden();
  await page.waitForTimeout(1200);
  await expect(page.getByText("Stale department")).toHaveCount(0);
});
