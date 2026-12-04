import { expect, Page, test } from "@playwright/test";

const ada = employee(1, "DEMO-EMP-0001", "Ada", "Lovelace", "Software Engineer");
const grace = employee(2, "DEMO-EMP-0002", "Grace", "Hopper", "Systems Analyst");

test("waits for edit choices before saving and preserves relationships", async ({ page }) => {
  await mockEmployees(page, [ada]);
  let releaseOptions!: () => void;
  const optionsGate = new Promise<void>((resolve) => { releaseOptions = resolve; });
  await page.route("**/api/employees/options", async (route) => {
    await optionsGate;
    await route.fulfill({ json: {
      can_edit_admin_fields: true,
      starting_title_ids: { BSc: 1, MSc: null, PhD: null, Other: null },
      titles: [{ id: 1, label: "Local Demo Specialist" }],
      org_units: [{ id: 1, label: "Local Demo Engineering" }],
      managers: [],
    } });
  });
  const patches: Record<string, unknown>[] = [];
  await page.route("**/api/employees/1", async (route) => {
    if (route.request().method() === "PATCH") {
      const patch = route.request().postDataJSON() as Record<string, unknown>;
      patches.push(patch);
      await route.fulfill({ json: { ...ada, ...patch } });
    } else {
      await route.fulfill({ json: ada });
    }
  });
  await page.goto("/");
  await page.getByRole("button", { name: "View Ada Lovelace", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Ada Lovelace" })).toBeVisible();
  await page.getByRole("button", { name: "Edit", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Edit employee" });
  await expect(dialog.getByLabel("Position")).toBeDisabled();
  const save = dialog.getByRole("button", { name: "Save changes" });
  await expect(save).toBeDisabled();
  await dialog.locator("form").dispatchEvent("submit");
  expect(patches).toHaveLength(0);
  releaseOptions();
  await expect(save).toBeEnabled();
  await dialog.getByLabel("Position").fill("Updated Engineer");
  await save.click();
  await expect(page.getByRole("status")).toContainText("Ada Lovelace was updated");
  expect(patches).toHaveLength(1);
  expect(patches[0]).toMatchObject({
    position: "Updated Engineer", title_id: 1, org_unit_id: 1, reports_to_id: null,
  });
});

test("prevents saving when employee choices cannot be loaded", async ({ page }) => {
  await mockEmployees(page, [ada]);
  await page.route("**/api/employees/options", (route) => route.fulfill({
    status: 503, json: { detail: "Reference choices unavailable." },
  }));
  await page.goto("/");
  await page.getByRole("button", { name: "View Ada Lovelace", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Ada Lovelace" })).toBeVisible();
  await page.getByRole("button", { name: "Edit", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Edit employee" });
  await expect(dialog.getByRole("alert")).toContainText("Reference choices unavailable.");
  await expect(dialog.getByRole("button", { name: "Save changes" })).toBeDisabled();
});

test("shows loading, empty, and API error states", async ({ page }) => {
  let releaseLoading!: () => void;
  const loadingGate = new Promise<void>((resolve) => {
    releaseLoading = resolve;
  });
  await page.route("**/api/employees?*", async (route) => {
    await loadingGate;
    await route.fulfill({ json: employeePage([]) });
  });

  await page.goto("/");
  await expect(page.getByLabel("Loading employees")).toBeVisible();
  releaseLoading();
  await expect(page.getByRole("heading", { name: "No employees yet" })).toBeVisible();

  await page.unroute("**/api/employees?*");
  await page.route("**/api/employees?*", (route) =>
    route.fulfill({ status: 503, json: { detail: "Service temporarily unavailable." } }),
  );
  await page.getByLabel("Refresh employees").click();
  await expect(page.getByRole("heading", { name: "Directory unavailable" })).toBeVisible();
  await expect(page.getByText("Service temporarily unavailable.")).toBeVisible();
});

test("keeps the latest list and detail when older requests finish later", async ({
  page,
}) => {
  await page.route("**/api/employees?*", async (route) => {
    const search = new URL(route.request().url()).searchParams.get("search");
    if (search === "slow") {
      await delay(500);
      await route.fulfill({ json: employeePage([ada]) });
      return;
    }
    if (search === "fast") {
      await route.fulfill({ json: employeePage([grace]) });
      return;
    }
    await route.fulfill({ json: employeePage([ada, grace]) });
  });
  await page.route("**/api/employees/1", async (route) => {
    await delay(500);
    await route.fulfill({ json: ada });
  });
  await page.route("**/api/employees/2", (route) => route.fulfill({ json: grace }));

  await page.goto("/");
  await page.getByRole("button", { name: /Grace Hopper/ }).first().click();
  await expect(page.getByRole("heading", { name: "Grace Hopper" })).toBeVisible();
  await delay(600);
  await expect(page.getByRole("heading", { name: "Grace Hopper" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Ada Lovelace" })).toHaveCount(0);

  await submitSearch(page, "slow");
  await submitSearch(page, "fast");
  await expect(page.getByRole("button", { name: /Grace Hopper/ }).first()).toBeVisible();
  await delay(600);
  await expect(page.getByRole("button", { name: /Grace Hopper/ }).first()).toBeVisible();
  await expect(page.getByRole("button", { name: /Ada Lovelace/ }).first()).toHaveCount(0);
});

test("keeps the employee workflow usable on a mobile viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await mockEmployees(page, [ada, grace]);
  await page.goto("/");

  await expect(page.getByRole("heading", { name: "Employee Management", level: 1 })).toBeVisible();
  await expect(page.getByRole("button", { name: "Add employee" })).toBeVisible();
  await expect(page.getByRole("button", { name: /Ada Lovelace/ }).first()).toBeVisible();
  await page.getByRole("button", { name: "View Ada Lovelace", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Ada Lovelace" })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);

  await expect(page.locator(".employee-table")).toBeHidden();
  await page.getByRole("button", { name: "Back to Employees", exact: true }).click();
  await expect(page.locator(".employee-table")).toBeVisible();

});

async function mockEmployees(page: Page, employees: ReturnType<typeof employee>[]) {
  await page.route("**/api/employees?*", (route) =>
    route.fulfill({ json: employeePage(employees) }),
  );
  for (const item of employees) {
    await page.route(`**/api/employees/${item.id}`, (route) =>
      route.fulfill({ json: item }),
    );
  }
}

test("wraps long employee names inside desktop profiles in both text directions", async ({ page }, testInfo) => {
  const record = employee(7, "SYN-LONG-NAME", "Synthetic", "0123456789abcdef".repeat(6), "Synthetic verification");
  await mockEmployees(page, [record]);
  await page.goto("/");
  await page.locator(".employee-row-actions button").first().click();
  const heading = page.locator(".profile-header h2");
  await expect(heading).toContainText(record.last_name);
  for (const language of ["en", "ar"]) {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.locator(".language-select select").selectOption(language);
    await page.setViewportSize({ width: 1366, height: 768 });
    await expect.poll(() => heading.evaluate(element => element.scrollWidth <= element.clientWidth)).toBe(true);
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath(`long-name-${language}.png`) });
  }
});

async function submitSearch(page: Page, value: string) {
  await page.getByLabel("Search employees").fill(value);
  await page.getByRole("button", { name: "Search", exact: true }).click();
}

function employee(
  id: number,
  employeeId: string,
  firstName: string,
  lastName: string,
  position: string,
) {
  return {
    id,
    employee_id: employeeId,
    first_name: firstName,
    last_name: lastName,
    degree: "BSc",
    position,
    status: "active",
    title_id: 1,
    title_name: "Local Demo Specialist",
    title_currency: "USD",
    org_unit_id: 1,
    org_unit_name: "Local Demo Engineering",
    reports_to_id: null,
    work_email: `${firstName.toLowerCase()}@example.test`,
    work_phone: null,
    join_date: "2024-01-15",
    base_salary: 3200,
  };
}

function employeePage(items: ReturnType<typeof employee>[]) {
  return { items, total: items.length, page: 1, page_size: 10 };
}

function delay(milliseconds: number) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}
