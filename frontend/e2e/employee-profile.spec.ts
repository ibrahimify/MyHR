import { expect, test } from "@playwright/test";

test("profile tabs support keyboard navigation and scoped, safe history", async ({ page }) => {
  await page.route("**/api/employees/*/history/*", route => {
    const url = new URL(route.request().url());
    const kind = url.pathname.split("/").at(-1);
    return route.fulfill({ json: { total: 1, items: [{ id: 1, occurred_at: "2026-12-02T00:00:00", heading: `${kind} synthetic record`, detail: "Reviewed history", notes: "<script>window.historyInjected = true</script>" }] } });
  });
  await page.goto("/");
  await page.getByRole("button", { name: "View Ada Lovelace", exact: true }).click();
  await page.getByRole("tab", { name: "Personal details", exact: true }).focus();
  await page.keyboard.press("ArrowRight");
  await expect(page.getByRole("tab", { name: "Performance", exact: true })).toBeFocused();
  await expect(page.getByRole("tab", { name: "Performance", exact: true })).toHaveAttribute("aria-selected", "true");
  await page.keyboard.press("ArrowRight");
  await expect(page.getByRole("tabpanel")).toContainText("promotions synthetic record");
  await page.getByRole("tab", { name: "Commendations", exact: true }).click();
  await expect(page.getByRole("tabpanel")).toContainText("commendations synthetic record");
  await page.getByRole("tab", { name: "Sanctions", exact: true }).click();
  await expect(page.getByRole("tabpanel")).toContainText("sanctions synthetic record");
  await expect(page.getByRole("tabpanel")).toContainText("<script>window.historyInjected = true</script>");
  expect(await page.evaluate(() => "historyInjected" in window)).toBe(false);
  await page.getByRole("button", { name: "Back to Employees", exact: true }).click();
  await page.getByRole("button", { name: "View Grace Hopper", exact: true }).click();
  await expect(page.getByRole("tab", { name: "Personal details", exact: true })).toHaveAttribute("aria-selected", "true");
});

test("failed history stays recoverable and mobile tabs fit", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  let failed = true;
  await page.route("**/api/employees/*/history/sanctions?*", route => route.fulfill(failed ?
    { status: 503, json: { detail: "Synthetic history outage" } } : { json: { total: 0, items: [] } }));
  await page.goto("/");
  await page.getByRole("button", { name: "View Ada Lovelace", exact: true }).click();
  await page.getByRole("tab", { name: "Sanctions", exact: true }).click();
  await expect(page.getByRole("tabpanel").getByRole("alert")).toContainText("Synthetic history outage");
  failed = false;
  await page.getByRole("button", { name: "Retry history" }).click();
  await expect(page.getByText("No sanctions recorded.")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});
