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

## Validation evidence (closeout 2026-11-30)

- Desktop: all 332 tests passed in 389.47 seconds. The first attempt was
  interrupted at a legacy-user error dialog; the compatibility fallback fixed
  it. A focused desktop sanction issuance check passed as well.
- Backend: all 65 tests passed; the complete suite passed again in 11.40 seconds
  after the genuine hosted-auth failure fix below. Final focused recognition
  checks passed 15/15 and demo seed checks 3/3. One upstream AnyIO/Starlette
  deprecation warning remains.
- Frontend lint and production build passed. The final browser suite passed
  all 19 workflows in CI (29.8 seconds), after correcting an ambiguous test
  selector. Three focused recognition workflows also passed locally. The suite
  exercises actual disposable SQLite mutations, mobile overflow, failed choices
  and preservation of input after server validation errors.
- Web CI run `46319830630` passed all four jobs on implementation `4eb3a09`.
  PR #53 must also pass its final revision before merge into `web`.
- One read-only reviewer found no blocking defects in supplied service/API
  source, transaction-helper details, frontend mutation code and the final
  clock-tolerance delta. This was source-only: reviewer filesystem/tests were
  unavailable and some rendering/dependency behavior was summarized.

### Authenticated hosted verification

The final coherent run used the real administrator account through the normal
Next.js sign-in UI, real Supabase Auth, ES256 bearer tokens and the unchanged
server-owned active-profile/tenant resolution. The app ran on loopback ports
3000/8000 against hosted project `wqtrnxljvpvudhdblsrf`. No dependency override,
fabricated JWT or local auth mode was used. Migration head remained
`7d85d8f90680`; no DDL or migration was applied.

Synthetic fixtures used a random `REC-` prefix. Own/foreign employees and titles,
a foreign organization/user, award, sanction and audit entry were committed as
bounded fixtures. Only these marked records were operated on.

1. Through the signed-in browser, issue an individual category-1 award and a
   category-3 team award to two synthetic employees. Read committed history.
2. Through the authenticated API, issue the first employee's third award,
   reject a fourth with 409, then issue a team award that skips this capped
   employee and awards only the eligible second employee. Four award references
   are distinct.
3. Through the signed-in browser, issue a written warning with a four-month
   delay and resolve it through the confirmation dialog. Read the committed
   resolved status back through the authenticated API. Reject repeated
   resolution with 409 and foreign-tenant resolution with 404.
4. Reject foreign employee assignments on individual/team issuance with 422.
   Confirm foreign awards, sanctions and employee choices are absent from lists;
   reject unauthenticated history with 401. Earlier checks also rejected all
   five tested read/write routes without bearer tokens.
5. Independently inspect all six committed audit entries (four award issues,
   sanction issue/resolve): expected tenant, actor ID, actor username/name,
   parseable snapshots and create/resolve before/after semantics. The resolve
   snapshot changes false to true and includes its timestamp. The foreign
   sanction remains unresolved and its award remains unchanged.
6. As `myhr_api`, verify foreign employees, awards, award-recipient links,
   sanctions and audits are invisible before and after commit and rollback,
   with the restricted role reapplied on every transaction.
7. Remove only the run-owned fixtures and audit rows, then assert zero remaining
   marked awards, sanctions, employees, titles, audit entries and organizations.
   Preserve shared reference counters to prevent reference reuse.

All checks above passed. Interrupted driver attempts completed the same bounded
cleanup. Tokens stayed in memory and browser contexts were closed. Temporary
helpers, fixture manifests and Playwright outputs remain Git-ignored. The
separate rollback-only HR-officer database-role probe also passed cap,
references, issuance/resolution, audit snapshots, foreign denial and rollback.

### Genuine failure found and fixed

Supabase accepted sign-in but a freshly issued token had `iat` approximately
1.1 seconds ahead of the local API clock. Immediate API requests intermittently
returned 401. JWT validation now uses a bounded five-second clock tolerance.
Signature, allowed algorithms, issuer, audience and required claims remain
strict. PyJWT applies this tolerance to time claims, including up to five
seconds past expiry. Regression checks accept small issuance skew and reject a
one-minute future issuance, one-minute expiry, wrong audience, missing expiry
and wrong signing key. Hosted verification passed after the fix.

Temporary driver failures were also corrected: an ambiguous success/loading
selector and a shell-encoded middle-dot expectation were test-driver issues.
They do not represent product behavior failures.

## Release gate and limitations

Authenticated hosted verification and cleanup passed. Merge PR #53 only after
its final revision has green CI. The original checkpoint remains PR #52 and
tag `web-v0.2`; no new milestone tag is required for this feature increment.

History is unpaginated and employee options use per-employee count queries.
Separate real signed-in HR-officer/second-tenant accounts and concurrent hosted
request stress were not exercised. SQLite cannot supply PostgreSQL row-lock
semantics; desktop remains a local single-operator workflow. This verifies
hosted Auth/database integration with a loopback app, not public deployment.

The user authorized ongoing MyHR sign-in. When available, use the Windows-user
DPAPI-encrypted local credential described in `.scratch/LOCAL_AUTH_HANDOVER.md`.
It is hidden and Git-ignored; never print/decrypt it to disk or commit it.
Re-use that local authorization for scoped MyHR work without routine sign-in
questions. No account identity or credential value belongs in this report.

## Handover / next major milestone prompt

Use a new chat after this PR has merged:

> Continue MyHR Web: promotions milestone. Read AGENTS.md,
> docs/WEB_PORT_HANDOVER.md, docs/WEB_HOSTED_VERIFICATION.md and
> docs/WEB_COMMENDATIONS_SANCTIONS.md. Confirm PR #53 merged into web with
> green checks; preserve existing work and the web-v0.2 baseline. Inspect the
> desktop promotion policy and workflows, then extract tenant-scoped shared
> services and add consistent APIs/web workflows with relationship, eligibility,
> concurrency and audit protections. Preserve desktop policy and behavior.
> Verify tenant isolation and real authenticated hosted mutations using only
> synthetic records, then clean them up. Use the authorized encrypted local
> sign-in credential when present; never print or commit it. Run focused and
> applicable full checks, use one final read-only reviewer, update documentation,
> commit/push, and merge the PR into web only after checks pass. Do not start
> deployment or another feature. Finish with a handover and the next prompt.

Recommended settings: Code mode, High reasoning, current model and permissions,
one implementation agent and one final read-only reviewer.
