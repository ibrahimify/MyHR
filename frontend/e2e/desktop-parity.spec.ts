import { expect, test } from "@playwright/test";

for (const viewport of [{ width: 1366, height: 768 }, { width: 1920, height: 1080 }]) {
  for (const language of ["en", "hu", "ar"]) {
    for (const theme of ["light", "dark"]) {
      test(`desktop parity ${viewport.width} ${language} ${theme}`, async ({ page }, testInfo) => {
        test.setTimeout(120_000);
        await page.setViewportSize(viewport);
        await page.emulateMedia({ reducedMotion: "reduce" });
        for (const route of ["/dashboard", "/", "/org-hierarchy", "/titles", "/promotions", "/commendations", "/sanctions", "/reports", "/audit", "/imports", "/settings", "/account"]) {
          await page.goto(route);
          if (process.env.CAPTURE_UI) await page.waitForLoadState("networkidle");
          await page.locator(".language-select select").selectOption(language);
          await expect(page.locator("html")).toHaveAttribute("lang", language);
          await page.locator(`.theme-toggle button[title="${theme === "dark" ? "Dark" : "Light"} theme"]`).click();
          await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
          await expect(page.locator("main h1").first()).toBeVisible();
          await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
          if (route === "/") {
            await page.getByRole("button", { name: /Ada Lovelace/ }).first().click();
            await expect(page.getByRole("heading", { name: "Ada Lovelace" })).toBeVisible();
            for (let tab = 0; tab < 5; tab += 1) {
              await page.getByRole("tab").nth(tab).click();
              await expect(page.getByRole("tab").nth(tab)).toHaveAttribute("aria-selected", "true");
              if (process.env.CAPTURE_UI) await page.waitForLoadState("networkidle");
              if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath(`profile-${tab}.png`) });
            }
          }
          if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath(`${route.slice(1) || "employees"}.png`) });
        }
      });
    }
  }
}
