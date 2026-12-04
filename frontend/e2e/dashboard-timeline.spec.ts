import { expect, test } from "@playwright/test";

test("timeline changes period and measure using authoritative bucket values", async ({ page }) => {
  await page.goto("/dashboard");
  const panel = page.locator(".dashboard-timeline");
  const response = page.waitForResponse(r => r.url().endsWith("/api/dashboard/timeline?period=week") && r.ok());
  await panel.getByRole("group", { name: "Period", exact: true }).getByRole("button", { name: "Week", exact: true }).click();
  const data = await (await response).json();
  expect(data.buckets).toHaveLength(7);
  await expect(panel.locator("circle.chart-hollow-dot")).toHaveCount(21);
  await panel.getByRole("group", { name: "Measure", exact: true }).getByRole("button", { name: "Promotions", exact: true }).click();
  const dots = panel.locator("circle.chart-hollow-dot");
  await expect(dots).toHaveCount(7);
  const max = Math.max(1, ...data.buckets.map((r: { promotions: number }) => r.promotions));
  const ys = await dots.evaluateAll(nodes => nodes.map(n => Number(n.getAttribute("cy"))));
  ys.forEach((y, i) => expect(y).toBeCloseTo(188 - data.buckets[i].promotions / max * 172));
});

test("timeline remains usable on a narrow screen", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/dashboard");
  await expect(page.locator(".dashboard-timeline").getByRole("group", { name: "Period", exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test("an older response cannot replace the selected period", async ({ page }) => {
  let requested!: () => void;
  const started = new Promise<void>(resolve => { requested = resolve; });
  await page.route("**/api/dashboard/timeline?period=week", async route => {
    requested();
    await new Promise(resolve => setTimeout(resolve, 900));
    await route.fulfill({ json: { buckets: [{ start: "1999-01-01", end_exclusive: "1999-01-02", headcount: 999, promotions: 999, increments: 999 }] } });
  });
  await page.goto("/dashboard");
  const panel = page.locator(".dashboard-timeline");
  await expect(panel.getByRole("img")).toBeVisible();
  const period = panel.getByRole("group", { name: "Period", exact: true });
  await period.getByRole("button", { name: "Week", exact: true }).click();
  await started;
  await period.getByRole("button", { name: "Year", exact: true }).click();
  await expect(panel.locator("circle.chart-hollow-dot")).toHaveCount(36);
  await page.waitForTimeout(1200);
  await expect(panel.locator("circle.chart-hollow-dot")).toHaveCount(36);
});

test("language switching preserves timeline selection and values", async ({ page }) => {
  await page.goto("/dashboard");
  const panel = page.locator(".dashboard-timeline");
  await panel.getByRole("group", { name: "Period", exact: true }).getByRole("button", { name: "Week", exact: true }).click();
  await expect(panel.locator("circle.chart-hollow-dot")).toHaveCount(21);
  const values = await panel.locator("circle").evaluateAll(nodes => nodes.map(n => n.getAttribute("cy")));
  for (const language of ["hu", "ar"]) {
    await page.locator(".language-select select").selectOption(language);
    await expect(panel.locator('.pill-filter-group button[aria-pressed="true"]')).toHaveCount(1);
    expect(await panel.locator("circle").evaluateAll(nodes => nodes.map(n => n.getAttribute("cy")))).toEqual(values);
  }
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});
