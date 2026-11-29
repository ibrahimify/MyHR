# Authenticated hosted verification — 2026-11-29

The employee, organization structure and title boundary passed against hosted
Supabase Postgres after a real administrator signed in through the MyHR UI.
This supersedes the rollback-only title probe as milestone evidence.

## Environment and scope

- Base revision: `353368cb50ffad13cff0c2fe43e03f68213487d3` (PR #51), plus
  the employee form loading guard included in this change.
- Next.js and FastAPI ran on loopback ports 3000 and 8000. Both used Supabase
  mode; Auth and Postgres were hosted in project `wqtrnxljvpvudhdblsrf`.
- Database migration head: `7d85d8f90680`. No DDL or migration was applied.
- The browser used a real Supabase session. Normal UI requests traversed JWT
  verification, active server-owned profile resolution and tenant-scoped API
  sessions. No dependency overrides, fabricated JWTs or local auth mode were
  used for hosted verification.
- The signed-in role was `admin`. Separate signed-in HR-officer and second-tenant
  accounts were not exercised. Cross-tenant targets were synthetic fixtures;
  restricted-role database checks complemented the authenticated API checks.
- This verifies hosted Auth/database integration, not public app deployment.
  Vercel and backend hosting remain future work.

## Completed checks

1. Through the browser, create and edit a uniquely marked synthetic title and
   organization unit; create an employee assigned to both, then edit its position.
   Read the committed results back through the authenticated API.
2. Reject a request without a bearer token with 401. Against a synthetic foreign
   tenant, reject employee detail and all three resource updates with 404; reject
   foreign title/unit deletes with 404. Verify foreign records are absent from
   employee searches, title/unit lists and employee relationship options.
3. Reject foreign title, organization unit and manager assignments on the own-tenant
   employee with 422, and a foreign unit-head assignment with 422. Protect the
   assigned title and unit from deletion with 409. Confirm the foreign fixture
   employee, title and unit remain unchanged.
4. Independently inspect the six committed create/update audit entries, then
   remove only the run-owned employee fixture using the database connection
   (employee deletion is not implemented in the API). Delete the title and unit
   through their signed-in browser dialogs. Inspect all eight audit entries:
   employee create/update, title create/update/delete and unit create/update/delete.
   Verify tenant, actor ID, actor username/name, parseable JSON snapshots and
   create/update/delete before/after semantics. Update snapshots differ.
5. As `myhr_api` with the signed-in subject and tenant claims, verify foreign
   employee, title, unit and audit IDs are invisible. Commit and repeat the role
   and foreign-audit visibility checks to verify transaction context reapplication.
6. Remove the synthetic foreign tenant and fixtures and only the run-owned audit
   rows. Assert zero remaining marked employees, titles, units, audit entries and
   organizations. Preserve shared reference counters to avoid reference reuse.

All checks above passed. Synthetic records used a random `HOSTED-` prefix;
interrupted test-driver attempts also completed bounded cleanup. Tokens stayed
in process memory; credentials, browser storage and temporary drivers/logs were
not added to version control.

## Failure found and fixed

On hosted latency, the employee edit form allowed Save while relationship
choices were loading. Disabled selects were omitted from FormData, producing
`title_id=0` and a 422 response. Save and the submit handler now require loaded
choices and no choices error. A focused browser regression delays those choices,
attempts early submission, then confirms that the successful edit preserves
title/unit relationships. Another check verifies that a choices failure prevents
saving. The hosted browser workflow passed after this fix.

## Validation and release gate

- Desktop: `python -m pytest tests -q` — 332 passed (453.20 seconds).
- Backend: `python -m pytest -q` from `backend` — 50 passed; one upstream
  AnyIO/Starlette deprecation warning.
- Hosted verification: committed mutations, isolation, eight audit entries and
  zero-residue cleanup passed.
- Focused browser regression: 2 passed (20.9 seconds).
- Full browser suite: 16 passed (48.1 seconds).
- Frontend lint and production build: passed after the fix.
- One read-only reviewer found no blocking issues in the supplied source diff,
  driver methodology and evidence excerpts. The reviewer could not access the
  filesystem directly and did not independently rerun tests or verify CI.
- Current PR/Web CI must pass before merging into `web`. Create `web-v0.2` only
  after the merged `web` revision also passes CI.

## Next milestone prompt

Continue MyHR Web with commendations and sanctions only. Read AGENTS.md and
docs/WEB_PORT_HANDOVER.md, inspect branch/status and preserve existing work.
Extract tenant-scoped shared services with atomic references and audit entries,
then add APIs and web workflows with dependency protections and synthetic-data
verification. Keep desktop behavior intact. Run focused checks and applicable
full suites once, then use one read-only reviewer. Update documentation, commit
and push; merge into web only after checks pass. Do not start promotions, public
deployment or another feature, and do not commit credentials or temporary files.


## Commendations and sanctions follow-up (2026-11-30)

Real browser sign-in and authenticated hosted commendation/sanction issuance,
cap enforcement, team skips, sanction resolution, tenant denial, six committed
audit snapshots and zero-residue synthetic cleanup passed. A bounded five-second
JWT clock tolerance fixes observed fresh-token rejection from small clock skew.
See [complete milestone evidence and next-chat prompt](WEB_COMMENDATIONS_SANCTIONS.md).
