// Run before a public preview build. Never echo configuration values.
function httpsOrigin(value) {
  try {
    const url = new URL(value);
    return url.protocol === "https:" && !url.username && !url.password && url.pathname === "/" &&
      !url.search && !url.hash && !url.hostname.includes("*") &&
      !["localhost", "127.0.0.1", "[::1]"].includes(url.hostname);
  } catch { return false; }
}
function publicKey(value) {
  if (value.startsWith("sb_publishable_") && value.length > 20) return true;
  try {
    const pieces = value.split(".");
    return pieces.length === 3 && JSON.parse(Buffer.from(pieces[1], "base64url").toString()).role === "anon";
  } catch { return false; }
}
const errors = [];
if (process.env.NEXT_PUBLIC_AUTH_MODE !== "supabase") errors.push("NEXT_PUBLIC_AUTH_MODE must be supabase");
if (!httpsOrigin(process.env.NEXT_PUBLIC_API_URL || "")) errors.push("NEXT_PUBLIC_API_URL must be an HTTPS origin");
if (!httpsOrigin(process.env.NEXT_PUBLIC_SUPABASE_URL || "")) errors.push("NEXT_PUBLIC_SUPABASE_URL must be an HTTPS origin");
if (!publicKey(process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY || "")) errors.push("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY must be a public key");
if (errors.length) { process.stderr.write(`Preview configuration invalid: ${errors.join("; ")}\n`); process.exit(1); }
