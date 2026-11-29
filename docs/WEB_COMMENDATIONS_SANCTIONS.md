# Commendations and sanctions milestone

## Checkpoint and scope

Started from clean `web` at `6d52a5a5882e66cadce26538fd625e40fc65958d`,
annotated tag `web-v0.2`. PR #52 was merged; its checks and merged Web CI
run `46308199551` passed. Work is isolated on `feature/commendations-sanctions`.
No promotions workflow, deployment, schema migration or research work is included.

## Implemented behavior

- `src/services/recognition_service.py` supplies tenant-scoped active employee
  options, histories, individual/team commendation issuance, sanction issuance
  and sanction resolution. The desktop mutation handlers call the same service.
- Category impacts remain -1/-3/-6 months. The three-per-role limit uses the
  latest promotion or join date and the desktop's strict `issued_at > start`
  boundary. Team awards skip capped employees; invalid relationships reject
  the entire request. An award with no eligible recipient is rejected.
- Recipient rows lock in ascending ID order before cap checks. Existing atomic
  tenant/date reference counters allocate references in the mutation transaction.
- Actor and recipient tenant membership, actor role/activity, employee activity,
  fallback-title eligibility, unique recipients and value ranges are validated.
- `log_action` accepts an optional tenant ID, preserving its default desktop
  call contract. Issuance/resolution and JSON audit snapshots commit together;
  action names remain `commendation.issue`, `sanction.issue`, `sanction.resolve`.
  Repeated resolution is a conflict, without a second audit entry.
- API: GET/POST `/api/commendations`, GET/POST `/api/sanctions`, POST
  `/api/sanctions/{id}/resolve`, GET `/api/recognition/options`. Existing JWT,
  server-owned profile and restricted database session dependencies apply.
- Web: shared navigation, searchable histories, sanction status filters,
  individual/team recipient forms, category/delay details and confirmation of
  resolution. Choice-loading failures prevent submission; server errors preserve
  input; history requests ignore superseded responses. Dialogs use the existing
  focus management. Desktop/mobile screenshots were inspected.
- Local demo attribution uses an active synthetic profile with no Auth subject
  and an unusable password; this does not provision hosted authentication.
  Legacy desktop user objects without `organization_id` retain default tenant 1.

## Validation evidence

- Backend full suite: 65 passed (one upstream AnyIO/Starlette deprecation warning).
- Focused recognition and demo-seed checks after enabling attribution: 18 passed.
- Frontend lint and production build: passed.
- Browser full suite: 18 passed, one test failed because its success selector
  also matched the loading status. The selector was narrowed; all three focused
  recognition tests subsequently passed, including the real SQLite individual/
  team issue and sanction resolution workflow, mobile overflow, failed choices
  and validation-error preservation. The other 16 browser workflows passed in
  the full run. Screenshots stayed in ignored Playwright output.
- A focused desktop sanction issuance smoke test passed after fixing legacy
  actor compatibility. The first full desktop attempt was interrupted when a
  legacy user object opened an error dialog; the full rerun passed all 332 tests
  in 389.47 seconds. Final recognition checks after preserving desktop audit
  descriptions passed 15/15; final demo-seed checks passed 3/3.
- Hosted rollback-only synthetic probe: migration head `7d85d8f90680`; as
  `myhr_api`/HR officer, three awards received unique atomic references, a fourth
  was rejected, foreign relationships and resolution were rejected, own sanction
  issuance/resolution passed, five audit snapshots had expected actor/tenant,
  role context reapplied after service commits/rollbacks. An outer transaction
  rolled back all fixtures and assertions found zero synthetic tenant/audit
  residue. No DDL was applied. This probe did not authenticate through JWT.
- One read-only reviewer found no blocking defects in supplied service/API source,
  transaction-helper details and frontend mutation code. This was source-only:
  filesystem/tests were unavailable to the reviewer and some rendering/dependency
  behavior was summarized. It is not independent hosted verification.

## Release gate and limitations

Real Supabase JWT-authenticated hosted issuance and resolution, committed audit
inspection and bounded cleanup remain BLOCKED on sign-in access. The previous
browser session was unavailable. A dedicated interactive browser launch was
blocked by local policy. No token was fabricated, credential printed or Auth
account created. The existing ignored database connection was sufficient only
for the rollback-only database-role probe.

Do not merge this milestone into `web` until the authenticated hosted gate,
current PR CI all pass. The desktop rerun passed. Preserve shared reference
counters during committed synthetic cleanup. No new milestone tag is warranted.

History is currently unpaginated and employee options use per-employee count
queries. Separate real signed-in HR-officer/second-tenant accounts and concurrent
hosted request stress have not been exercised. SQLite cannot supply PostgreSQL
row-lock semantics; desktop remains a local single-operator workflow.

## Handover / next prompt

Continue this milestone in the current chat if access becomes available. If a
new chat is necessary before release, use:

> Continue MyHR Web commendations/sanctions closeout. Read AGENTS.md,
> docs/WEB_PORT_HANDOVER.md and docs/WEB_COMMENDATIONS_SANCTIONS.md. Preserve
> feature/commendations-sanctions and inspect its PR/checks. Complete the real
> JWT-authenticated hosted issuance/resolution gate with synthetic records,
> inspect committed audit snapshots, verify tenant denial and clean up fixtures
> while preserving reference counters. Confirm desktop and CI results. Fix
> genuine failures, update evidence, commit/push and merge into web only after
> every release gate passes. Do not start promotions or deployment.

Recommended settings: Code mode, High reasoning, current model/permissions,
one implementation agent and one final read-only reviewer. A source-only
review has already been performed; do not imply it was a filesystem audit.
After this milestone merges, use a new chat for promotions with a fresh scope
and handover. Do not start that milestone during this closeout.
