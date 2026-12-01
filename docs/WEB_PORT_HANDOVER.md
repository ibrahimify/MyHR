# MyHR Web Port Handover

## Public landing checkpoint

The public `/welcome` page introduces MyHR and links to the existing workspace.
Its installer button appears only with a configured HTTPS URL; no download or
deployed URL has been asserted. Focused Playwright checks passed in local mode
(2) and synthetic Supabase mode (1), including public access and the login
redirect. Frontend lint and production build passed. A read-only reviewer
inspected the actual implementation diff and found no blocking issue; invalid
URL variants, signed-in routing, and the public deployment were not separately
exercised. At that checkpoint, the release URL was not yet configured.

The landing page now defaults to the tested unsigned Windows preview at
https://github.com/ibrahimify/MyHR/releases/tag/windows-preview-2026.12.01.
The executable's public HTTP response and GitHub asset digest were verified;
hosting of the landing page itself remains unverified.

Engineering checkpoint for continuing the web port. It contains no credentials.

## Goal

Add a web version of the existing MyHR desktop app (PySide6 + SQLite) without
touching the desktop. End deliverables:

1. A live web app URL (Vercel) that works like the desktop app.
2. A downloadable Windows setup.exe for the desktop app.
3. A minimalist public landing page offering both ("Use web version" /
   "Download for Windows").
4. A platform (MASTER) admin panel for managing organizations.

Architecture (Path A): one FastAPI backend reuses the existing Python
`src/services` and `src/database` layers; a Next.js frontend talks to it; the
PySide6 desktop stays as-is on local SQLite.

## Decisions (locked)

- Repo layout: monorepo on branch `web`, with `backend/` (FastAPI) and
  `frontend/` (Next.js) alongside the existing `src/` desktop code.
- Frontend: Next.js (App Router) + TypeScript + Tailwind CSS + Framer Motion.
  Follow the Google style guide for frontend source.
- Backend: FastAPI + SQLAlchemy, engine switched by env var
  `MYHR_DATABASE_URL` (defaults to an isolated `.scratch/web-local.db`; the
  desktop database is never selected implicitly).
- Database: Supabase Postgres. Project ref `wqtrnxljvpvudhdblsrf`.
- Multi-tenancy: option C, "tenant-ready". Add one `organization` table and an
  `organization_id` FK on 11 business tables, seed one default org, enforce with
  a tenant-scoping dependency and Supabase RLS. Single-org behavior for now.
- Roles: keep `admin` and `hr_officer`; reserve a new `superadmin` for the
  platform MASTER panel. Web auth via Supabase Auth; `SystemUser` becomes a
  role/profile table. Do NOT ship the desktop seed passwords to the cloud.
- UI fidelity: feature-identical to the desktop, but a clean modern web look
  (not a pixel copy of the Qt UI).
- Desktop: local SQLite, untouched. Cloud is optional for desktop, later.
- Landing page: product name "MyHR", no tagline, restrained minimalist design
  (Linear/Vercel/Resend style). Footer has the author name plus
  https://linkedin.com/in/ibrahimify and https://github.com/ibrahimify.

## Branch / commit / safety rules

- Integrate web work through short feature branches targeting `web`.
- Never touch `master`, `thesis`, `research`, or the tag `tdk-2026-submission`.
- Never force-push, reset --hard, or `git clean`.
- Commit messages are plain, imperative and specific to the change.
- `.gitignore` excludes local planning, temporary configuration and environment
  files. Keep those files and generated outputs out of the committed tree.
- The existing desktop test suite (332 tests plus 17 subtests) must stay green
  after every phase (`python -m pytest tests` from repo root). Record the result
  in the commit.
- Tag milestones: `web-v0.1` (done, scaffold), `web-v0.2` (on Supabase),
  `web-v1.0` (parity + landing page).

## Status so far

- Phase 0 (done): a local API contract maps every table, the 10 feature areas
  to REST endpoints, the auth model, SQLite coupling to fix and the tenancy-C
  foreign-key plan. It is the implementation map. If the ignored local copy is
  unavailable, regenerate it by reading `src/database/models.py`,
  `src/database/connection.py`, `src/services/*` and `src/ui/pages/*`.
- Phase 1 (done): branch `web` + tag `web-v0.1`, pushed. Monorepo scaffold:
  `backend/` FastAPI with `/health` and env-switchable engine, reusing
  `src.database` and `src.services` (no duplication); `frontend/` Next.js +
  Tailwind + Framer Motion placeholder; `.github/workflows/web-ci.yml` runs
  backend pytest + frontend build. Desktop suite now has 332 tests plus 17
  subtests passing.
- Phase 2 (hosted schema complete): the shared models now include the default organization,
  tenant FKs and scoped uniqueness; Alembic owns the web schema; reference IDs
  use atomic tenant-scoped counters. Migration and compatibility tests run on
  SQLite, and the migration compiles as PostgreSQL SQL. The migrations are
  applied to Supabase and 14 RLS policies passed a
  rollback-only cross-tenant probe. The hosted database is at Alembic head.
- Local employee milestone (implemented and verified): `EmployeeService`
  provides tenant-scoped list, detail, create and update operations with
  relationship validation, manager-cycle prevention, atomic reference IDs and
  audit entries. FastAPI exposes the service under `/api/employees`. The
  responsive Next.js directory supports search, status filters, details and
  create/edit forms. A guarded seed command creates isolated SQLite demo data.
  Backend tests, frontend lint/build and reproducible browser tests pass.
  The browser suite covers the real create/edit workflow on a disposable
  database plus failure states, request races and mobile layout.
- Authentication milestone (implemented and linked): the
  Next.js client provides sign-in, session tracking and sign-out. FastAPI
  verifies ES256 Supabase JWTs, maps the subject to an active `SystemUser`, and
  reapplies a restricted `myhr_api` role plus tenant claims after every
  transaction. The first Auth administrator is linked and sign-in succeeds.
  Signed-in hosted verification passed on 2026-11-29; see
  [verification evidence](WEB_HOSTED_VERIFICATION.md). Tag `web-v0.2` only after
  the merged revision passes Web CI.
- Organization structure milestone (implemented and locally verified): shared
  service operations list, create, update and delete tenant-owned units. They
  enforce the desktop parent-type contract, prevent cycles, validate active
  leaders, protect non-empty units and write audit entries atomically. FastAPI
  exposes `/api/org-units`; the responsive web workspace provides a navigable
  hierarchy, detail view and guarded forms in the shared application shell.
  The full desktop suite passed 332 tests, the backend suite passed 41 tests,
  and all 11 browser workflows passed. Light, dark, desktop and mobile renders
  were inspected from the real application.
- Job-title milestone (implemented and locally verified): shared service
  operations list, create, update and delete tenant-owned titles with complete
  salary-band validation, case-insensitive identity checks and atomic audit
  entries. Titles referenced by employees, progression rules or promotion
  history are protected from deletion. FastAPI exposes `/api/titles`; the web
  workspace provides search, policy and compensation details, accessible
  create/edit dialogs and guarded deletion. Backend, production-build and
  desktop/mobile browser checks pass, and light and dark renders were inspected.
  Closeout (2026-11-29): 8 focused title tests, all 49 backend tests and all 13
  browser tests passed; frontend lint/build passed. Generated Playwright
  artifacts are excluded from lint to prevent a results-directory race.
  A hosted rollback-only probe verified migration head `7d85d8f90680`, title
  CRUD as `myhr_api`, tenant isolation, audit snapshots and role reapplication
  after commits/rollbacks. Synthetic tenant, user, title and audit rows were
  rolled back. This does not replace the signed-in hosted browser smoke test.
  Closeout fixes serialize title identity checks per tenant, return a conflict
  on concurrent deletion dependencies and ignore stale refresh responses.
  Post-fix validation passed 9 focused backend and 3 title browser tests,
  lint/build and the hosted probe. One read-only reviewer assessed the supplied
  source and patches, with no remaining blocking findings; the reviewer session
  could not access the filesystem directly. Case-insensitive identity checks
  rely on writes going through the shared title service.
  The full desktop regression suite passed all 332 tests (581.55 seconds).
- Authenticated hosted milestone (verified 2026-11-29): a real signed-in admin
  completed employee create/edit and organization/title create/edit/delete
  against hosted Postgres. Authenticated API checks rejected foreign reads,
  writes, deletes and relationship assignments; `myhr_api` could not see foreign
  business or audit fixtures across transaction boundaries. All eight committed
  audit entries had the expected actor, tenant and before/after snapshots.
  Synthetic business, audit and foreign-tenant fixtures were removed and zero
  residue verified; shared reference counters were preserved. Hosted latency
  exposed an employee edit submission race while choices loaded; Save and the
  handler now require successfully loaded choices. This proves hosted Auth and
  database integration with a loopback app, not a deployed public application.
  See [scope, evidence and next prompt](WEB_HOSTED_VERIFICATION.md).
  Validation: 332 desktop tests, 50 backend tests, 2 focused browser regressions
  and all 16 browser tests passed; frontend lint and production build passed.
  One read-only reviewer found no blocking issues in supplied source/evidence;
  the reviewer could not independently access the filesystem or rerun checks.

## Commendations and sanctions milestone

Implemented shared tenant-scoped services, desktop mutation extraction, API
endpoints and responsive web workflows on `feature/commendations-sanctions`
(PR #53), starting from merged PR #52/tag `web-v0.2`. All 332 desktop tests,
65 backend tests and all 19 browser workflows passed; frontend lint/build passed.
Real signed-in hosted individual/team issuance, cap/team-skip behavior, sanction
issuance/resolution, tenant denial, six committed audit snapshots and zero-residue
cleanup passed on 2026-11-30. A five-second JWT clock tolerance fixes fresh-token
rejection caused by small Auth/API clock skew. One source-only read-only reviewer
found no blockers; independent filesystem access was unavailable to it.
Merge only after the final PR revision passes CI. See
[milestone evidence, limitations and next prompt](WEB_COMMENDATIONS_SANCTIONS.md).
Authorized local sign-in is documented in the ignored
`.scratch/LOCAL_AUTH_HANDOVER.md` when available; never print or commit credentials.

## Promotions and salary progression milestone

Shared manual approval services and web candidate, increment, policy and history
workflows are implemented. Desktop behavior is retained through shared mutation
calls. Stale reviews, duplicate/concurrent approvals and foreign targets are
rejected; financial updates/history/audits commit atomically. Hosted real sign-in,
manual UI approvals, simultaneous-request rejection, five audit entries and
synthetic cleanup passed. See [evidence and limits](WEB_PROGRESSION.md).

## Key facts from the API contract (summary)

- 12 tables, integer autoincrement PKs, named enums (Postgres-friendly).
- Pure/reusable now: `src/services/promotion_policy.py`,
  `src/services/reporting_service.py`, and the read/compute helpers in
  `connection.py` (promotion race, scoring, evidence).
- Biggest job: CRUD for employees/org-units/commendations/sanctions/titles/users
  lives inside the Qt pages, not in a reusable layer. Extract it into a shared
  service module both the API and desktop can call. Keep `log_action` as the
  single audit entry behind every mutating endpoint; preserve the existing
  audit-action vocabulary.
- Auth today: two roles, unsalted SHA-256, seed accounts admin/admin123 and
  hr_officer/hr123. Only gate: settings is admin-only. For web, use Supabase
  Auth and a salted KDF; never ship those seed passwords to the cloud.
- SQLite coupling to replace for Postgres: engine URL, PRAGMA-based migrations
  (use Alembic instead), and the settings file-copy backup + integrity check
  (drop/replace; Supabase handles backups).
- Remaining concurrency work: employee references now use atomic tenant
  counters. Commendation and sanction
  services now use these counters; future reference-based writes must do likewise.
- Background jobs needed: anomaly-detection demo (sklearn, already out-of-process
  on desktop) and bulk import. Return a job id and poll; never run synchronously.
- Anomaly scores are human-review-only. The API must never wire them into any
  write/personnel path. (Project rule.)

## Tenancy C

employee, org_unit, title, promotion_rule, commendation, sanction,
promotion_history, salary_increment_history, performance_score, audit_log,
system_user. Seed one default `organization` row in the init/seed path and
backfill existing rows to it. Leave `commendation_employee` (junction)
unscoped. When tenancy is enabled, `username` is unique per org (not global),
and the ref/ID generators scope their counters per org.

## Supabase access

- Preferred: use the Supabase MCP server (project ref `wqtrnxljvpvudhdblsrf`),
  so no password is in code. The hosted/npx server needs a
  `SUPABASE_ACCESS_TOKEN` env var; create a token in Supabase under
  Account -> Access Tokens with Database = Read-write, Migrations = Read-write,
  everything else Read. Put the token in an env var, never in a committed file.
  MCP tools include apply_migration, execute_sql, list_tables, list_migrations,
  list_branches, get_project_url, get_advisors.
- Alternative: a Postgres connection string from Supabase
  (Project Settings -> Database -> Connection string, Session pooler), placed in
  `backend/.env` as `MYHR_DATABASE_URL` (that file is git-ignored).
- Recommended workflow: build and test migrations on a Supabase DATABASE BRANCH
  first, review, then merge to production. Do not run untested DDL against the
  production database.

## Next up

Audit-log inspection is implemented on `feature/audit-inspection`. See
[audit behavior, hosted cleanup and review limits](WEB_AUDIT.md). It starts at
confirmed reporting merge `fd163a3409c45911c711fb2f151fb9454cc5c619` (PR #55).
Progression PR #54 and reporting PR #55 are both merged and their merged CI passed.
Audit validation: 332 desktop tests (450.43s), 78 backend tests, 24 existing
browser workflows plus 2 final focused audit workflows passed; lint/build and
authenticated hosted verification passed, with zero synthetic residue.
The read-only review was limited to supplied implementation excerpts.

1. Progression PR #54 and reporting PR #55 are merged. Audit inspection PR #56
   is merged at `125a7c97b99a86c34131f92b5bfe53acb3d69430`; exact merged Web CI
   `46371916258` passed. Audit PR head was
   `15e306a404faa1340c60d60037638a16a2adcf13` and all its checks passed.
2. Bulk import/background jobs are implemented in PR #57 on `feature/bulk-import-jobs`.
   Merge gate: required checks on the exact final PR head; inspect PR #57 and
   merged-web CI for the integration checkpoint.
   See [contract, transaction/recovery semantics, hosted evidence and limits](WEB_IMPORTS.md).
   Hosted Alembic head is `a27c0b96d431`; the tested additive job migration was
   applied after SQLite/SQL-generation tests and a fully rolled-back hosted probe.
   Authenticated six-row import produced two successes/four invalid rows, one
   idempotent job from simultaneous submissions, three audit entries and zero
   run-owned residue after bounded cleanup. Shared reference counters remain.
3. Full desktop regression passed 332 tests (414.96s); full backend passed 83
   before two final test-only additions, and all seven final import tests passed.
   Browser: 27 full-suite passes plus two final focused import passes; lint/build
   passed. Final CI must include all 85 backend tests and 28 browser workflows.
   Read-only reviewers lacked filesystem access and reviewed supplied excerpts/
   design facts only. Neither review independently verified the actual diff.
4. Next proposed major milestones: organization settings/user administration,
   then a human-review-only anomaly workspace. See the detailed
   [next-chat prompt and recommended settings](WEB_NEXT_MILESTONES.md).
   Keep anomaly detection separate from personnel mutations and research holdouts.

Deployment, landing, packaging and platform administration remain later work.

## Security note

Completion follow-up PR [#58](https://github.com/ibrahimify/MyHR/pull/58) is in
final release verification. Source checkpoint a30afc740de0e629aacf975ffa427451c5e0e712
passed Web CI46469282213 (332 desktop,98 backend,30 browser,frontend/security).
Hosted access is restored; b6d7038f0b51 applied after rollback probe. Authenticated
onboarding/history/jobs/audit/tenant isolation passed with zero fixture residue.
A PostgreSQL grouping defect was fixed and affected checks passed; inspect final
head CI before merge and merged-web CI afterwards. See
[completion evidence](WEB_AUDIT_IMPORT_COMPLETION.md), [current checkpoint](WEB_COMPLETION_RESUME.md)
and [remaining delivery plan](WEB_DELIVERY_ROADMAP.md). The last pre58 released
web checkpoint is 2d3efb43b515559c08367988f18ab35bfbf633b4 (PR57).

Keep credentials in environment variables or git-ignored `.env` files. Rotate
any credential that may have been exposed; never place secrets in source,
issues, pull requests or documentation.
