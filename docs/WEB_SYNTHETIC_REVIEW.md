# Synthetic anomaly review

This admin-only workspace runs the existing desktop development demonstration on
one of three fixed 240-history synthetic scenarios. It supplies no employee
records to the pipeline and cannot modify personnel data. It exposes the review
queue, source history and policy calculations, equal-capacity method comparison
and generated-truth evaluation separately. Generated labels are evaluation
only. CSV and PDF exports follow the desktop report's scenario, comparison,
queue and synthetic-truth sections. Progression anomaly review is separate
from duplicate detection. Scores are for human review and do not trigger any
personnel decision. The locked research holdout is not used.

Jobs are tenant-scoped in the API and by forced RLS, limited to 20 retained
runs per tenant, with a single model worker per API process and a fixed one
thread per fit. Only a linked, active submitting administrator's job may run.
A worker lease fences stale completion; the built-in dispatcher discovers queued
and stale runs without an external broker. Automatic recovery requires the
existing dispatcher configuration, a healthy dispatcher and an eligible actor;
manual retry remains available. A stale running lease expires after ten minutes.
Removing a run purges its results and invalidates a running lease. Recovery and
retention are limited to this synthetic job store and do not affect imports.
The web backend pins scikit-learn 1.9.1; desktop/research defaults are unchanged.

## Evidence and limits

- Hosted migration e95b21ac4301 was first upgraded/downgraded in a rolled-back
  transaction with two synthetic tenants. Forced RLS, restricted grants and
  tenant visibility passed; no schema or fixture residue remained. It was then
  applied to hosted Postgres transactionally; current head e95b21ac4301.
- Real hosted Auth administrator JWT through a dedicated loopback API ran one
  240-history synthetic job, polled to completion and exported CSV and PDF.
  Unauthenticated and foreign-tenant list, detail, resume, purge and export were
  denied; restricted-role RLS remained effective across commits. Two simultaneous
  Postgres claims on a synthetic foreign job produced one winner and one 409.
  Only the two run-owned jobs and the foreign synthetic user/organization were
  removed; zero residue was asserted. The dispatcher was disabled during this
  hosted fixture run so unrelated jobs were not discovered. The owned server
  was stopped. No synthetic Auth identity was created and no email was sent.
- Focused tests cover tenant predicates without RLS, role denial, stale lease
  fencing, purge, disabled actor, dispatcher recovery, a submission/claim race,
  migration SQL, and a real asynchronous synthetic model run and exports. The
  desktop demo tests and a focused browser queue/evidence/evaluation test passed.
- The independent reviewer inspected the actual diff and identified queued-job
  recovery, a submission race and omitted evidence fields; these were corrected.
  The reviewer did not repeat hosted tests. It noted that dispatcher configuration
  alone does not guarantee worker health or actor eligibility, now explained in
  the UI. The web view offers accessible comparison bars rather than the desktop
  chart styling; per-person history remains in the evidence view, as on desktop,
  and is not included in the exported summary. Browser tests use local/mocked
  state; the hosted check exercised the authenticated API, not a deployed browser.
- Hosted server restart/recovery and multi-process dispatcher throughput were not
  exercised; the Postgres test covered simultaneous lease claims. Public app
  hosting and a production resource profile remain unverified. Full milestone CI
  and exact-head review must pass before merge.
