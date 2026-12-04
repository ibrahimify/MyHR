import { expect, test } from "@playwright/test";

test("employee table uses desktop columns, 50-row paging, and View/Back navigation", async ({ page }) => {
  const request = page.waitForRequest(r => r.url().includes("/api/employees?") && r.method() === "GET");
  await page.goto("/");
  expect(new URL((await request).url()).searchParams.get("page_size")).toBe("50");
  await expect(page.locator(".employee-table th")).toHaveText(["Employee ID", "Name", "Email", "Department", "Position", "Level", "Status", "Actions"]);
  await page.getByRole("button", { name: "View Ada Lovelace", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Ada Lovelace" })).toBeVisible();
  await expect(page.locator(".employee-table")).toBeHidden();
  await page.getByRole("button", { name: "Back to Employees", exact: true }).click();
  await expect(page.locator(".employee-table")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Ada Lovelace" })).toBeHidden();
});
