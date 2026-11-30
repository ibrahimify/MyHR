# Audit/import completion follow-up — 2026-11-30

This follow-up closes the engineering gaps documented after PRs #56 and #57.
It is draft PR [#58](https://github.com/ibrahimify/MyHR/pull/58) on
`feature/import-parity-recovery`, awaiting final exact-head CI and merge. The overnight goal is active;
[delivery roadmap](WEB_DELIVERY_ROADMAP.md) tracks the remaining product work.
The pause checkpoint `1849e32` is preserved in history.

## Delivered implementation

- Shared desktop onboarding columns and pure conversion helpers, without Qt
  dependencies in the API. CSV and XLSX templates/upload support both desktop
  onboarding and existing numeric relationship IDs.
- Degree-based starting titles; named division/department/unit/team paths;
  custom employee IDs; same-file forward manager references and cycle errors;
  historical commendations, sanctions and weighted performance reviews.
- Explicit tenant checks on every relationship. Ambiguous existing manager IDs/
  emails fail validation. No existing employee is overwritten. Generated atomic
  references advance beyond custom EMP suffixes even with an existing counter.
- Durable per-row transactions include employee, hierarchy, history, references,
  audit and job checkpoint. Restart/retry processes only uncommitted rows;
  completed invalid rows require a corrected new submission. Idempotency is
  tenant scoped and retained after purge.
- Built-in API lifespan dispatcher; queued/stale work recovers without a broker.
  Every row revalidates the active administrator and original Auth link. Manual
  resume requires the submitter; any current tenant administrator can cancel.
  Cancellation retains committed employees. Inactive uploads expire after seven
  days; terminal row results purge after thirty days (configurable). Counts,
  request identity and audit remain. Automatic actions have a system actor.
- Job history pagination, row-results CSV, explicit cancel and purge controls.
  Poll responses predating a mutation cannot overwrite its result.
- Audit statistics and actor/target choices match relevant desktop behavior and
  remain tenant scoped. All matching events export without the old 2,000 cap.
  One statement cursor fetches 200 records at a time into a disk spool; exports
  finish and record their audit event before response bytes are sent. The PDF
  canvas retains document/page structures until save; this is not a claim of
  constant total PDF memory usage.
- Literal PDF text with bundled OFL Latin/Greek/Cyrillic, Arabic and CJK fonts.
  Arabic shaping and bidi are explicit. Invisible controls/unsupported glyphs
  appear as Unicode code points; CSV preserves canonical Unicode. PDF copy/paste
  can expose presentation forms or reader-dependent bidi ordering. CJK regional
  shapes use SC. Font licenses, immutable sources and checksums are committed.
- Additive migration `b6d7038f0b51` indexes job discovery/history and tenant audit
  time/id paging. No new external background infrastructure is required.

## Validation

- Full backend: 96 passed in 54.45s before final XLSX/Auth-link hardening.
- Affected import tests after parser hardening: 16 passed in 12.19s. Final
  completion/restart run passed ten tests; its new Auth-link fixture initially
  used a non-UUID value, then passed after correction (1 passed in 5.01s).
  Exact-source CI confirmed **98 backend tests passed**.
- Full browser: 29 passed, one new XLSX test fixture failed because the disposable
  demo intentionally has no degree-specific starting title. The fixture now
  creates its own BSc title with the complete API contract; the final real XLSX
  and cancellation/paging workflows passed (2 tests in 35.4s). Exact-source CI
  passed all **30 browser workflows**.
- Frontend lint and production build passed after final UI polling changes.
- Full desktop suite: 332 passed in 636.64s.
- SQLite/SQL generation migration checks passed. Audit tests exercise a 10,000
  event own/foreign dataset, indexed paging, 5,000-row export isolation and an
  export exceeding 2,000 events with exact logged count. A 500-row import preview
  uses at most three SELECT queries.
- Multilingual PDF rendered and inspected; Latin/Greek/Cyrillic/Chinese/Japanese/
  Korean/Arabic paint correctly, literal markup remains literal and unsupported
  emoji is represented explicitly.
- One final read-only reviewer found no confirmed code blockers in supplied
  actual critical source functions. Its environment had no filesystem/execution
  tools: no full original/final diff, independent execution, full test bodies,
  onboarding history helper, final parser, PDF writer, RLS/session configuration
  or surrounding frontend inspection. The primary agent inspected these locally.
  This is a limited source review, not independent full-diff approval.

Exact-source Web CI **46468123437** passed on
`b3f73a40b2af710906de60ec46b8a6704703e6db`: all four required jobs and
GitGuardian checks passed. This pause update changes documentation/license
whitespace only; inspect its exact PR head CI before release.

## Hosted verification and cleanup — 2026-12-01

Network access was restored on both pooler ports. The hosted rollback-only index
upgrade/downgrade/upgrade probe passed with zero schema residue, then migration
`b6d7038f0b51` was applied transactionally with a bounded lock timeout.

Real Supabase password sign-in and normal JWT/profile/RLS API sessions passed:
XLSX onboarding, forward managers, named hierarchy, custom IDs, degree title,
commendation/sanction/weighted performance history, two successful rows and one
foreign-manager rejection, idempotent submission, cancellation, purge and results
CSV. Foreign jobs could not be listed, inspected, resumed, cancelled, purged or
exported. Audit metadata, secret-redacted snapshots, literal multilingual CSV/PDF,
foreign-event denial, unauthenticated401 and restricted-role RLS across commits
passed. The hosted PDF was rendered and inspected.

Hosted verification found a PostgreSQL-only GROUP BY failure: rebuilding the
actor expression produced different bind positions in SELECT/GROUP BY/ORDER BY.
Reusing one expression fixes it. All five affected audit tests passed (7.26s),
then the complete hosted driver passed. The same final read-only reviewer found
no additional concern in the supplied exact delta, with the original review
limits retained. No full local suite was repeated for this narrow fix; final CI
must cover the exact final commit.

Each driver attempt removed only its unpredictable marker/exact-ID fixtures,
associated history/hierarchy/jobs/audits and synthetic foreign organization.
Zero residue was asserted, including interrupted attempts (one test-driver
reference-casing correction, then the PostgreSQL failure). Shared reference
counters were preserved. The dedicated owned API was stopped. No real employee
records or real profile roles were modified.

The hosted application ran on loopback with real hosted Auth/Postgres. This is
not a public deployment or a separate signed-in HR/foreign-account matrix;
local no-RLS tests and hosted foreign fixtures test those authorization boundaries.
Global dispatcher discovery was disabled during hosted fixture checks to avoid
sweeping unrelated jobs; the real API-process restart regression covers recovery.

## Historical checkpoints

- PR #54 merged into web: `12d2a4d0cde492127f28cc3543f6524a4384acaf`.
- Reporting PR #55: `fd163a3409c45911c711fb2f151fb9454cc5c619` (required checkpoint).
- Audit PR #56: `125a7c97b99a86c34131f92b5bfe53acb3d69430`; merged CI
  `46371916258` passed.
- Import PR #57: `2d3efb43b515559c08367988f18ab35bfbf633b4`; merged CI
  `46374464902` passed. This remains the released web checkpoint.

No research holdout was generated, inspected, scored or unlocked. No anomaly
scores or automatic personnel decisions were introduced. Public deployment,
organization administration and anomaly review remain separate later milestones.
