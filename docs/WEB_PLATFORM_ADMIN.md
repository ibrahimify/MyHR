# Platform administration

The separate `/platform` workspace provides organization creation, suspension
and reactivation, a platform activity log, and consent-based first-administrator
invitations. Platform operators are identified by verified Supabase JWT subject
UUIDs in the server-only `MYHR_PLATFORM_ADMIN_SUBJECTS` comma-separated allowlist.
The server also checks that the Auth account has a confirmed email and is not
deleted or banned. Tenant roles and editable JWT metadata cannot grant platform
access. An empty allowlist denies platform access. Configure operator subjects in
the trusted deployment environment; never put tokens or credentials in source.
A platform-only account can sign in using `/login?next=%2Fplatform`.

Creating an organization seeds the same credential-free titles and promotion
rules as desktop, but creates no default user or password. It returns a one-use,
48-hour invitation link in the URL fragment for the operator to share privately.
Only the digest is stored; no mail is sent by MyHR. The recipient must sign in
with the matching, server-verified Auth email to accept. Existing active linked
admins prevent platform bootstrap invitations; a replacement revokes earlier
unaccepted links. Acceptance creates the initial tenant admin and its tenant audit
entry atomically, alongside separate platform audit records. A platform operator
may suspend or reactivate an organization using a revision check. Suspension
denies new tenant requests and stops worker processing; requests already in
flight may finish. Import processing and synthetic result publication serialize
with the organization lifecycle lock. Existing retention cleanup can still expire
or purge old import payloads while the tenant is suspended. No tenant employee data is exposed through
the platform API, and there is no tenant impersonation or hard-delete operation.

## Verification and limits

- Hosted migration f437a1d9e286 was upgraded/downgraded in a rollback-only
  transaction with two synthetic verified Auth identities. Restricted grants,
  forced RLS, status isolation, seeded defaults, confirmed-email acceptance,
  wrong-secret and replay denial passed; all identities, organization, audit,
  defaults and schema changes rolled back with zero residue. The migration was
  then applied transactionally and is the current hosted head.
- A dedicated loopback API used the real administrator's verified JWT with an
  ephemeral operator allowlist. It created a bounded synthetic organization,
  verified defaults and no seed users, checked wrong-email denial, suspended and
  reactivated it, replaced an invitation and inspected token-free platform audit.
  Restricted-role status visibility persisted across commits. A separate bounded
  synthetic tenant exercised simultaneous Postgres suspension and synthetic-job
  publication; the worker waited for the organization lock and could not publish
  after suspension. Only run-owned organization/defaults/invitations/audit and the
  separate synthetic tenant/user/job were deleted; zero residue was asserted.
  After the directory query was batched, a separate authenticated hosted listing
  check covered two run-owned organizations and removed both with zero residue.
  The dedicated API server was stopped. No email was sent and no real organization
  or employee was changed.
- Focused tests cover forged metadata and unlisted operators, one-use invitation
  consent, revocation/replacement, admin conflict, suspension and stale revisions,
  tenant identity and import worker denial, default seeding and migration grants.
  A local browser test exercises create/invitation/suspension UI with mocked API
  data. The final reviewer inspected the actual diff and identified a worker
  suspension race, fixed with a common lock order and verified on Postgres.
- Real second-account JWT redemption, SMTP delivery, a public browser deployment,
  full production worker restart behavior, and hosted multi-process throughput
  were not tested. No persistent production operator allowlist was configured;
  the hosting environment must be provisioned deliberately. Exact-head full CI
  and final reviewer checks are required before merge. The Web PR60 synthetic
  anomaly milestone merged at 5c44e09c4e5fd1781feb55941e0633ef92c3b6f3; its
  merge CI46548772927 passed.
