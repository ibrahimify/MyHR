# Audit-log inspection — 2026-11-30

**Current follow-up:** [completion implementation and release gate](WEB_AUDIT_IMPORT_COMPLETION.md)
updates the historical limitations below. Desktop onboarding parity, built-in
recovery/retention, complete audit exports and multilingual PDF are implemented
on the closure branch. Hosted verification and merge are still gated by database
network access. The original milestone evidence below remains historical.


Started from reporting checkpoint PR #55, merged into `web` at
`fd163a3409c45911c711fb2f151fb9454cc5c619`; its Web CI run `46333846233`
passed. PR #54 is also merged (`12d2a4d0cde492127f28cc3543f6524a4384acaf`).

## Delivered behavior

Administrator-only audit inspection at `/audit` and `/api/audit`: literal search,
desktop category mapping, actor username, target table, date presets and inclusive
date filters, stable server-side paging, and event before/after snapshots.
Actor snapshots remain useful after profile deletion; no live target or actor
relationship is loaded. Desktop source and audit action vocabulary are unchanged.

Filtered CSV/PDF downloads include all matching events (maximum 2,000, otherwise
reject with a request to narrow filters), rather than just the current page.
Downloads log `audit.export` / `audit.export_pdf` with filters and counts.
CSV neutralizes spreadsheet formulas, PDF escapes markup, and the web renders
untrusted strings as text. Nested secret-like snapshot fields are redacted;
malformed or scalar legacy snapshots are withheld. Administrators can still see
private personnel fields in valid snapshots. HR officers are denied the entire
workflow. Snapshot redaction is a key-based safeguard, not a general secret
detector for arbitrary descriptions or values under innocuous keys.

Every list, detail and export query includes an explicit organization predicate,
independently of PostgreSQL RLS. Responses use `Cache-Control: no-store`.
There are no audit-edit or audit-delete endpoints. Times are UTC.

## Verification and limits

- Full desktop: 332 passed in 450.43 seconds.
- Focused backend: 3 passed, including foreign list/search/detail/export denial
  without RLS, HR denial, paging, dates, malformed/nested snapshots, CSV/PDF
  content and overflow rejection. Full backend: 78 passed.
- Full browser suite: existing 24 workflows passed; the two added audit workflows
  were corrected and rerun separately (2 passed in 22.8 seconds). Mobile visual inspection caught and fixed
  inherited icon-only styling hiding text on export/paging controls.
- Frontend lint and production build passed; final checks/CI include the mobile fix.
- PDF and desktop/mobile screenshots were rendered and inspected.
- Real Supabase password sign-in and normal JWT/profile/tenant-session API access
  passed on hosted Postgres. Two bounded synthetic audit events in own/foreign
  tenants verified filters, snapshots, CSV/PDF isolation, 401/404 and RLS across
  commits. Cleanup deleted only those two events, the two export events whose
  recorded search equaled the run's random marker, and its synthetic organization;
  zero residue was asserted. No schema changes or shared counters were touched.
- Hosted verification exercised authenticated API access; browser workflows ran
  against disposable SQLite. It does not prove public deployment or a full
  signed-in HR/second-tenant account matrix.
- The single read-only reviewer could not access repository files. It reviewed
  supplied implementation excerpts, found no confirmed blockers, and suggested
  an additional abort guard, which was applied. This is not a full diff review.
- Count/offset paging and substring search may need indexing/profiling at scale.
  PDF retains the existing standard-font limitation for non-Latin text.

Desktop regression and final exact-commit CI results are recorded in the handover
and PR. Merge only after required checks pass. Next: durable bulk import jobs;
keep anomaly detection separate and human-review-only. Research holdouts remain locked.
