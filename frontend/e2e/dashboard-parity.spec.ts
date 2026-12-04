import { expect, test } from "@playwright/test";
import path from "node:path";

test("dashboard charts preserve authoritative values, desktop order, and employee shortcut", async ({ page }) => {
  await page.route("**/api/dashboard/promotion-trend?period=ytd", route => route.fulfill({ json: { buckets: [
    { start: "2026-01-01", end_exclusive: "2026-02-01", count: 0 },
    { start: "2026-02-01", end_exclusive: "2026-03-01", count: 3 },
    { start: "2026-03-01", end_exclusive: "2026-04-01", count: 1 },
  ] } }));
  await page.goto("/dashboard");
  const distribution = page.locator(".dashboard-distribution");
  const trend = page.locator(".dashboard-promotion-trend");
  await expect(trend.getByRole("img", { name: "Promotion counts", exact: true })).toBeVisible();
  const dots = trend.locator("circle.chart-hollow-dot");
  await expect(dots).toHaveCount(3);
  expect(await dots.evaluateAll(nodes => nodes.map(node => [Number(node.getAttribute("cx")), Number(node.getAttribute("cy"))]))).toEqual([[42,178],[315,16],[588,124]]);
  expect((await distribution.boundingBox())!.x).toBeLessThan((await trend.boundingBox())!.x);
  expect((await trend.boundingBox())!.y).toBeLessThan((await page.locator(".dashboard-timeline").boundingBox())!.y);
  const timeline = page.locator(".dashboard-timeline");
  await expect(timeline.locator(".timeline-legend span")).toHaveCount(3);
  await timeline.getByRole("group", { name: "Measure", exact: true }).getByRole("button", { name: "Headcount", exact: true }).click();
  await expect(timeline.locator(".timeline-legend span")).toHaveCount(1);
  await page.locator(".dashboard-shortcuts").getByRole("button", { name: "Add employee" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toBeHidden();
});

test("dashboard priority cards show authoritative pipeline and disjoint queue counts", async ({ page }) => {
  const responsePromise = page.waitForResponse(response => response.url().endsWith("/api/dashboard") && response.status() === 200);
  await page.goto("/dashboard");
  const data = await (await responsePromise).json();
  const panel = page.locator(".dashboard-priority");
  await expect(panel.getByRole("heading", { name: "Priority signals" })).toBeVisible();
  await expect(panel.getByRole("region", { name: "Promotion pipeline" }).locator(".priority-metrics b")).toHaveText([
    String(data.promotion_pipeline.eligible_now), String(data.promotion_pipeline.due_three), String(data.promotion_pipeline.due_six),
  ]);
  await expect(panel.getByRole("region", { name: "Salary increment queue" }).locator(".queue-row b")).toHaveText([
    String(data.increment_queue.due_now), String(data.increment_queue.next_30), String(data.increment_queue.next_60), String(data.increment_queue.next_90),
  ]);
  await expect(page.locator(".dashboard-metric").first()).toContainText(`${data.comparative_ytd.employees.delta} new YTD`);
});

for (const role of ["hr_officer", "unavailable"]) {
  test(`dashboard import shortcut fails closed for ${role}`, async ({ page }) => {
    await page.route("**/api/session", route => role === "unavailable" ? route.fulfill({ status: 503, json: { detail: "Unavailable" } }) : route.fulfill({ json: { organization_id: 1, role } }));
    await page.goto("/dashboard");
    await expect(page.getByRole("heading", { name: "Dashboard", exact: true })).toBeVisible();
    await expect(page.locator(".dashboard-shortcuts").getByRole("link", { name: "Import data" })).toHaveCount(0);
  });
}

for (const width of [1366, 1920]) for (const language of ["en", "hu", "ar"]) for (const theme of ["light", "dark"]) {
  test(`dashboard visual acceptance ${width} ${language} ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width, height: width === 1366 ? 768 : 1080 });
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/dashboard");
    await page.locator(".language-select select").selectOption(language);
    await page.locator(`.theme-toggle button[title="${theme === "dark" ? "Dark" : "Light"} theme"]`).click();
    await expect(page.locator(".dashboard-promotion-trend svg")).toBeVisible();
    await expect(page.locator(".dashboard-distribution .hbar-rows")).toBeVisible();
    await page.waitForLoadState("networkidle");
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    expect(await page.locator(".sidebar nav").evaluate(e => e.scrollHeight <= e.clientHeight)).toBe(true);
    if (process.env.CAPTURE_UI) await page.screenshot({ path: path.resolve("../.scratch/agent-coordination/screenshots", `${width}-${language}-${theme}-dashboard.png`), fullPage: true });
  });
}

test("increment review is read-only until approval and supports keyboard close", async ({ page }) => {
  const mutations: string[] = [];
  page.on("request", req => { if (req.url().includes("/api/") && req.method() !== "GET") mutations.push(req.method()); });
  await page.goto("/dashboard");
  await page.getByRole("button", { name: "Review", exact: true }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(page.getByRole("dialog").locator("tbody tr")).toHaveCount(3);
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toBeHidden();
  expect(mutations).toEqual([]);
});

test("Approve All submits every due employee in API-sized batches", async ({ page }) => {
  const batches: number[][] = [];
  const increments = Array.from({ length: 201 }, (_, i) => ({ employee_id: i + 1, employee_ref: `TEST-${i}`, name: `Employee ${i}`, salary_before: 1000, salary_after: 1030, currency: "EUR", increment_type: "percentage", increment_value: 3, revision: "a".repeat(64) }));
  await page.route("**/api/progression", route => route.fulfill({ json: { increments } }));
  await page.route("**/api/progression/increments/approve-batch", route => {
    const items = route.request().postDataJSON().items as { employee_id: number }[];
    batches.push(items.map(row => row.employee_id));
    return route.fulfill({ json: { items: items.map(row => ({ employee_id: row.employee_id, success: true })) } });
  });
  await page.goto("/dashboard");
  await page.getByRole("button", { name: "Review", exact: true }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.locator("tbody tr")).toHaveCount(201);
  await dialog.getByRole("button", { name: "Approve All", exact: true }).click();
  await expect(dialog.locator(".approved-pill")).toHaveCount(201);
  expect(batches.map(batch => batch.length)).toEqual([200, 1]);
  expect(new Set(batches.flat()).size).toBe(201);
});
