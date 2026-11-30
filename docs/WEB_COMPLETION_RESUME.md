# Audit/import completion resume notes

Resumed at the user's request on 2026-11-30. The original pause checkpoint below
is retained as history; current evidence and the hosted access gate are in
[WEB_AUDIT_IMPORT_COMPLETION.md](WEB_AUDIT_IMPORT_COMPLETION.md).
This is not a completed release until the hosted gate and final CI pass.

## Historical pause checkpoint (superseded by current evidence)

- Last verified/merged `web`: `2d3efb43b515559c08367988f18ab35bfbf633b4`
  (PR #57, merged Web CI `46374464902` passed).
- Current feature branch: `feature/import-parity-recovery`.
- The user requested closing all remaining audit/import milestone gaps, then
  explicitly requested this pause. The user explicitly resumed; continue within the authorized scope.
- Preserve this branch and its work. No force push, reset, clean or reimplementation
  from the earlier limited CSV milestone is necessary.

## Work implemented locally, awaiting completion/review

- Shared desktop onboarding constants/conversion helpers extracted into
  `src/services/import_format.py`; the desktop page imports/re-exports them.
- Bounded CSV and XLSX parsing/templates in `backend/app/import_files.py`,
  including desktop aliases, ZIP/XML expansion restrictions and spreadsheet dates.
- Custom employee references, degree-based starting titles, named hierarchy
  creation, same-file forward manager ordering and cycle diagnostics.
- Imported historical commendations, sanctions and performance records, with
  tenant references and audits in the employee's row transaction.
- Cancellation after any committed row, explicit payload/result purge,
  paged job history and safe row-result CSV download.
- Built-in lifespan dispatcher for queued/stale/interrupted jobs after restart;
  metadata-only privileged discovery followed by independent tenant sessions.
  Automatic inactive-upload expiration (default 7 days) and terminal-result purge
  (default 30 days), configurable through documented environment variables.
- Import UI supports both formats/templates and the new job controls/policy.
- New index migration `b6d7038f0b51` is local only; it has NOT been applied to hosted
  Postgres. No hosted fixtures were created during this completion work.

## Verification already performed on the work in progress

- Existing focused import + employee tests: 23 passed.
- New format/parity/atomic rollback/cancellation/retention/500-row preview tests:
  7 passed. Preview is checked to use no more than three SELECT queries for 500 rows.
- Real fresh-API-process restart test: passed. It recovered a durable partially
  committed job; restarting again did not create duplicate employees.
- Combined new completion/restart tests: 8 passed.
- Migration upgrade/downgrade and PostgreSQL SQL-generation checks: 2 passed.
- Frontend lint and production build passed before the latest test-only edits.
- Import browser run: the real asynchronous import workflow passed. The denial
  test failed because its interception still matched the unpaged list URL.
  Its pattern was corrected to `**/api/imports?**`; that correction has not been
  rerun yet. The upload label and required-column expectations were updated.
- Full backend/desktop/browser suites, new hosted verification, final read-only
  review, PR/CI and merge have NOT been performed for this completion branch.

## Resume order

1. Read AGENTS.md, this note, WEB_PORT_HANDOVER.md, WEB_IMPORTS.md and WEB_AUDIT.md;
   inspect status/diff and confirm the branch. Keep the verified web checkpoint intact.
2. Review the in-progress import code for authorization, dispatcher concurrency,
   cancellation/retention races, ambiguity in legacy manager email lookups and
   XLSX edge cases. Finish browser coverage for real desktop XLSX onboarding,
   forward managers/history, cancellation, purge and result downloads. Clean up
   unused code/imports left by the extraction. Fix genuine failures.
3. Audit work remains unchanged: finish the export-cap/streaming and multilingual
   PDF issues, desktop statistics/filter-choice parity, and scale verification.
   ReportLab 5.1.0 is installed; optional shaping/bidi packages and new fonts have
   NOT been installed or added. Official ReportLab Arabic/shaping documentation
   was consulted; no font/dependency implementation was chosen or committed.
4. Test the new index migration locally and in a rollback-only hosted probe before
   applying it. Reuse ignored authorized local authentication without printing it.
   Exercise bounded own/foreign synthetic fixtures and clean only run-owned data;
   preserve shared reference counters.
5. Run applicable full suites once after implementation, repeat affected checks
   after fixes, inspect desktop/mobile/PDF output and use the requested single
   final read-only reviewer. Supply the actual diff if filesystem access is absent;
   do not claim independent diff verification without it.
6. Rewrite the milestone docs/handover to describe final behavior and evidence,
   commit/push appropriate scoped PR(s) into `web`, and merge only after required
   checks pass on exact final heads. Check merged-web CI and finish with exact
   checkpoint status and remaining external limitations honestly described.

No research holdout was inspected, generated, scored or unlocked. No anomaly
scores or automatic personnel decisions were added. Credentials and temporary
verification artifacts remain ignored.
