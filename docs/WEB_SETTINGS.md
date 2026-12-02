# Organization settings and user administration

Draft PR59 on `feature/tenant-settings-users`; do not merge until final review,
exact-head checks and evidence are complete. Organization settings store name,
subtitle, address, fiscal start and IANA timezone; desktop QSettings is unchanged.
Settings use optimistic revisions, tenant locks and atomic `settings.general`
audit snapshots. Sidebar branding reads tenant-scoped name and subtitle. Existing
user names, roles and activation can be managed by tenant administrators, with
stale-write rejection and last-active-linked-administrator protection. Identity
resolution rechecks the server-owned profile for each request; import workers
revalidate their submitter. No password hash or Auth identifier is exposed.

An administrator can create a random one-use 48-hour invitation link and share
it out-of-band. MyHR stores only the SHA-256 token digest. Redemption requires a
verified signed-in Supabase Auth identity whose confirmed server-side Auth email
matches the invitation, a valid issuer and unexpired unused token. Acceptance
creates the profile and audit atomically under the organization lock. Supabase
signup can request email confirmation; actual delivery depends on Auth signup,
SMTP and redirect configuration. This change does not send invitation links.
Self-service password changes use Supabase Auth and require the current password;
MyHR never receives it. Authentication-service logs are the source for password
changes; no unverifiable client-reported success is written to the MyHR audit.

## Desktop parity notes

Web Settings is a tabbed page mirroring the desktop order with only the
web-appropriate tabs: General, Salary ranges, Reports, Users. Salary ranges hosts
the job title management UI and Reports hosts yearly report generation; both reuse
the shared panel components that back the standalone `/titles` and `/reports`
routes, which stay reachable for deep links. The following differences from the
desktop app are intentional:

- No SQLite Database tab. The hosted deployment is Supabase-managed, so the
  desktop-only database maintenance tab is not recreated on web.
- User management uses Supabase Auth invitations and verified-email sign-in
  instead of local password accounts.
- A separate My account page provides self-service password change through
  Supabase Auth; this is a web-specific feature kept outside the Settings tabs.
- The promotion rules editor is shared by the Settings "Promotion rules" tab
  and the Promotions page's "Rules" tab.
- The desktop supports session-wide English, Hungarian and Arabic, including
  right-to-left layout. The release branch localizes login/navigation and adds
  session language/RTL handling; page content and dynamic messages remain
  incomplete. See `WEB_LOCALIZATION.md`; do not describe full equivalence.
- Salary ranges and Reports are administrator-only. Gating is enforced by the
  backend, which returns 403 for non-administrators; the tabs surface that denial
  inline, matching how reports access is already gated.

## Verification

- Migrations c7204a619e32 and d8a4c26a95f7 passed a rollback-only hosted
  upgrade/downgrade probe, forced RLS, restricted role grants and cross-tenant
  visibility; zero probe residue. Both then applied to hosted Postgres; current
  head d8a4c26a95f7.
- Real hosted Auth password sign-in and JWT API access: settings, branding,
  user list, synthetic invitation creation, wrong-email and foreign invitation
  denial, unauthenticated401, hashed secret, audit and RLS across commits passed.
  Only run-owned invitations/audit/foreign user/organization were deleted;
  zero residue asserted, no real profile or organization settings altered.
- Hosted rollback-only probe inserted two synthetic Auth identities, one tenant,
  issuer and invitation, executed the actual verified-email redemption service,
  checked wrong-secret denial, one-use/replay behavior, tenant profile and audit;
  outer transaction rollback verified zero Auth identity/tenant residue. This is
  direct service execution with synthetic claims, not a second real signed-in
  account or a delivered signup email.
- Focused tenant and migration tests cover tenant isolation independently of
  RLS, stale versions, last admin, secret digest/no audit leak, mismatched email,
  bad secret, replay, expiry, revoked links and disabled issuer. Real local
  browser settings/last-admin/denial workflows passed. An independent reviewer
  inspected the actual diff and found no confirmed tenant-isolation or invitation
  bypass; their account-switching usability finding was addressed. Simultaneous
  redemption and actual Auth password policy remain unverified. GitHub CI must
  be inspected on the exact final commit.
- Hosted test server was dedicated on loopback; global job discovery disabled;
  it was stopped after verification. Real SMTP delivery, signup confirmation,
  redirect configuration, actual password change, and a public deployment were
  not exercised. A synthetic signup account was not emailed or committed.

Keep research holdouts locked and anomaly outputs human-review-only.
