import { expect, test } from "@playwright/test";

test("derives new employee starting titles from degree and fails closed for missing configuration", async ({ page }, testInfo) => {
  const titles = [];
  for (const [degree, code, label] of [
    ["BSc", "SYN-START-BSC", "Synthetic bachelor entry"],
    ["MSc", "SYN-START-MSC", "Synthetic master entry"],
  ]) {
    const response = await page.request.post("http://127.0.0.1:8100/api/titles", { data: {
      name: code, label, degree_requirement: degree, base_salary_min: 2000, base_salary_max: 6000,
      currency: "EUR", annual_increment_type: "percentage", annual_increment_value: 3,
      promotion_salary_increase_pct: 15,
    } });
    expect(response.status()).toBe(201);
    titles.push(await response.json());
  }
  let employee: { id: number; employee_id: string } | null = null;
  try {
    await page.goto("/");
    await page.getByRole("button", { name: "Add employee", exact: true }).click();
    const form = page.getByRole("dialog", { name: "Add employee", exact: true });
    await expect(form.getByLabel("Starting title", { exact: true })).toHaveValue("SYN-START-BSC - Synthetic bachelor entry");
    await form.getByLabel("Degree").selectOption("PhD");
    await expect(form.getByRole("button", { name: "Add employee", exact: true })).toBeDisabled();
    await expect(form).toContainText("Ask an administrator to configure job titles.");
    await form.getByLabel("Degree").selectOption("MSc");
    await expect(form.getByLabel("Starting title", { exact: true })).toHaveValue("SYN-START-MSC - Synthetic master entry");
    await form.getByLabel("First name").fill("Synthetic");
    await form.getByLabel("Last name").fill("Degree assignment");
    await form.getByLabel("Position", { exact: false }).fill("Disposable verification");
    await form.getByLabel("Join date").fill("2025-01-01");
    await form.getByLabel("Base salary").fill("2500");
    const saved = page.waitForResponse(response => response.url().endsWith("/api/employees") && response.request().method() === "POST");
    await form.getByRole("button", { name: "Add employee", exact: true }).click();
    const response = await saved;
    expect(response.status()).toBe(201);
    const body = await response.json();
    employee = body;
    expect(body.title_id).toBe(titles[1].id);
    expect(body.degree).toBe("MSc");
    await expect(form).toHaveCount(0);
  } finally {
    // Reserve cleanup time even if a UI assertion used the original test budget.
    testInfo.setTimeout(testInfo.timeout + 10_000);
    if (employee) expect((await page.request.delete(`http://127.0.0.1:8100/api/employees/${employee.id}`, { data: { employee_reference: employee.employee_id } })).status()).toBe(204);
    for (const title of titles) expect((await page.request.delete(`http://127.0.0.1:8100/api/titles/${title.id}`)).status()).toBe(204);
  }
});
