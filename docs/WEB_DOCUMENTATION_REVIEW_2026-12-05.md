# Web documentation and service review

Date: December 5, 2026

The web checkout was updated by fast-forward to `19323f486330645a27e4f88f3ee7c675901bea41`.
The `feat/web-faithful-parity` branch was already merged through PR #85; no second
merge or deletion of its checkout was required.

## Public service checks

These checks used a fresh browser context without a hosted account session.

| Check | Result |
| --- | --- |
| Vercel deployment status for the reviewed revision | Success |
| Public `/login` page | HTTP 200; sign-in control rendered; no browser JavaScript errors |
| Render `/health` | HTTP 200, status `ok`, revision matches reviewed source |
| Employee API without authentication | HTTP 401 |
| CORS preflight from the published frontend origin | HTTP 200; exact frontend origin allowed |
| Supabase Auth health | HTTP 200 |
| Supabase public Auth settings | HTTP 200 |
| Supabase database API without an account session | HTTP 401; database contents were not inspected |
| Supabase JWT signing-key endpoint | HTTP 200; one public signing key |

Only published frontend configuration was used to resolve the service endpoints.
No database credentials or private keys were read, published or changed. No hosted
employee records, accounts, schema or hosting settings were modified.

These are availability and access-boundary checks. They do not establish database
integrity, backup recovery, email delivery, authenticated role behavior or complete
production readiness. Earlier workflow acceptance remains documented in the
[release record](WEB_RELEASE_READINESS_2026-12-04.md).

## Documentation scope

The README now points directly to `/login`, explains the stack and the distinct
purposes of the desktop and web interfaces, and documents data separation and
hosting limitations. The repository owner's MIT license selection is reflected
on the web branch. Desktop guides link to PDF versions on the thesis branch and
are explicitly identified as desktop documentation.

## Recording validation

The recorder uses isolated loopback services and disposable local authentication.
The hosted login page is shown without entering credentials. Windows native
window capture returned black frames and was rejected. The published recording
uses genuine Playwright page video with an explicitly illustrative browser frame.
Tab labels are presentation elements, not evidence of other open windows.
Playback remains at the recorded speed instead of compressing the workflow into
30 seconds. Raw video, environment files and diagnostic screenshots stay ignored.

Validation completed: production frontend build, both preview-configuration tests,
JavaScript/Python recorder syntax checks, relative README links, no em dashes,
MP4/GIF checksums and duration agreement. The final walkthrough is approximately
84 seconds. Sampled frames were visually inspected for the hosted login, populated
charts, profile/performance views, dark theme and hierarchy. The recorder reported
zero browser errors and zero employee API mutation requests. The source database
SHA-256 was unchanged before and after capture.
