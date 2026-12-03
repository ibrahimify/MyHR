import { expect, Page, test } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  await mockEmptyDirectory(page);
});

const ADMIN_ONLY_LINKS = ["Settings", "Audit log", "Import data"] as const;

test("keeps privileged navigation hidden on session failure and recovers after retry", async ({ page }) => {
  let attempts = 0;
  await page.route("**/api/session", route => {
    attempts += 1;
    return attempts === 1
      ? route.fulfill({ status: 503, json: { detail: "Temporarily unavailable" } })
      : route.fulfill({ json: { organization_id: 1, role: "admin" } });
  });
  await page.goto("/");
  await expect(page.getByRole("alert").filter({ hasText: "Navigation permissions could not be loaded." })).toBeVisible();
  const navigation = page.getByRole("navigation", { name: "Main navigation" });
  for (const label of ADMIN_ONLY_LINKS) {
    await expect(navigation.getByRole("link", { name: label, exact: true })).toHaveCount(0);
  }
  await page.getByRole("button", { name: "Retry", exact: true }).click();
  await expect(navigation.getByRole("link", { name: "Settings", exact: true })).toBeVisible();
  await expect(page.getByText("Navigation permissions could not be loaded.")).toHaveCount(0);
});

test("shows admin-only navigation to an administrator", async ({ page }) => {
  await mockSession(page, "admin");
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");

  const navigation = page.getByRole("navigation", { name: "Main navigation" });
  for (const label of ADMIN_ONLY_LINKS) {
    await expect(navigation.getByRole("link", { name: label, exact: true })).toBeVisible();
  }
});

test("hides admin-only navigation from an HR officer", async ({ page }) => {
  await mockSession(page, "hr_officer");
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");

  const navigation = page.getByRole("navigation", { name: "Main navigation" });
  await expect(navigation.getByRole("link", { name: "Employees", exact: true })).toBeVisible();
  for (const label of ADMIN_ONLY_LINKS) {
    await expect(navigation.getByRole("link", { name: label, exact: true })).toHaveCount(0);
  }
});

test("presents the MyHR workspace hierarchy on desktop", async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");

  const navigation = page.getByRole("navigation", { name: "Main navigation" });
  await expect(navigation.getByText("Overview")).toBeVisible();
  await expect(navigation.getByText("People")).toBeVisible();
  await expect(navigation.getByText("Growth")).toBeVisible();
  await expect(navigation.getByText("Compliance")).toBeVisible();
  await expect(navigation.getByText("Data", { exact: true })).toBeVisible();
  await expect(navigation.getByText("System")).toBeVisible();
  await expect(navigation.getByText("Employees", { exact: true })).toBeVisible();
  await expect(navigation.getByRole("link", { name: "Dashboard" })).toBeVisible();
  await expect(navigation.getByRole("link", { name: "Anomaly review" })).toHaveCount(0);
  await expect(page.locator(".environment-badge")).toHaveText("Local development");
  await expect(page.getByRole("heading", { name: "Employee directory" })).toBeVisible();
  await expect(page.getByLabel("Open navigation")).toBeHidden();
  await expectNoHorizontalOverflow(page);
  if (process.env.CAPTURE_UI) {
    await hideDevelopmentOverlay(page);
    await page.screenshot({ path: testInfo.outputPath("workspace-light-desktop.png") });
  }
});

test("starts light and preserves the selected theme through navigation and reload", async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 1366, height: 768 });
  await page.goto("/");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");

  await page.getByRole("button", { name: "Use dark theme" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  if (process.env.CAPTURE_UI) {
    await hideDevelopmentOverlay(page);
    await page.screenshot({ path: testInfo.outputPath("workspace-dark-desktop.png") });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: testInfo.outputPath("workspace-dark-mobile.png") });
    await page.setViewportSize({ width: 1440, height: 900 });
  }

  await page.getByRole("navigation", { name: "Main navigation" }).getByRole("link", { name: "Dashboard" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");

  await page.getByRole("button", { name: "Use light theme" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.reload();
  await expect(page.getByRole("button", { name: "Use light theme" })).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
});

test("uses a contained navigation drawer on mobile", async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");

  const openNavigation = page.getByRole("button", { name: "Open navigation" });
  await expect(openNavigation).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Main navigation" })).toBeHidden();
  if (process.env.CAPTURE_UI) {
    await hideDevelopmentOverlay(page);
    await page.screenshot({ path: testInfo.outputPath("workspace-light-mobile.png") });
  }

  await openNavigation.click();
  await expect(page.getByRole("navigation", { name: "Main navigation" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Close navigation" })).toBeVisible();
  await expect(page.locator("main")).toHaveAttribute("inert", "");
  await page.getByRole("button", { name: "Close navigation" }).focus();
  await page.keyboard.press("Shift+Tab");
  await expect(page.getByRole("combobox", { name: "Language", exact: true })).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByRole("button", { name: "Close navigation" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(openNavigation).toBeFocused();
  await expect(page.getByRole("navigation", { name: "Main navigation" })).toBeHidden();
  await expectNoHorizontalOverflow(page);
});

test("contains the workspace at every supported viewport", async ({ page }) => {
  for (const viewport of [
    { width: 1366, height: 768 },
    { width: 1920, height: 1080 },
    { width: 1024, height: 768 },
    { width: 390, height: 844 },
  ]) {
    await page.setViewportSize(viewport);
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Employees", level: 1 })).toBeVisible();
    await expectNoHorizontalOverflow(page);
  }
});

test("honors reduced motion preferences", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  const transitionDuration = await page
    .getByRole("link", { name: "Employees", exact: true })
    .evaluate((element) => getComputedStyle(element).transitionDuration);
  expect(Number.parseFloat(transitionDuration)).toBeLessThanOrEqual(0.001);
});

async function mockSession(page: Page, role: "admin" | "hr_officer") {
  await page.route("**/api/session", (route) =>
    route.fulfill({ json: { organization_id: 1, role } }),
  );
}

async function mockEmptyDirectory(page: Page) {
  await page.route("**/api/employees?*", (route) =>
    route.fulfill({
      json: { items: [], total: 0, page: 1, page_size: 10, pages: 1 },
    }),
  );
}

async function expectNoHorizontalOverflow(page: Page) {
  const dimensions = await page.evaluate(() => ({
    clientWidth: document.documentElement.clientWidth,
    scrollWidth: document.documentElement.scrollWidth,
  }));
  expect(dimensions.scrollWidth).toBeLessThanOrEqual(dimensions.clientWidth);
}

async function hideDevelopmentOverlay(page: Page) {
  await page.locator("nextjs-portal").evaluateAll((portals) => {
    for (const portal of portals) {
      (portal as HTMLElement).style.display = "none";
    }
  });
}
