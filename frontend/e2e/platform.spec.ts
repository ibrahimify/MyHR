import { expect, test } from "@playwright/test";

test("platform operator provisions and suspends an organization", async ({ page }, testInfo) => {
  const organizations = [{ id: 21, name: "Synthetic Organization", slug: "synthetic-org", is_active: true, revision: 1, linked_active_admins: 0 }];
  const invitation = { id: "00000000-0000-4000-8000-000000000001", token: "s".repeat(43), expires_at: "2026-12-03T00:00:00" };
  await page.route("**/api/platform/audit?page=*", route => route.fulfill({ json: { items: [], total: 0, page: 1, page_size: 20 } }));
  await page.route("**/api/platform/organizations?page=*", route => route.fulfill({ json: { items: organizations, total: organizations.length, page: 1, page_size: 20 } }));
  await page.route("**/api/platform/organizations", route => route.fulfill({ status: 201, json: { organization: organizations[0], invitation } }));
  await page.route("**/api/platform/organizations/21/status", async route => { const body = route.request().postDataJSON(); organizations[0].is_active = body.is_active; organizations[0].revision += 1; await route.fulfill({ json: organizations[0] }); });
  await page.goto("/platform");
  await expect(page.getByRole("heading", { name: "Organizations" })).toBeVisible();
  await page.getByLabel("Organization name").fill("Synthetic Organization");
  await page.getByLabel("Slug").fill("synthetic-org");
  await page.getByLabel("First administrator name").fill("Synthetic Administrator");
  await page.getByLabel("First administrator email").fill("admin@example.test");
  await page.getByRole("button", { name: "Create and prepare invitation" }).click();
  await expect(page.getByLabel("Invitation link")).toHaveValue(new RegExp(`#platform\\.${invitation.id}\\.`));
  await page.getByRole("button", { name: "Suspend" }).click();
  await expect(page.getByText("Synthetic Organization suspended.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Reactivate" })).toBeVisible();
  const link = await page.getByLabel("Invitation link").inputValue();
  await page.locator(".language-select select").selectOption("hu");
  await expect(page.getByRole("status")).toContainText("Synthetic Organization");
  await page.locator(".language-select select").selectOption("ar");
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  await expect(page.locator('input[readonly]')).toHaveValue(link);
  await expect(page.locator('input[readonly]')).toHaveAttribute("dir", "ltr");
  await expect(page.getByRole("heading", { name: "Synthetic Organization", exact: true })).toBeVisible();
  await page.setViewportSize({ width: 375, height: 812 });
  await expect(page.locator(".page-header button svg")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("platform-arabic-mobile.png"), fullPage: true });
});

test("platform directory and audit pagination show the loaded page", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.route("**/api/platform/organizations?page=*", route => {
    const number = Number(new URL(route.request().url()).searchParams.get("page"));
    const item = { id: number, name: `Organization ${number}`, slug: `org-${number}`, is_active: true, revision: 1, linked_active_admins: 1 };
    return route.fulfill({ json: { items: [item], total: 21, page: number, page_size: 20 } });
  });
  await page.route("**/api/platform/audit?page=*", route => {
    const number = Number(new URL(route.request().url()).searchParams.get("page"));
    return route.fulfill({ json: { items: [{ id: number, actor_subject: "operator", organization_id: number, action: `action-${number}`, detail: "{}", created_at: "2026-01-01" }], total: 21, page: number, page_size: 20 } });
  });
  await page.goto("/platform");
  await expect(page.getByRole("heading", { name: "Organization 1" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Next", exact: true })).not.toHaveCSS("font-size", "0px");
  await page.getByRole("button", { name: "Next", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Organization 2" })).toBeVisible();
  await page.getByRole("button", { name: "Next activity" }).click();
  await expect(page.getByText("action-2")).toBeVisible();
});
