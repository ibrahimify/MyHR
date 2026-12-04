import { expect, test } from "@playwright/test";
import path from "node:path";

test("dashboard keeps desktop chart order, real trend values, and employee shortcut", async ({ page }) => {
  await page.route("**/api/dashboard/promotion-trend?period=ytd", route => route.fulfill({ json: { buckets: [
    { start: "2026-01-01", end_exclusive: "2026-02-01", count: 0 },
    { start: "2026-02-01", end_exclusive: "2026-03-01", count: 3 },
    { start: "2026-03-01", end_exclusive: "2026-04-01", count: 1 },
  ] } }));
  await page.goto("/dashboard");
  const distribution = page.locator(".dashboard-distribution");
  const trend = page.locator(".dashboard-promotion-trend");
  await expect(trend.getByRole("img", { name: "Promotion counts", exact: true })).toBeVisible();
  await expect(trend.locator("circle")).toHaveCount(3);
  expect(await trend.locator("polyline").getAttribute("points")).toBe("24,176 320,32 616,128");
  expect((await distribution.boundingBox())!.x).toBeLessThan((await trend.boundingBox())!.x);
  expect((await trend.boundingBox())!.y).toBeLessThan((await page.locator(".dashboard-timeline").boundingBox())!.y);
  await trend.getByText("Show promotion values").click();
  await expect(trend.locator("tbody tr").nth(1)).toContainText("3");
  await expect(page.locator(".dashboard-timeline polyline")).toHaveCount(3);
  await expect(page.locator(".timeline-legend")).toContainText("Headcount");
  await expect(page.getByText("Each series is indexed to its own peak (100%); exact counts remain in the table.")).toBeVisible();
  await page.getByRole("combobox", { name: "Measure", exact: true }).selectOption("headcount");
  await expect(page.locator(".dashboard-timeline polyline")).toHaveCount(1);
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
  const pipeline = panel.getByRole("region", { name: "Promotion pipeline" });
  await expect(pipeline.locator(".priority-metrics b")).toHaveText([
    String(data.promotion_pipeline.eligible_now), String(data.promotion_pipeline.due_three), String(data.promotion_pipeline.due_six),
  ]);
  const queue = panel.getByRole("region", { name: "Salary increment queue" });
  await expect(queue.locator(".dashboard-bars b")).toHaveText([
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
    await expect(page.locator(".dashboard-workspace .page-header").getByRole("link", { name: "Yearly reports" })).toHaveCount(0);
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
    await expect(page.locator(".dashboard-distribution .dashboard-bars")).toBeVisible();
    await page.waitForLoadState("networkidle");
    await page.addStyleTag({ content: "*,*::before,*::after { animation:none!important; transition:none!important; }" });
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    if (process.env.CAPTURE_UI) await page.screenshot({ path: path.resolve("../.scratch/parity-2026-12-04/dashboard", `${width}-${language}-${theme}-dashboard.png`), fullPage: true });
    await page.goto("/");
    await page.getByRole("button", { name: /Ada Lovelace/ }).click();
    await expect(page.getByRole("tab")).toHaveCount(5);
    await page.waitForLoadState("networkidle");
    if (process.env.CAPTURE_UI) await page.screenshot({ path: path.resolve("../.scratch/parity-2026-12-04/dashboard", `${width}-${language}-${theme}-profile.png`), fullPage: true });
  });
}
