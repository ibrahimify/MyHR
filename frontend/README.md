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

The public website is [GitHub Pages](https://ibrahimify.github.io/MyHR/).
The web application also retains `/welcome`; its Windows link defaults to the
unsigned [v1.0.2 installer](https://github.com/ibrahimify/MyHR/releases/download/v1.0.2/MyHR-setup.exe).
`MYHR_WINDOWS_DOWNLOAD_URL` can override it at build time; an empty or invalid
value hides the link.

Vercel uses `frontend` as its root and `web` as its production branch.
`vercel.json` excludes `feat/landing-page`, which deploys through GitHub Pages.
Required hosted public settings are checked by `scripts/verify-preview.mjs`.
See [deployment configuration](../docs/WEB_PREVIEW_DEPLOYMENT.md).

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
[web application guide](../docs/WEB_APPLICATION.md) for usage and development.
