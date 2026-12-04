import { expect, test } from "@playwright/test";

test("performance trend retains every review period while history pages change", async ({ page }, testInfo) => {
  const reviews = Array.from({ length: 30 }, (_, index) => ({
    id: index + 1, score: 60 + index, max_score: 100, percentage: 60 + index,
    band: "Meets/Exceeds", evaluation_date: `${2020 + index}-01-01T00:00:00`,
    review_type: "annual", review_period: String(2020 + index),
    goal_score: null, competency_score: null, conduct_score: null, teamwork_score: null, notes: null,
  }));
  await page.route(/\/api\/employees\/\d+\/performance\?/, async route => {
    const pageNumber = Number(new URL(route.request().url()).searchParams.get("page"));
    const descending = [...reviews].reverse();
    await route.fulfill({ json: { total: 30, items: descending.slice((pageNumber - 1) * 25, pageNumber * 25) } });
  });
  await page.route("**/api/employees/*/performance/trend", route => route.fulfill({ json: reviews }));
  await page.goto("/");
  await page.getByRole("button", { name: /Ada Lovelace/ }).first().click();
  await page.getByRole("tab", { name: "Performance", exact: true }).click();
  const section = page.getByRole("region", { name: "Performance reviews" });
  const chart = section.getByRole("img", { name: /Performance trend across 30 reviews/ });
  await expect(chart).toBeVisible();
  await expect(chart.locator("circle")).toHaveCount(30);
  await expect(chart).toContainText("FY 2020");
  await expect(chart).toContainText("FY 2049");
  await expect(section.locator("tbody tr")).toHaveCount(25);
  await section.getByRole("button", { name: "Next reviews" }).click();
  await expect(section.locator("tbody tr")).toHaveCount(5);
  await expect(chart.locator("circle")).toHaveCount(30);
  await expect(chart).toContainText("FY 2049");
  await chart.scrollIntoViewIfNeeded();
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("all-review-periods.png"), fullPage: true });
});

test("five-axis legacy fallback is labelled and gauge follows desktop band colors", async ({ page }) => {
  let score = 55;
  const review = () => ({ id: 1, score, max_score: 100, percentage: score,
    band: "Unsatisfactory", evaluation_date: "2026-01-01T00:00:00", review_type: "annual", review_period: "2026",
    goal_score: null, competency_score: null, conduct_score: null, teamwork_score: null, notes: null });
  await page.route(/\/api\/employees\/\d+\/performance\?/, route => route.fulfill({ json: { total: 1, items: [review()] } }));
  await page.route("**/api/employees/*/performance/trend", route => route.fulfill({ json: [review()] }));
  for (const [value, color] of [[55,"danger"],[65,"warning"],[75,"brand"],[85,"success"]] as const) {
    score = value;
    await page.goto("/");
    await page.getByRole("button", { name: /Ada Lovelace/ }).first().click();
    await page.getByRole("tab", { name: "Performance", exact: true }).click();
    const section = page.getByRole("region", { name: "Performance reviews" });
    const gauge = section.getByRole("img", { name: /Latest reviewed performance/ });
    await expect(gauge).toContainText(`${value}/100`);
    await expect(gauge.locator(".performance-gauge-value")).toHaveAttribute("stroke", `var(--${color})`);
    await expect(section.getByText("Missing dimensions use the overall percentage.")).toBeVisible();
    const radar = section.getByRole("img", { name: /Five-axis rubric profile/ });
    const points = (await radar.locator(".performance-radar-values").getAttribute("points"))!.split(" ").map(point => point.split(",").map(Number));
    expect(points).toHaveLength(5);
    for (const [x,y] of points) expect(Math.hypot(x-150,y-120)).toBeCloseTo(value * .65, 5);
  }
});
