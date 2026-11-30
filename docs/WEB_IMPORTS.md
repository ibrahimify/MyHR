# Bulk import and background jobs — 2026-11-30

**Current follow-up:** [completion implementation and release gate](WEB_AUDIT_IMPORT_COMPLETION.md)
updates the historical limitations below. Desktop onboarding parity, built-in
recovery/retention, complete audit exports and multilingual PDF are implemented
on the closure branch. Hosted verification and merge are still gated by database
network access. The original milestone evidence below remains historical.


Import implementation is tracked in PR #57 targeting `web`. Required checks
must pass on its exact final head before merging.

Audit PR #56 is merged at `125a7c97b99a86c34131f92b5bfe53acb3d69430`.
Its merged Web CI run `46371916258` passed on that exact revision. The import
branch was advanced to that checkpoint without discarding its working changes.

## Web contract and desktop compatibility

Administrators use `/imports` to download the template, upload CSV, preview
row validation, explicitly acknowledge partial success and start a background
job. Recent jobs, progress polling and per-row results survive page reloads.
The API is under `/api/imports`: template, preview, submission, latest 20 jobs,
job detail and explicit resume. All routes require an active administrator;
all job queries include the verified organization ID independently of RLS.
Clients cannot supply a tenant, actor or generated employee reference.

The desktop importer was studied and remains unchanged: it supports CSV/XLSX,
degree-based title selection, named hierarchy creation, custom employee IDs,
manager wiring and optional historical commendations/sanctions/performance.
This first web import contract accepts the existing `EmployeeCreate` fields as
CSV columns and resolves explicit existing `title_id`, `org_unit_id` and
`reports_to_id` relationships. It rejects unsupported/duplicate headers instead
of silently dropping desktop fields. XLSX, custom IDs, hierarchy creation from
names, same-file forward manager references and historical imports are not yet
web parity. Create managers before their reports. This limitation is explained
in the UI before upload; exporting a desktop onboarding file directly to this
web importer requires conversion to the web template.

Maximums: 500 nonblank records, 1 MB, three unfinished jobs per tenant,
20 jobs in the recent list. Logical row numbers count nonblank CSV records,
starting at one after the header. Template columns include private employee
fields; access to the entire import workflow is administrator-only.

## Transaction, duplicate and recovery semantics

- Job submission returns HTTP 202, a UUID job ID and `Location`. A UUID request
  key is unique per tenant. Same key plus identical canonical rows returns the
  same job; changed rows with that key return 409. The browser retains the key
  when submission fails. This protects ambiguous network retries.
- Valid rows create new employees; existing employees are never overwritten.
  Work email is normalized and compared case-insensitively within the tenant,
  including earlier committed rows. Shared employee create/update now use the
  same organization lock and email check, closing races with normal web writes.
  Names alone do not establish identity; rows without work email can be newly
  imported again under a new request key. Existing duplicate data is not changed.
- Validation checks schema/required fields, finite positive salary, join date,
  date-of-birth ordering, salary band and all referenced tenant-owned titles,
  units and active managers. It is repeated during processing; preview is not
  a reservation or guarantee. Generated references use the existing atomic
  tenant counter and shared employee service.
- Each worker transaction locks organization then tenant/job, validates the
  submitting administrator is still active, and processes one pending row.
  A nested savepoint isolates expected row errors. Successful employee creation,
  reference increment, `employee.create` snapshot and row checkpoint commit
  together. Invalid rows get a result and no employee. Earlier successes remain
  committed when another row fails.
- The final row atomically adds one `import.bulk_employees` summary with job ID
  and counts, clears raw uploaded rows and sets `completed` or
  `completed_with_errors`. Result counters have denominators (`processed/total`,
  imported and invalid). Invalid rows are terminal; correct them into a new file.
- An unexpected failure rolls back the current row and marks the job
  `interrupted` with a generic error, never a raw database exception. If the
  database is unavailable, its last durable checkpoint remains recoverable.
  Resume processes only rows after the committed checkpoint. Only the submitting
  administrator may resume, and a running job needs 60 seconds without progress.
  Deactivated submitters require restored authorization. Completed jobs reject
  resume. Duplicate worker delivery does not repeat committed rows or summaries.
- Python sqlite3 requires an explicit outer `BEGIN IMMEDIATE` before the
  savepoint; otherwise releasing its first savepoint can commit an employee
  ahead of its checkpoint. An injected final-summary interruption tests this
  exact failure and verifies both rollback and successful resume.

## Runtime and schema

The API includes a two-thread executor with at most eight scheduled tasks.
Workers use independent backend sessions and install the verified tenant/sub/role
claims before any SQL. PostgreSQL role/claims are reapplied on every transaction.
There is no broker, cron or production background-service dependency.

Jobs are durable in `import_job`; a process restart may leave a queued/running
job requiring the explicit Resume control. GET polling never changes job state.
Executor saturation leaves a durable queued job; resume after capacity becomes
available. Scheduling is not an always-on distributed dispatcher. Work is
serialized per organization, and local transactions are conservatively serialized
within a process. Large-organization throughput and synchronous preview latency
need profiling. Interrupted uploads remain in the restricted database until
resumed/completed; no automatic retention or cancellation policy is implemented.

Alembic head is `a27c0b96d431`. The additive job table has organization/user FKs,
tenant/request-key uniqueness, tenant index, FORCE RLS and explicit tenant policy.
`myhr_api` gets SELECT/INSERT/UPDATE; anon, authenticated and PUBLIC privileges
are revoked. No new service key is exposed. Writes outside the shared services
must follow the organization locking/duplicate protocol; email uniqueness is
service-enforced rather than a newly imposed constraint on existing data.

Migration validation: SQLite upgrade/downgrade, PostgreSQL SQL compilation and
a rollback-only hosted transaction tested the quoted user FK, RLS/force flags,
restricted grants and foreign-job invisibility. The entire probe schema/data
was rolled back. Alembic then applied the tested migration to hosted Postgres.
A separate Supabase database branch was unavailable through the connected tools;
the rollback-only probe was the hosted pre-application check.

## Verification and cleanup

- Full desktop: 332 passed in 414.96 seconds.
- Full backend: 83 passed before two final test-only additions. Final focused
  import tests: seven passed, including duplicate worker delivery and normal web
  create/update duplicate-email rejection. Final CI runs all 85 backend tests.
- Full browser: 27 passed; one new test used the wrong demo title name. After
  correcting the fixture lookup, both import workflows passed in 27.7 seconds.
  Final CI runs all 28 workflows. The tests exercise real asynchronous imports,
  partial results, repeat selection/polling, acknowledgement and denial.
- Frontend lint and production build passed. Desktop/mobile screenshots inspected.
- Real Supabase sign-in used normal JWT/profile/session dependencies against
  hosted Postgres. Two simultaneous same-key submissions returned one job.
  Six rows produced exactly two imported/four invalid results, rejecting a
  duplicate email and foreign title, unit and manager. Foreign job list/detail/
  resume were denied; completed resume and changed-key payload returned 409;
  unauthenticated access returned 401. Restricted-role checks hid foreign jobs
  across commits. Imported manager/unit/salary data was read back independently.
- Exactly two employee audits and one import summary had expected actor/tenant
  and parseable snapshots. The foreign job and manager remained unchanged.
  Cleanup removed only run-owned jobs, imported/fixture employees, their two
  employee audits and summary, synthetic titles/units/profile/organization.
  Zero employee/job/audit/organization residue was asserted; shared atomic
  counters were preserved. Drivers/manifests/credentials remain ignored.
- Hosted verification used authenticated API access; local browser tests used
  disposable SQLite. This is hosted integration, not public deployment or a
  separate signed-in HR/second-tenant account matrix.
- The single final read-only reviewer had no filesystem/execution access. It
  reviewed supplied design facts, found no confirmed blockers, and explicitly
  could not verify the actual diff. The primary agent directly checked tenant
  predicates, worker claim initialization, shared organization locks and migration
  SQL/grants against those facts. This does not replace an independent diff review.

No anomaly scoring or personnel decision automation was added. No research
holdout was generated, inspected, scored or unlocked.
