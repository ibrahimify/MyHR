# MyHR Frontend

Next.js App Router frontend for the MyHR web platform.

## Current status

The responsive employee directory supports list, detail, search, filtering,
create and update workflows. Supabase email/password sign-in, session tracking,
sign-out and bearer-token API requests are implemented. Hosted use requires a
linked MyHR profile; local browser tests use the isolated development mode.

## Development

```powershell
npm ci
Copy-Item .env.example .env.local
npm run dev
```

Open `http://localhost:3000`.

The public product page is available at `/welcome`; its web button opens the
existing workspace. The default Windows link points to the tested unsigned
preview release. `MYHR_WINDOWS_DOWNLOAD_URL` can override it at build time;
set an empty or invalid value to hide the link. Verify any replacement artifact
before changing this setting.
The public preview is at https://project-lw3ef.vercel.app/welcome. The default
installer is an unsigned GitHub prerelease; verify its checksum before use.

## Checks

```powershell
npm run lint
npm run build
npx playwright test --config playwright.welcome-auth.config.ts
```

## Dependency security checkpoint

On 2026-12-01, the lockfile was updated from dev-only `cross-spawn` 7.0.6 to
7.1.2, within ESLint's existing compatible range, for the Windows batch-file
command-injection advisory [GHSA-ghv9-86vm-4v8m](https://github.com/advisories/GHSA-ghv9-86vm-4v8m).
Both `npm audit` (including development dependencies) and
`npm audit --omit=dev` reported zero vulnerabilities at the time of the check.
Audit results are a point-in-time dependency check, not a guarantee about
application behavior or future advisories.

## Boundaries

- Reuse the established MyHR information architecture and terminology.
- Treat the FastAPI OpenAPI contract as the source of truth for server data.
- Never place Supabase service-role keys or database credentials in frontend
  environment variables.
- Browser-visible Supabase values must be limited to intentionally public
  configuration, with authorization enforced by the backend and RLS.
- Do not expose desktop demonstration credentials in the web interface.

See the repository [README](../README.md) and
[Web Port Handover](../docs/WEB_PORT_HANDOVER.md) for architecture and roadmap.
