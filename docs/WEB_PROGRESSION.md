# Promotions and salary progression - 2026-11-30

Started at merged PR #53, `51e1e457267601f5bd0d70f3f7160eb1409f7377`, with
clean `web` and successful merged Web CI `46321689866`.

## Delivered

Shared `progression_service` reuses desktop race, sub-race, evidence and annual
anniversary calculations. `tenant_scope` adds ORM criteria to reused read helpers
without changing desktop session defaults. PostgreSQL RLS remains a separate
boundary. It requires a clean session, refreshes cached relationships, rejects
nested tenant switches and removes its listener on exit. It is not a raw-SQL
security wrapper.

The web workspace supplies candidate tracking, annual increment review, rule
editing and the latest 100 combined history events. Each explicit approval uses
a fresh review and SHA-256 revision of the quoted financial/policy/evidence
state. It revalidates actor, tenant, active employee, relationships and eligibility
under organization/employee/title/rule locks. Existing sanctions also lock during
approval. Changed reviews and repeated approvals return 409. Salary/title,
history and audit writes commit together. Salary formulas preserve desktop
rounding order, including stored salaries with more than two decimal places.

Performance and sanction evidence remains advisory for a human decision. No
anomaly scores, model outputs or automatic personnel decisions are involved.
Rules keep the desktop ranges (1-120 months, promotion increase 0-100% in this
editor). As on desktop, editing the increase updates the target title policy.

Bulk annual increment review lists every quoted salary change and requires
explicit acknowledgement. Up to 200 supplied records are processed independently
in ID order; successful approvals remain committed and failures are reported
individually. Duplicate employee IDs are rejected before writes. The service
never selects additional employees for approval automatically.

Desktop promotion and rule mutation handlers call the shared service; the
legacy `apply_salary_increment` call delegates to it. Legacy user objects retain
default tenant 1. Existing dialog navigation and audit actions/descriptions are
preserved (`promotion.approve`, `salary_increment.apply`, `promotion_rule.update`).

API: GET `/api/progression`; GET `/{kind}/{employee_id}/preview`; POST
`/{kind}/{employee_id}/approve`; PATCH `/rules/{id}`; POST
`/increments/approve-batch`, all under `/api/progression` and existing verified
JWT/profile/restricted-session dependencies. Tenant IDs are never accepted from
clients. Payloads reject unknown fields and invalid ranges.

## Validation

- Full desktop: 332 passed in 410.65 seconds.
- Full backend before final bulk/precision additions: 70 passed. Final focused
  progression: 7 passed; preceding progression plus demo seed: 9 passed.
- Full browser before the additional bulk workflow: 21 passed in 1.1 minutes.
  Final focused progression workflows including batch review: 3 passed in 25.8s.
  Desktop/mobile screenshots were visually inspected. Final PR CI must run the
  entire final suites (72 backend tests and 22 browser workflows).
- Final frontend lint/build passed after the bulk workflow was added.
- A single read-only reviewer found no blockers in supplied service/helper and
  API/desktop/frontend mutation source. Some UI/API/test details were summaries;
  filesystem and independent execution were unavailable to the reviewer.

## Authenticated hosted evidence

Real Supabase browser sign-in used the authorized encrypted local account with
normal JWT/profile resolution and hosted Postgres, via loopback ports 3000/8000.
Only random `PROG-` synthetic fixtures were operated on; no DDL was applied.

The browser edited a synthetic progression rule to 48 months/12.5%, reviewed and
approved one synthetic employee's promotion and annual increment. The API
rejected the pre-edit quote with 409. Two simultaneous authenticated promotion
requests for the second employee returned exactly 200 and 409. A reviewed bulk
increment request approved that own employee and reported foreign employee 404;
repeated increment approval returned 409. Foreign preview/approval/rule updates
were rejected, foreign rule/history rows were absent, and unauthenticated reads
returned 401. Both employees ended at their synthetic target title and salary
1158.75 (1000 * 1.125 then 3% annual increase).

Independent database inspection found exactly two promotion histories, two
increment histories and five audit entries, with expected tenant/actor/name and
before/after JSON snapshots. Foreign data remained unchanged. Restricted
`myhr_api` checks hid foreign employees/rules across commit and rollback.
Bounded cleanup removed only run-owned employees/titles/rules/histories/audits
and the foreign synthetic organization; zero marked business/history/org residue
was asserted. Temporary drivers/manifests and credentials remain Git-ignored.

## Limits and next milestone

History is limited to the latest 100 events. Candidate calculations reuse
per-employee desktop helpers and will need profiling for large organizations.
Mutations serialize per tenant for conservative correctness. A full signed-in
HR-officer and second-tenant account matrix was not exercised; service tests
and restricted-role/foreign-target checks complement the admin browser checks.
Writes outside these shared services must respect the same locking protocol.
This proves hosted integration with a loopback application, not deployment.

Merge into `web` only after all final PR checks pass. Continue autonomously with
dashboard, reporting and exports as the second authorized milestone, then deliver
a detailed next-chat prompt for audit-log inspection and bulk import/background
processing. Do not implement those following milestones in this run.
