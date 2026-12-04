import { expect, test } from "@playwright/test";

test("large hierarchy fits, collapses and distinguishes no matches from an empty organization", async ({ page }) => {
  const items = Array.from({ length: 129 }, (_, index) => ({ id: index + 1, name: index ? `Division ${index}` : "Large organization", unit_type: index ? "division" : "organization", parent_id: index ? 1 : null, parent_name: index ? "Large organization" : null, head_employee_id: null, head_name: null, employee_count: 0, child_count: index ? 0 : 128, created_at: null, updated_at: null }));
  await page.route(/\/api\/org-units$/, route => route.fulfill({ json: { items } }));
  await page.goto("/org-hierarchy");
  await expect(page.locator(".diagram-node")).toHaveCount(129);
  await page.getByRole("button", { name: "Fit to view", exact: true }).click();
  const viewport = (await page.locator(".diagram-viewport").boundingBox())!;
  for (const index of [0, 127]) {
    const node = (await page.getByRole("button", { name: `Division ${index + 1} Division`, exact: false }).first().boundingBox())!;
    expect(node.x).toBeGreaterThanOrEqual(viewport.x - 1);
    expect(node.x + node.width).toBeLessThanOrEqual(viewport.x + viewport.width + 1);
  }
  await page.getByRole("button", { name: "Collapse selected", exact: true }).click();
  await expect(page.locator(".diagram-node")).toHaveCount(1);
  await page.getByRole("button", { name: "Expand selected", exact: true }).click();
  await expect(page.locator(".diagram-node")).toHaveCount(129);
  await page.getByRole("searchbox", { name: "Search structure", exact: true }).fill("No such division");
  await expect(page.getByText("No matching units.", { exact: true })).toBeVisible();
  await expect(page.getByText("No structure yet", { exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Add root unit", exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "Reporting lines", exact: true }).click();
  await expect(page.getByText("No matching employees.", { exact: true })).toBeVisible();
});

test("hierarchy diagram selects real units, zooms and preserves selection in list view", async ({ page }) => {
  await page.goto("/org-hierarchy");
  const engineering = page.getByRole("button", { name: /Local Demo Engineering/ }).first();
  await engineering.click();
  await expect(page.getByRole("heading", { name: "Local Demo Engineering", exact: true })).toBeVisible();
  const before = (await engineering.boundingBox())!.width;
  await page.getByRole("button", { name: "Zoom in", exact: true }).click();
  expect((await engineering.boundingBox())!.width).toBeCloseTo(before * 1.25, 0);
  await page.getByRole("button", { name: "Reset view", exact: true }).click();
  await page.getByRole("button", { name: "List", exact: true }).click();
  await expect(page.locator(".tree-row.selected")).toContainText("Local Demo Engineering");
  await page.getByRole("button", { name: "Diagram", exact: true }).click();
  await expect(page.locator(".diagram-node[aria-pressed=true]")).toContainText("Local Demo Engineering");
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export diagram", exact: true }).click();
  expect((await download).suggestedFilename()).toBe("myhr-organization.svg");
  await page.getByRole("button", { name: "Reporting lines", exact: true }).click();
  await page.getByRole("button", { name: /Grace Hopper/ }).first().click();
  await expect(page.locator(".unit-detail").getByRole("heading", { name: "Grace Hopper", exact: true })).toBeVisible();
  await expect(page.locator(".unit-detail")).toContainText("Ada Lovelace");
  await page.locator(".unit-detail").getByRole("button", { name: "Ada Lovelace", exact: true }).click();
  await expect(page.locator(".unit-detail").getByRole("heading", { name: "Ada Lovelace", exact: true })).toBeVisible();
  await page.locator(".unit-detail").getByRole("button", { name: "Grace Hopper", exact: true }).click();
  await page.getByRole("button", { name: "Open profile", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Grace Hopper", exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Ada Lovelace", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Ada Lovelace", exact: true })).toBeVisible();
});

test("profile renders authoritative progress and milestone dates", async ({ page }) => {
  await page.route(/\/api\/employees\/\d+$/, async route => {
    const response = await route.fetch(); const employee = await response.json();
    employee.race = { ...employee.race, progress_pct: 75, race_start: "2024-02-01T00:00:00", expected_promotion_date: "2027-02-01T00:00:00", current_title: "L7", next_title: "L6", steps: [
      { label: "L7.1", kind: "annual_increment", completed: true, due_date: "2025-02-01T00:00:00", increment: "+2%" },
      { label: "L6", kind: "promotion", completed: false, due_date: "2027-02-01T00:00:00", increment: "+10%" },
    ] };
    await route.fulfill({ response, json: employee });
  });
  await page.goto("/"); await page.getByRole("button", { name: /Ada Lovelace/ }).first().click();
  await expect(page.getByRole("progressbar", { name: "Promotion progress" })).toHaveAttribute("value", "75");
  await expect(page.locator(".race-milestones li")).toHaveCount(2);
  await expect(page.locator(".race-milestones li[data-completed=true]")).toContainText("L7.1");
  await page.getByRole("tab", { name: "Performance", exact: true }).click();
  await expect(page.locator(".race-section")).toHaveCount(0);
  await page.getByRole("tab", { name: "Personal details", exact: true }).click();
  await expect(page.getByRole("progressbar", { name: "Promotion progress" })).toBeVisible();
  await page.locator(".language-select select").selectOption("hu");
  await expect(page.getByRole("progressbar", { name: "Előléptetési előrehaladás" })).toBeVisible();
  await page.locator(".language-select select").selectOption("ar");
  await expect(page.getByRole("progressbar", { name: "التقدم نحو الترقية" })).toBeVisible();
});
