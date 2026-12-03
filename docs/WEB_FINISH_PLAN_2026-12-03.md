# Final desktop web acceptance plan

## Checked starting point

On 2026-12-03 the active checkout is `fix/web-profile-actions` at `15487f5`.
The role-aware navigation and parity report are local commits beyond merged
`origin/web`. GitHub has no open PR for them and no CI run for that head.
Do not treat the previously verified `79fcac7` deployment as evidence for them.
Source inspection confirms `/api/session` uses server-resolved context.role;
this review did not rerun Kiro's reported 203 backend/7 browser checks.

## Execution order

1. Review the final role-aware change, including identity changes/sign-out,
   request failure, admin and HR navigation, direct-route server denial and
   unchanged authorization. Reconcile stale parity documentation, without
   declaring stricter permissions equivalent to functional workflow parity.
   Push a final candidate, open a PR and run exact-head required CI. Merge only
   after review and green checks; verify merged CI and both deployed revisions.
2. In parallel prepare isolated, synthetic second-account and operator checks.
   Use existing authorized saved sessions. Sending a test invitation waits for
   the owner's target email and explicit send authorization; use a real separate
   browser session for redemption and HR workflow tests. Verify expected allowed
   operations AND denials, tenant isolation, duplicate/expired redemption and
   cleanup. Operator positive-path proof requires an actual configured operator;
   a tenant 403 alone does not establish the full operator matrix. Never grant
   operator privileges merely to manufacture a passing check.
3. Keep the 11 reported deterministic recovery checks separate from hosted
   evidence. Review their actual scope and run affected checks when needed.
   Exercise disconnect/reconnect and resume using only disposable jobs; inspect
   durable checkpoint progress, completion, counts and duplicate prevention.
   Do not restart a shared production service or disturb other users. Use an
   isolated worker/environment for forced termination. If actual hosted sleep
   cannot safely be reproduced, retain that gate as unverified and request an
   explicit scope decision; local process recovery cannot silently close it.
4. Resolve the owner's export-language and HR personal-field policy choices.
   Implement required language/RTL exports or obtain explicit acceptance of
   English-only exports. Keep personal fields admin-only pending a contrary
   owner decision. Verify usable HR work-detail creation and other intended
   workflows; do not broaden permissions merely to match desktop behavior.
5. Consolidate fixes into a reviewed final candidate; run required CI, verify
   deployed revision markers, desktop/laptop themes/languages and affected live
   acceptance, remove disposable data, and update the gate/evidence table.
   Report full completion only when every required gate passes or an explicit
   owner-approved limitation defines the supported scope. No research holdout,
   protocol freeze or research PR merge is part of this engineering release.

## Coordination and evidence

Maximum two active agents total including coordinator, no nested agents.
Coordinator handles implementation/release; helper handles a bounded independent
review/test-design task. Do not have both mutate the same live fixtures.
Keep updates short; avoid repeating successful broad suites without a new reason.
Each gate records source revision, command/action, expected/observed behavior,
environment, result, cleanup and remaining limitations. Read current Git/CI state
before acting because Kiro may continue from this checkpoint.

## Owner answers pending

- Controlled recipient email and explicit permission to send a test invitation.
- Whether an existing saved operator account is available.
- Require English/Hungarian/Arabic exports, or explicitly accept English-only.
- Keep personal fields administrator-only, or authorize HR access too.

Missing answers block only their dependent operations. Continue independent
review, CI, report verification and safe recovery work rather than stopping.

## Owner decisions and product comparison ? 2026-12-03

- Owner requires English, Hungarian AND Arabic CSV/PDF exports; English-only is not an accepted final limitation.
- Email password is not required: the owner can receive/open the invitation and complete mailbox authentication directly. Recipient and explicit send permission are still pending.
- Operator account availability is unknown; inspect existing local configuration/account capability without printing credentials. An organization administrator is not automatically a platform operator.
- Owner delegated HR personal-field policy to established product practice. Personio documents role permissions for personal-information subsections and employee scopes; BambooHR documents custom access levels for employee information without full administrator access. Recommended MyHR policy: HR work-detail access by default, with an explicit administrator-controlled personal-data capability for authorized HR staff, enforced consistently for read/create/update/export and tenant scope. No blanket elevation to administrator. This is a product recommendation, not a legal conclusion or research finding; implementation must inspect existing permission patterns and verify grant/revoke and unauthorized denials.

Official product examples:
- https://support.personio.de/hc/en-us/articles/36539231813661-Summary-of-Employee-profile-and-Employment-details-permissions-New-experience
- https://support.personio.de/hc/en-us/articles/360000323158-Use-employee-filters-to-grant-your-employees-custom-permissions
- https://www.bamboohr.com/blog/access-levels-bamboohr


## Timeboxed execution continuation

The owner supplied the dedicated accepted HR account and requires EN/HU/AR exports.
See `WEB_PARITY_ACCEPTANCE_2026-12-03.md` for implemented fixes, actual separate-role
live actions, isolated screenshot evidence, exact release checks and remaining blockers.
No additional invitation email was sent and no operator privilege was granted.
