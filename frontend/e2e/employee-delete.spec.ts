import { expect, test } from "@playwright/test";

test("deletes only a typed-confirmed synthetic employee and blocks dismissal during deletion", async ({ page }, testInfo) => {
  const created = await page.request.post("http://127.0.0.1:8100/api/employees", { data: {
    first_name: "Synthetic", last_name: "Deletion", degree: "BSc", position: "Disposable verification",
    join_date: "2025-01-01", base_salary: 2500, status: "active", title_id: 1,
  } });
  expect(created.status()).toBe(201);
  const employee = await created.json();
  await page.goto("/");
  await page.getByLabel("Search employees").fill(employee.employee_id);
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await page.getByRole("button", { name: "View Synthetic Deletion", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Synthetic Deletion" })).toBeVisible();
  const avatar = await page.locator(".profile-avatar").boundingBox();
  const deleteAction = await page.getByRole("button", { name: "Delete employee", exact: true }).boundingBox();
  expect(avatar).not.toBeNull();
  expect(deleteAction).not.toBeNull();
  expect(deleteAction!.x).toBeGreaterThan(avatar!.x + avatar!.width);
  await page.getByRole("button", { name: "Delete employee", exact: true }).click();
  const dialog = page.getByRole("alertdialog");
  await expect(dialog.getByRole("button", { name: "Cancel", exact: true })).toBeFocused();
  const confirm = dialog.getByRole("button", { name: "Delete employee", exact: true });
  await expect(confirm).toBeDisabled();
  await dialog.getByLabel("Employee reference confirmation").fill("WRONG");
  await expect(confirm).toBeDisabled();
  await dialog.getByLabel("Employee reference confirmation").fill(employee.employee_id);
  await expect(confirm).toBeEnabled();
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("delete-confirm-desktop.png") });
  let release!: () => void;
  const gate = new Promise<void>(resolve => { release = resolve; });
  await page.route(`**/api/employees/${employee.id}`, async route => {
    if (route.request().method() === "DELETE") { await gate; await route.continue(); }
    else await route.continue();
  });
  await confirm.click();
  await expect(dialog.getByRole("button", { name: "Cancel", exact: true })).toBeDisabled();
  await expect(dialog.getByLabel("Employee reference confirmation")).toBeDisabled();
  await page.keyboard.press("Escape");
  await expect(dialog).toBeVisible();
  release();
  await expect(dialog).toHaveCount(0);
  await expect(page.getByRole("status")).toContainText("Synthetic Deletion was deleted");
  expect((await page.request.get(`http://127.0.0.1:8100/api/employees/${employee.id}`)).status()).toBe(404);
});

test("retains confirmation on server conflict and preserves the employee", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: /Ada Lovelace/ }).first().click();
  await expect(page.getByRole("heading", { name: "Ada Lovelace" })).toBeVisible();
  await page.getByRole("button", { name: "Delete employee", exact: true }).click();
  const dialog = page.getByRole("alertdialog");
  await dialog.getByLabel("Employee reference confirmation").fill("DEMO-EMP-0001");
  await page.route("**/api/employees/1", route => route.request().method() === "DELETE"
    ? route.fulfill({ status: 409, json: { detail: "Employee dependencies changed. Refresh and retry deletion." } }) : route.continue());
  await dialog.getByRole("button", { name: "Delete employee", exact: true }).click();
  await expect(dialog.getByRole("alert")).toContainText("dependencies changed");
  await expect(dialog.getByLabel("Employee reference confirmation")).toHaveValue("DEMO-EMP-0001");
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "Ada Lovelace" })).toBeVisible();
});

test("keeps Arabic mobile confirmation readable with an unchanged LTR reference", async ({ page }, testInfo) => {
  await page.goto("/");
  await page.getByRole("button", { name: /Ada Lovelace/ }).first().click();
  await page.getByLabel("Language").selectOption("ar");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("button", { name: "حذف الموظف", exact: true }).click();
  const dialog = page.getByRole("alertdialog");
  const reference = dialog.getByLabel("تأكيد مرجع الموظف");
  await reference.fill("DEMO-EMP-0001");
  await expect(reference).toHaveAttribute("dir", "ltr");
  await expect(reference).toHaveValue("DEMO-EMP-0001");
  await expect(dialog.getByRole("button", { name: "حذف الموظف", exact: true })).toBeEnabled();
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("delete-arabic-mobile.png") });
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
});
