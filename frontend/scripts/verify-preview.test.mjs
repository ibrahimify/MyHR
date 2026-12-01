import { spawnSync } from "node:child_process";
import assert from "node:assert/strict";
import test from "node:test";

const valid = { NEXT_PUBLIC_AUTH_MODE: "supabase", NEXT_PUBLIC_API_URL: "https://api.example.com",
  NEXT_PUBLIC_SUPABASE_URL: "https://auth.example.com", NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: "sb_publishable_syntheticexample" };
const run = (extra) => spawnSync(process.execPath, ["scripts/verify-preview.mjs"], { env: { ...process.env, ...valid, ...extra }, encoding: "utf8" });
test("accepts a public preview configuration", () => assert.equal(run({}).status, 0));
test("rejects local auth, insecure URLs and secret keys without revealing them", () => {
  for (const extra of [{ NEXT_PUBLIC_AUTH_MODE: "local" }, { NEXT_PUBLIC_API_URL: "http://api.example.com" },
    { NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: "sb_secret_syntheticexample" }]) {
    const result = run(extra);
    assert.equal(result.status, 1);
    assert.ok(!result.stderr.includes("sb_secret_syntheticexample"));
  }
});
