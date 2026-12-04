import { expect, test } from "@playwright/test";

for (const [username, email] of [["admin", "admin@demo.example.invalid"], ["hr_officer", "hr@demo.example.invalid"]]) {
  test(`desktop username ${username} still requires hosted password verification`, async ({ page }) => {
    let submittedEmail = "";
    await page.route("https://auth.invalid/auth/v1/token**", async route => {
      const headers = { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "POST, OPTIONS" };
      if (route.request().method() === "OPTIONS") return route.fulfill({ status: 204, headers });
      submittedEmail = route.request().postDataJSON().email;
      await route.fulfill({ status: 400, headers, json: { error_code: "invalid_credentials", message: "Invalid login credentials" } });
    });
    await page.goto("/login");
    await page.getByLabel("Email or username").fill(username);
    await page.locator('input[name="password"]').fill("wrong-demo-password");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await expect(page.locator(".form-alert")).toHaveText("The email or password is incorrect.");
    expect(submittedEmail).toBe(email);
    await expect(page).toHaveURL(/\/login$/);
  });
}

test("signup confirmation returns to invitation without sending its secret to the auth service", async ({ page }) => {
  let redirect = "";
  await page.route("https://auth.invalid/auth/v1/signup**", async route => {
    const headers = { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "POST, OPTIONS" };
    if (route.request().method() === "OPTIONS") return route.fulfill({ status: 204, headers });
    redirect = new URL(route.request().url()).searchParams.get("redirect_to") ?? "";
    expect(route.request().url()).not.toContain("synthetic-token");
    expect(route.request().postData()).not.toContain("synthetic-token");
    await route.fulfill({ headers, json: { user: { id: "synthetic-user", email: "synthetic@example.test", identities: [] }, session: null } });
  });
  await page.goto("/accept-invitation#synthetic-id.synthetic-token");
  await page.getByRole("button", { name: "Create a sign-in account" }).click();
  await page.locator('input[name="email"]').fill("synthetic@example.test");
  await page.locator('input[name="password"]').fill("fake-local-test-value");
  await page.getByRole("button", { name: "Create account", exact: true }).click();
  await expect(page.getByRole("status")).toContainText("check your email");
  expect(redirect).toBe("http://127.0.0.1:3101/accept-invitation");
  await page.goto("/accept-invitation");
  await expect(page).toHaveURL(/#synthetic-id.synthetic-token$/);
});

test("invitation language switching preserves credentials and account mode", async ({ page }) => {
  await page.goto("/accept-invitation#synthetic-id.synthetic-token");
  await page.locator('input[name="email"]').fill("synthetic@example.test");
  await page.locator('input[name="password"]').fill("fake-local-test-value");
  await page.getByRole("button", { name: "Create a sign-in account" }).click();
  await page.locator(".language-select select").selectOption("hu");
  await expect(page.getByRole("heading", { level: 1 })).not.toHaveText("Join an organization");
  await page.locator(".language-select select").selectOption("ar");
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  await expect(page.locator('input[name="email"]')).toHaveValue("synthetic@example.test");
  await expect(page.locator('input[name="password"]')).toHaveValue("fake-local-test-value");
  await expect(page.locator('input[name="password"]')).toHaveAttribute("dir", "ltr");
  await page.locator(".language-select select").selectOption("en");
  await expect(page.getByRole("button", { name: "Create account", exact: true })).toBeVisible();
  await expect(page).toHaveURL(/#synthetic-id.synthetic-token$/);
});

test("login language switches live, survives reload and supports Arabic direction", async ({ page }) => {
  await page.goto("/login");
  const language = page.locator(".language-select select");
  await language.selectOption("hu");
  await expect(page.locator("html")).toHaveAttribute("lang", "hu");
  await expect(page.getByRole("button", { name: "Bejelentkezés", exact: true })).toBeVisible();
  await page.reload();
  await expect(language).toHaveValue("hu");
  await language.selectOption("ar");
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  await expect(page.getByRole("button", { name: "تسجيل الدخول", exact: true })).toBeVisible();
  await expect(page.locator('input[name="email"]')).toHaveAttribute("dir", "ltr");
  await language.selectOption("en");
  await expect(page.locator("html")).toHaveAttribute("dir", "ltr");
  await expect(page.getByRole("button", { name: "Sign in", exact: true })).toBeVisible();
});

test("the public page stays public and the workspace redirects to sign in", async ({ page }) => {
  await page.goto("/welcome");
  await expect(page.getByRole("heading", { name: "MyHR", level: 1 })).toBeVisible();
  await expect(page.getByRole("link", { name: "Download for Windows" })).toHaveAttribute("href", "https://downloads.invalid/MyHR-Setup.exe");
  await expect(page.getByText("Unsigned preview")).toHaveCount(0);
  await page.getByRole("link", { name: "Use web version" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByRole("heading", { name: "MyHR", level: 1 })).toBeVisible();
  await expect(page.getByRole("button", { name: "Sign in", exact: true })).toBeVisible();
});

test("the login screen opens in light mode even with a stored dark workspace theme", async ({ page }) => {
  await page.addInitScript(() => window.localStorage.setItem("myhr-theme", "dark"));
  await page.goto("/login");
  await expect(page.getByRole("heading", { name: "MyHR", level: 1 })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.getByRole("button", { name: "Use dark theme" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await expect(page.getByRole("button", { name: "Show password" })).toBeVisible();
  const passwordInput = await page.locator('input[name="password"]').boundingBox();
  const passwordToggle = await page.getByRole("button", { name: "Show password" }).boundingBox();
  expect(passwordInput).not.toBeNull();
  expect(passwordToggle).not.toBeNull();
  expect(Math.abs(passwordInput!.y + passwordInput!.height / 2 - passwordToggle!.y - passwordToggle!.height / 2)).toBeLessThan(3);
  expect(passwordToggle!.x).toBeGreaterThan(passwordInput!.x);
  await page.getByRole("button", { name: "Show password" }).click();
  await expect(page.locator('input[name="password"]')).toHaveAttribute("type", "text");
  await page.getByRole("button", { name: "Hide password" }).click();
  await expect(page.locator('input[name="password"]')).toHaveAttribute("type", "password");
});

test("sign-in errors allow retry and distinguish unavailable service from invalid credentials", async ({ page }) => {
  let attempts = 0;
  await page.route("https://auth.invalid/auth/v1/token**", async (route) => {
    const headers = { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "POST, OPTIONS" };
    if (route.request().method() === "OPTIONS") {
      await route.fulfill({ status: 204, headers });
      return;
    }
    attempts += 1;
    await route.fulfill({
      status: attempts === 1 ? 503 : 400,
      headers,
      contentType: "application/json",
      body: JSON.stringify(attempts === 1
        ? { code: "service_unavailable", message: "unavailable" }
        : { error_code: "invalid_credentials", message: "invalid credentials" }),
    });
  });
  await page.goto("/login");
  await page.getByLabel("Username").fill("test@example.invalid");
  await page.locator('input[name="password"]').fill("synthetic-password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.locator(".form-alert")).toHaveText("Unable to sign in right now. Please try again.");
  await expect(page.getByRole("button", { name: "Sign in" })).toBeEnabled();
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.locator(".form-alert")).toHaveText("The email or password is incorrect.");
});
