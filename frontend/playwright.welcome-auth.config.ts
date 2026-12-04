import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  testMatch: "welcome-auth.spec.ts",
  workers: 1,
  use: { baseURL: "http://127.0.0.1:3101" },
  webServer: {
    command: "npm run dev -- --hostname 127.0.0.1 --port 3101",
    url: "http://127.0.0.1:3101/welcome",
    timeout: 120_000,
    reuseExistingServer: false,
    env: {
      NEXT_PUBLIC_AUTH_MODE: "supabase",
      NEXT_PUBLIC_SUPABASE_URL: "https://auth.invalid",
      NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: "synthetic-test-key",
      NEXT_PUBLIC_DEMO_ADMIN_EMAIL: "admin@demo.example.invalid",
      NEXT_PUBLIC_DEMO_HR_EMAIL: "hr@demo.example.invalid",
      MYHR_WINDOWS_DOWNLOAD_URL: "https://downloads.invalid/MyHR-Setup.exe",
    },
  },
});
