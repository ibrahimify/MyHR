# Current status: read WEB_RELEASE_HANDOFF_2026-12-03.md first

# Current MyHR overnight checkpoint — 2026-12-01

## Active release continuation — December 2, 2026

### Resumed after owner request

`d88b7dd` is pushed and Web CI46988112342 passed 333 desktop, 191 backend,
61 browser and five auth checks, plus build/catalog; Vercel/security passed.
The final implementation continuation adds degree-derived standard creation
and public deployment revision markers. See `WEB_EMPLOYEE_CREATION.md` for
the mapping contract, preserved edit/import behavior, validation and rollout
limits. Independent actual-diff/cumulative interaction review found no known
concrete blocker. Final affected browser checks, build and exact-head CI must
be recorded before merging. Continue with integrated release/deployment checks;
the earlier missing-deletion/history/assignment entries are historical.

Final local validation: 86 focused backend tests, six health checks, seven final
creation/deletion/edit browser workflows, lint, production build and catalog
verification pass. The independent acceptance audit confirms the sequence:
commit and exact-head CI/review, authorized engineering merge, merged CI and
live frontend/backend verification. Issue49's admin boundary has route/service
regressions; close it only after that current evidence passes. The web-v1.0 tag
still requires the broader deployment/visual/account/recovery acceptance in
`WEB_DESKTOP_PARITY.md`; do not invent human linguistic certification as a gate.

`2a6a727` is pushed and Web CI46986272500 passed 333 desktop, 176 backend,
57 browser and five auth checks, plus build/catalog. The current reviewed
continuation adds explicit administrator employee deletion and complete
progression history pagination/search with scoped approver fields. See
`WEB_EMPLOYEE_DELETION_AND_HISTORY.md` for contract, test and real-JWT/hosted
PostgreSQL evidence, independent zero cleanup and concurrency limitations.
The remaining concrete implementation gap is degree-derived starting-title
creation. Final role/deployment/acceptance gates still apply.

Current reviewed continuation completes imports/platform/demo control
localization, HR work-only edit payloads, administrator private-field forms,
full-name/work-email search, tenant organization-unit filtering, 1-240 month
rule editing and 0-100% salary percentage bounds. Existing higher percentages
remain readable and require explicit correction before a title edit; no data
was clamped. All 22 affected browser tests pass, including actual API search,
unit filter, private-field save and pending-save guards. Independent static
actual-diff review found no concrete blocker. Full backend validation passed
170 tests before the directory/bounds additions; the final 80 employee/progression/title tests, lint and catalog checks also pass.
The production build passed after the final source changes.

Next concrete parity gaps: employee deletion, degree-derived starting-title
creation, and combined progression-history pagination beyond 100 events.
See `WEB_DESKTOP_PARITY.md`. Keep at most two agents active including root;
continue after committing because the owner resumed work. Preserve the owner's
backup stash. No release merge/tag or issue49 closure until acceptance and
deployment evidence pass. The older in-progress entries below are historical.

`f963e0d` is pushed and exact Web CI46930249661 passed 333 desktop, 157 backend,
55 browser and five auth tests, plus build/catalog; Vercel succeeded. The next
reviewed batch localizes imports/platform/demo and aligns the separate rule
editor with desktop's 1–240-month range. Six import/platform workflows, three
expanded platform/demo/track checks and seven progression API tests passed;
lint/build/catalog passed. Arabic platform mobile inspection found the new
header sign-out label hidden by existing icon-only styles; a LogOut icon and
regression assertion fix it, with final focused verification underway.

A further actual parity/functional gap is being fixed separately: the employee
form sent protected admin fields on every HR update, causing correctly enforced
server denial of allowed work-detail changes. Server-derived form capabilities
and role-appropriate payloads are in progress, with existing private fields to
be exposed only to authorized admin forms. Continue autonomously, at most two
active agents. No release merge/tag or issue49 closure yet.

`0736bd5` is pushed; manual Web CI46928490216 passed 333 desktop,142 backend,
54 browser and five auth tests, plus build/catalog. Vercel succeeded. The next
continuation closes the actual desktop promotion-target configuration gap and
localizes hierarchy/audit. See `WEB_TITLE_PROMOTION_TRACKS.md`: 25 title tests,
new create/remove browser flow, existing workflows and hosted PostgreSQL
concurrent target/foreign denial/audit/zero-cleanup checks passed. Independent
actual-diff review found no blocker. All 157 backend tests, lint, production build and catalog verification passed
locally before committing this continuation. Imports localization proceeds separately. Do not
merge/tag/close49 until deployment and remaining acceptance gates pass.

The owner resumed autonomous work. `a983a1a` was pushed and Vercel succeeded;
no GitHub Web CI run was created for that push despite an enabled workflow and
mergeable PR. The continuation adds `workflow_dispatch` so exact-branch checks
can be requested directly. Local dashboard, account/invitation, settings,
recognition and report UI localization now uses explicit messages. Five auth
checks passed, including invitation field/mode preservation; six existing
dashboard checks and the expanded dashboard language check passed. Eleven
combined dashboard/settings/recognition/report workflows passed. Final affected checks, build and independent review passed; exact-commit CI
remains required. Report summaries/table prose and PDF/CSV exports remain in the backend's
existing language. Keep the partial-language disclosure. The earlier pause below
is historical, not an instruction to stop the resumed run.

### User-requested pause after the localization commit

Pause only after committing this continuation. No new implementation should run
until the owner resumes. Worktree: `MyHR-public-release-completion`; branch:
`feature/public-release-completion`; PR71 remains draft against `web`.
Final two language checks passed after fixing the Arabic drawer action-bar
alignment; static independent re-review found no blocker. Local build/lint,
catalog verification, 29 employee API tests and the affected employee/title/
progression browser workflows passed. The Arabic drawer and mobile history
captures were inspected; this is not complete linguistic or RTL certification.

Next on resume: verify the committed revision and push this commit, inspect its
exact CI/Vercel checks, then continue remaining explicit page localization and
the page-by-page desktop comparison (dashboard, hierarchy, recognition,
settings/account/invitations, imports/audit/reports and platform/demo). Preserve
the existing partial-language disclosure and raw unknown API errors. Render
still follows `web`; preview protection/CORS and backend alignment remain open.
Do not merge, tag `web-v1.0`, or close49 before the recorded release gates pass.
Use at most two active agents. All helper agents are idle at this pause.

Continued after `a1200a0` passed exact Web CI46829613497 and Vercel. Employee
directory/create/edit, profile performance/history contents, promotion/increment
review/rules and title management now have explicit Hungarian/Arabic messages.
Structured employee history fields preserve tenant filtering and user data while
allowing description localization; all 29 employee API tests passed. Four
employee browser workflows, five combined progression/language checks and six
combined title/language checks passed. Catalog reproducibility, lint and the
production build passed locally. Independent review of this continuation found
no blocker; final exact-commit CI is required. Remaining application pages and
hosted/deployment acceptance are still open. Continue them autonomously with at
most two agents; this checkpoint is not a request to stop or a completed release.

A fresh reviewer with tools inspected the actual full diff through1cdad71 and
found one P2 review-save/editor-switch race. The fix disables editor switching
and pagination while saving; its actual delta was re-reviewed as resolved and
the delayed-PUT regression passed. No confirmed tenant/auth/scoring/audit blocker
was found. See `WEB_RELEASE_REVIEW_2026-12-02.md` for limits. Personal profile
labels/date/currency/promotion summaries and RTL tab arrows are now localized;
five affected browser checks and lint passed. The same reviewer inspected the
actual localization delta with no new blocker. Exact final CI is pending; remaining pages and deployment gates still
prevent merging/tagging. Earlier reviewer-tool limitations below are historical.

Vercel CLI access is restored. The preview failure was missing Preview-scoped
public configuration, not a source build failure. Four existing public
Production values were copied to this release branch's Preview scope only;
redeploy `dpl_CGFaeHqr7cV54rK3LTHZvvhSjWEn` reached Ready on `ef99918`, and all
PR71 checks became green. Web CI46820120394 passed 333 desktop,142 backend,
50 browser,four auth tests and build/catalog checks; GitGuardian passed.
See `WEB_PREVIEW_DEPLOYMENT.md` for evidence. Anonymous preview requests still
redirect to Vercel authentication, and Render rejects preview-origin CORS.
Render still deploys `web`, so the new employee APIs are not deployed there.
No CORS/protection/production-branch change was made. Full end-to-end preview,
remaining page localization, complete independent diff review and final parity
checks remain; keep PR71 draft and do not merge/tag/close49 yet.

Draft PR71 is open against `web`. Revision `e48f39f` passed exact full Web CI
`46818856320`: 333 desktop, 142 backend, 49 browser and three auth tests,
frontend build and GitGuardian. Vercel preview deployment failed at
`dpl_G55GWrmkhLoe2yuyn4uSehXMkfoR`; detailed logs are unavailable because native
browser control is unavailable and no saved CLI authentication was found. A
sanitized error block was requested asynchronously; no deployment failure cause
is claimed. Complete final-diff review also remains unavailable: the helper
could review supplied excerpts but had no execution/filesystem tools. Do not
merge or tag the release. Core login/navigation localization is now being
verified; see `WEB_LOCALIZATION.md` for its incomplete coverage and checks.

Core localization is pushed as `aa1c0f0`; local lint/build, four auth tests and
seven affected shell/language/performance checks passed. Arabic desktop capture
was inspected: navigation is localized on the right, employee/tenant data is
unchanged, page content is explicitly still English. A final source comparison
found that corrections must retain the original performance evaluator; that
parity fix passed all 29 employee API tests using a different correcting HR
officer and separate audit identity. Final CI must cover the correction commit.

Continue autonomously with at most two agents total and focused token use.
Existing login changes were preserved. Performance history/add/edit now exists
on `feature/public-release-completion`; see `WEB_EMPLOYEE_PERFORMANCE.md` for
test evidence, hosted cleanup and review limits. Full backend 141 and browser 47
passed; production build passed. The score-band and five-tab follow-up passed
29 employee API tests, nine affected browser tests and lint; three auth/login
tests passed too. Gauge/rubric/trend follow-up passed lint, production build and
the affected browser workflow, with visual capture inspection. Exact CI, full diff review and remaining language/
visual parity are still gates. The pictured password was fake according to the owner; no rotation is
required because of that screenshot. No holdout or scientific decision changed.

## Latest dashboard and release checkpoint

PR70 merged at `44bf24bee138e168f5ccba8dd68c789c8b7a1ef9`; exact-head CI
`46732888015` and merge CI `46733626415` passed. Render and Vercel deploy from
`web`, and the signed-in dashboard was observed after deployment. Sixty labelled
synthetic demo employees and one demo title were created through the hosted API;
the import and a repeat no-op were verified. The signed-in dashboard was observed
showing 60 after the expansion.
Issue 50 was closed after checking its implementation and evidence. Issue 49
was reopened after a parity audit found title-management endpoints lacked the
desktop administrator-only restriction; the release branch adds that gate.
The Windows installer is an unsigned prerelease. Interruption recovery remains
inconclusive and idle-sleep recovery is unverified. On December 2 the owner
confirmed that the pictured password was fake; that screenshot is not an
outstanding credential-rotation blocker. See `WEB_PREVIEW_DEPLOYMENT.md`.

Render preview API is at https://myhr-backend.onrender.com; Vercel built
feature/preview-deployment 6c65507 and authenticated dashboard access succeeded.
Public checks returned 200 for `/health` and 401 for an unauthenticated dashboard
request. Render configuration specifies `sslmode=verify-full` and the project CA;
authenticated dashboard access passed after deployment. A local read-only
connection independently verified the same CA. CORS preflight allowed the
configured frontend and rejected an unrelated origin. A live one-row invalid
synthetic import completed with the expected row error and idempotent retry;
its job and audit entry were independently verified removed. A second synthetic
foreign-tenant job was excluded from the public job list and denied on status,
results and resume; its job, user and organization were independently verified
removed. A 500-row invalid synthetic import was observed running before a Render
restart and later completed with row errors; its job and audit entry were verified
removed. The test did not establish whether the restart interrupted processing,
so restart recovery remains inconclusive and sleep recovery remains unverified.

PR69 merged at c567113c36a0ca2ef88b1881eb05fa4d8a42a252 after exact-head
CI 46711181963 passed; merged CI 46711989525 passed. The independent reviewer
was unavailable for its test-only diff. Render free compute is a preview,
not production hosting.

PR68 promotion trend and organization distribution merged at
e1298065b45cda973ba7cca5c5df30be749a39e3; exact-head CI 46710176617 passed.
Merged CI 46710976540 was running at this checkpoint. The final reviewer inspected
the implementation and documentation; a usage limit prevented re-review of the
last three exact-match test selector changes, which passed six focused browser
tests before full CI. Hosted synthetic analytics fixtures and audits had
independent zero cleanup counts. The user has a Vercel account but no backend
host; no Vercel CLI or linked project was found locally and there is no deployed
public application. No service purchase is authorized.

Issue #49 dark-theme title create/edit/delete and #50 keyboard commendation and
sanction issuance/resolution now have focused local browser coverage; all eight
title and recognition tests passed. This is not an exhaustive accessibility or
screen-reader audit. The requested independent reviewer became unavailable due to
a usage limit before reviewing these test-only changes. Full CI is still required.

PR65 dependency security merged at 0b329dc5adb5698d3587a55d8a48bfc92a631d04;
exact CI 46652140919 and merged CI 46652860739 passed. PR66 linked the verified
unsigned Windows preview from the landing page and merged at
47a9c69b5c441c6f4cec06abea18d68affbe052c; exact CI 46652232191 and merged CI
46653092967 passed. PR67 workforce timeline merged at
8b46e4995be6d0b34c3f6bdc59911179daf4530e; exact CI 46653224429 and merged CI
46653892163 passed. Hosted synthetic timeline cleanup was independently zero.
The website has not been publicly deployed: Vercel and compatible backend hosting
access remain unresolved. The Windows preview artifact and checksum are recorded
later in this document. Do not claim the entire application is complete.

Dashboard promotion trend and organization distribution work follows PR67; see
WEB_REPORTING.md for hosted verification, cleanup, local checks and limitations.
Its exact PR head CI and merge must pass before it becomes part of web.

The user resumed autonomous work through morning/full delivery. Do not treat the
previous pause as active. Follow WEB_DELIVERY_ROADMAP.md; preserve existing work.

PR58 is MERGED into web at329575cd95635405e96273eb8b40f5f9ad555800.
Final feature commit ca8168e72dde75a2f72d1b6cc26fbed1cb87a043 passed all
checks (Web CI46540849316). Merged CI46541306516 passed on exact merge commit.
Current branch is feature/tenant-settings-users, advanced to that web merge.
Settings branch now includes an initial tenant settings/users API, frontend,
migration c7204a619e32 and focused tests. No hosted settings migration or
verification has run. Account creation/linking/password recovery remain unfinished;
linking arbitrary known emails is unsafe without identity-owner consent. Review
concurrency, UI, auth and complete provisioning before considering milestone done.
The services preserve desktop QSettings, lock organization writes, use revisions,
protect last admin, and link only existing verified Auth identities using metadata
queries (no passwords). Account registration/password recovery still need design.
PR58 feature/import-parity-recovery contains completed audit/import parity.
Source/checkpoint a30afc740de0e629aacf975ffa427451c5e0e712 passed Web CI46469282213:
332 desktop,98 backend,30 browser,frontend and GitGuardian. Hosted access restored;
rollback-only index probe passed, migration b6d7038f0b51 applied. Real hosted
XLSX parity/history/partial errors/idempotency/cancel/purge/results/audit/foreign
isolation/RLS checks passed, all fixture cleanup asserted zero residue. Dedicated
owned8001 server stopped. See WEB_AUDIT_IMPORT_COMPLETION.md for limits/evidence.

One PostgreSQL grouping issue was fixed by reusing the same actor SQL expression;
5 focused audit tests and hosted full driver passed afterfix. The same final
reviewer accepted the supplied delta with limited source-only review. Inspect
exact final head CI before merging58, then inspect merged-web CI. No local full
suite needs repeating absent another meaningful fix. Reporting checkpoint55 is
fd163a3409c45911c711fb2f151fb9454cc5c619; released web before58 is
2d3efb43b515559c08367988f18ab35bfbf633b4 (PR57).

Next settings/users: desktop GeneralTab stores company name/subtitle/address,
fiscal MM-DD and timezone in QSettings; web needs tenant DB settings. User tab
creates HR accounts, soft-deactivates accounts and changes passwords locally.
Web must use Supabase Auth, linked profiles, last-active-admin protection and
atomic audits. backend/scripts/link_supabase_user.py validates existing auth.users
email and UUID before linking. Privileged Auth provisioning/hosting access has
not been confirmed. Do not create password-only web profiles. Current AuthProvider
redirects every unauthenticated route except /login, so registration/password
recovery/landing routes will need explicit public-route handling if implemented.
Desktop anomaly page is a synthetic-only demo; preserve scientific boundaries.

Use C:/Users/muham/miniconda3/python.exe explicitly; non-login python resolves to
another installation. Ignored backend/.env, frontend/.env.local and
.scratch/LOCAL_AUTH_HANDOVER.md contain authorized configuration. local_auth.load()
returns DPAPI credentials; never print them/tokens. Prepared ignored hosted drivers
remain local. No permanent branch, research holdout or scientific decision changed.

## Settings progress checkpoint

Initial settings commit f84df92 adds tenant settings data, migration, API and
UI for organization information and role/active management of existing users.
Focused backend/migration tests passed4; lint/build passed. First browser run
found missing PUT in CORS; fixed and both affected browser tests passed (23.8s).
Account invitation/provisioning, self-service password change, tenant branding
propagation, concurrency/hosted verification and full milestone suites remain.
The schema migration is NOT applied hosted. Do not merge this partial work.
Arbitrary linking by email was removed: require identity-owner consent.

## Invitation implementation in progress

One-use random invitation links are implemented locally. Only digests persist;
acceptance requires a verified Supabase Auth identity whose server-verified email
matches, and checks expiry/replay/issuer status under tenant lock. Sign-up/sign-in
and acceptance UI is present. Synthetic mocked tests cover secret handling, wrong
identity/token and replay; 6 focused backend/migration tests passed. Tenant
branding and current-password change UI were added. Lint/build passed before
the latest small sign-up correction. This is unfinished and unverified hosted:
need invitation expiry/issuer/concurrency tests, full browser flows, registration
confirmation and real Auth ownership checks, safe hosted migration/cleanup, full
suites and final review. Privileged session queries auth.users only after verified
JWT; no password is stored by MyHR. Explicitly verify production Auth settings
and SMTP/redirect behavior; never claim hosted email delivery without testing.

Invitation checkpoint 54061bf is pushed to draft PR59. Additional uncommitted
changes test expired/revoked/disabled-issuer invitations and allow editing user
names. Six initial backend/migration tests passed; the five current focused
tenant tests passed after expiry checks. Prior lint/build passed before the
latest sign-up/name UI changes. No settings migration was applied hosted; no
real account or email was created/sent. Continue with invitation security review,
real hosted identity verification and cleanup, browser/full suites and exact CI.

## Hosted settings verification

Both settings migrations were rollback-probed with forced RLS/grants/isolation
and applied hosted; head d8a4c26a95f7. Authenticated real-admin settings/branding/
users/invitation, wrong-email/foreign denial and RLS checks passed, synthetic
fixture/audit cleanup zero residue. Actual redemption of two synthetic Auth
identities in a rollback-only transaction passed and left no residue; it used
service calls with synthetic claims, not real second-account JWT/email delivery.
Issuer now must remain linked in hosted mode; focused tenant tests and hosted
rollback redemption reran after fix. Hosted server stopped. See WEB_SETTINGS.md.
Finish browser/invitation/password verification, final reviewer and exact-head CI.

## Settings merged; anomaly review next — 2026-12-01

PR59 merged to web at 7ff2eddcc989402c32220276773725e177752916. Exact PR
head c2edab288fb6eacc75fe17d3a8e53055c91e6518 passed Web CI46544081185:
backend, desktop, frontend and 32 browser tests, plus GitGuardian. Merged-head
Web CI46544532973 passed on the merged commit. The independent reviewer inspected the actual diff;
its wrong-account switch finding was fixed, and local-only sign-out avoids other
sessions. Hosted evidence, cleanups and remaining SMTP/password/concurrency
limits are in WEB_SETTINGS.md. Account-switch flow was not browser-tested with
real hosted Auth. No email was sent during verification.

New branch feature/synthetic-anomaly-review is based on the merge. Desktop
src/ui/pages/anomaly_review.py uses the shared demo_pipeline.py: three fixed
synthetic development scenarios, evidence queue, method comparison and labeled
synthetic evaluation. It does not use real employee histories or the locked
holdout. Isolation Forest requires scikit-learn, absent from backend requirements;
model execution needs a bounded resource and deployment-compatible dependency
and must never drive personnel actions. Design tenant-scoped jobs and inspect
restart/isolation/retention carefully; do not reuse employee-import rows in a way
that implies imports or touches personnel data. No anomaly implementation or
new migration has been made yet. Next inspect merged CI, implement on this branch,
test and document independently; research/duplicate tasks remain separate.

## Synthetic review implementation checkpoint

On feature/synthetic-anomaly-review, the desktop synthetic demonstration has a
separate admin-only tenant-scoped job API and web evidence/queue/comparison/truth
workspace with CSV/PDF. Hosted migration e95b21ac4301 was rollback-probed then
applied. Real Authenticated API synthetic execution and foreign denial, RLS,
exports, simultaneous PostgreSQL claim and exact fixture cleanup passed; owned
server stopped. The final reviewer inspected the actual diff and findings were
addressed. See WEB_SYNTHETIC_REVIEW.md for limits. Complete focused tests after
the last UI/policy changes, full exact-head CI, PR review/merge and merged CI.
No holdout was touched and no real employee was used or changed.

## Platform administration checkpoint

PR60 merged web 5c44e09c4e5fd1781feb55941e0633ef92c3b6f3; merged CI46548772927
passed. On feature/platform-administration, server-owned operator allowlisting,
separate platform audit, consent-based first-admin invitations, safe default
seeding and organization suspension are implemented. Hosted migration
f437a1d9e286 was rollback-probed then applied. Real Authenticated platform API
and synthetic organization cleanup passed; Postgres concurrent suspension/job
publication passed. No persistent operator allowlist was set. Final reviewer
inspected actual diff and a worker race was fixed. See WEB_PLATFORM_ADMIN.md for
limits. Finish focused checks, full exact-head CI, PR and merge/merged CI.

CI46551540359 found local-mode identity and React effect lint regressions. Hosted
identity suspension remains enforced; the local development helper no longer
requires a session. Pagination loading now starts in event handlers. Focused
auth/platform tests (10), lint and both affected browser tests passed after the
fixes. Exact-head full CI must be rerun before merging PR61.

PR61 merged at ac71ffd672c543e3bda9619e81ad39225ae1f652 after all required
checks passed on fa2b18ff8c26758740f3ce64fe1106c686c6f4c9 (CI46552113307).
Merged-web CI46552599908 passed. Hosted platform verification and its cleanup
are documented in WEB_PLATFORM_ADMIN.md; real second-account invitation and
public deployment remain unverified.

## Windows installer in progress

Branch feature/windows-installer starts at the reviewed PR61 head, which is an
ancestor of the merge. The first-run launcher creates a profile-local database
atomically with user-chosen admin and officer passwords; the focused isolated
initialization, overwrite and legacy-default rejection test passed. PyInstaller
and a signed Inno Setup compiler are installed only in ignored .scratch. The
first packaging attempt exposed and fixed spec-relative paths; the next build is
running. No installer has yet been verified or published. Complete bundled-app
and installer install/launch/upgrade/uninstall tests, document security and
signing limits, obtain the final read-only review, and run exact-head CI before
any PR merge. Preserve profile data on uninstall. The desktop's existing
password storage remains SHA-256 and should not be represented as modern KDF.

## Missed 09:00 checkpoint, 2026-12-01

The session resumed after the 09:00 Budapest checkpoint; delivery was not
complete at that time. The platform merge and green CI above are complete.
Windows packaging is uncommitted on feature/windows-installer, with the first-run
database test passing and a clean, pinned build running; no setup executable has
yet been verified or published. A separate ../MyHR-landing worktree contains
uncommitted public landing changes on feature/public-landing. Its implementation
and tests are unfinished. The implementation helper and read-only reviewer hit
an agent usage limit; no installer review is claimed. Hosting accounts and a
verified public deployment remain unavailable, and previously documented web
parity gaps and final integrated release checks remain. No release URL or
percentage completion is asserted. Continue authorized work rather than treating
this checkpoint as a finished application.

## Landing and installer follow-up

Public landing PR62 merged at 8896399762679b93910cb19a727027f237e45f49;
exact PR CI46646294046 and merged-web CI46646978915 passed. Public hosting
and an installer download URL have not been configured or verified.

On feature/windows-installer, the pinned Windows build completed and the
setup executable SHA-256 was
908f4be137fffd4aa45ac65fe611ca2ed00db263b61848d850e3218ec20695ee
(87,294,095 bytes). The final bundle was checked for Python and Qt notices,
Qt runtime and exclusion of unused Qt Data Visualization. A synthetic profile
passed installed first-run setup, authenticated login, upgrade and uninstall;
its database hash stayed unchanged across upgrade/uninstall. A separately
launched frozen app completed the synthetic review worker. The reviewer
inspected the actual diffs and license-file attribution; this was not a license
compliance certification. Installer signing, public download and exact-head CI
are still pending. Local run-owned synthetic directories remain under ignored
.scratch because automatic policy review blocked the requested recursive cleanup;
no hosted records were created in these installer checks.

Installer PR63 merged as 01368f74415717509527f8e32a6a71cc5524d962 after
exact-head CI46649374118 passed; merged CI46650002233 passed. The unsigned
Windows preview was published at
https://github.com/ibrahimify/MyHR/releases/tag/windows-preview-2026.12.01.
GitHub reports the recorded SHA-256 and 87,294,095-byte size; an unauthenticated
HTTP HEAD to the executable returned 200. This is a preview, not a signed build
or evidence that the hosted web application has been deployed.

Multilingual reporting PR64 merged as 32d5e922d0fa1dc47dbc2dba4c0e907cd30d465f
after exact-head CI46649639389 passed; merged CI46650286455 passed. See
WEB_REPORTING.md for hosted cleanup and mixed-direction rendering limits.
