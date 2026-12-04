# Release readiness - 2026-12-04

Current acceptance covers administrator and HR workflows. The owner excluded
platform-operator access and fresh signup/email confirmation; these are **out of
scope**, not passed tests. Historical results retain their original scope in the
[December 3 matrix](WEB_PARITY_ACCEPTANCE_2026-12-03.md).

The follow-up implements dashboard distribution/promotion charts and native
timeline defaults, profile progression milestones, all-period performance trends,
five-axis rubric charts, hierarchy diagram controls/reporting links and audited
administrator directory CSV export. The
[desktop/web control audit](THESIS_WEB_CONTROL_AUDIT_2026-12-04.md) explains the
remaining interface and permission differences.

## Closeout evidence

Candidate `472562daebe3c734c34ca7cbe86033fc450efa7c` passed
[CI 47404441937](https://github.com/ibrahimify/MyHR/actions/runs/47404441937):
333 desktop, 226 backend, 100 browser and 8 authentication tests, plus frontend
build, lint, dependency audit and translation guards. Kiro independently reran
the corrected eight-auth suite locally (8 passed, 48.3 seconds). Final merged
revision and deployed markers are recorded after deployment verification.

The full sealed populated web matrix contains 252 captures across EN/HU/AR,
light/dark and 1366x768/1920x1080. The final reviewer directly inspected all twelve
populated dashboard viewport images; all passed. Representative Qt/profile/
hierarchy comparison and deliberate platform differences are in the
[visual review](WEB_POPULATED_VISUAL_REVIEW_2026-12-04.md).

### Isolated hosted recovery

The replacement scoped token read the isolated Supabase project successfully
(HTTP 200, ACTIVE_HEALTHY). Existing Alembic migrations were applied using
certificate/hostname-verified TLS. Disposable preconfirmed Admin and HR Auth
accounts authenticated with passwords against that project; both resolved their
correct role and read the dashboard (200). HR export/import/audit routes returned
403; anonymous employee access returned 401. No email was sent and no existing
production identity or privilege was changed.

A free isolated Render service hosted candidate `472562d`. A real 200-row
synthetic employee import committed 2 rows before an organization-row lock held
further work. Render accepted a service restart and recorded `server_restarted`
at 19:07:26 UTC. Provider logs show replacement startup at 19:07:52 and old-server
shutdown at 19:07:57; the lock stayed held for 90 seconds after restart acceptance.
After release, automatic recovery completed all 200 rows with zero failures.
Independent database queries found exactly 200 employees, 200 unique references
and one bulk-completion audit. Replaying the same idempotency key returned the
same job. This establishes provider-restart recovery; it does not claim a
specific OS kill signal. Private proof: `hosted-recovery-proof.json`, provider
restart events/logs under `.scratch/housekeeping-2026-12-04/`.

### Idle sleep, cold start and cleanup

Staging received no application requests during a 17-minute idle window beginning
19:09:58 UTC. Provider logs record shutdown/old-process exit at 19:24:27 UTC.
The next health request at 19:27:00 caused a fresh server startup at 19:27:32;
HTTP 200 returned after 32.343 seconds at candidate `472562d`. Database counts
remained exactly 200 employees, 200 unique references and one completion audit.
This is actual provider idle/cold-start evidence, separate from browser reconnect.

The owned Render service was deleted (204) and the isolated Supabase project was
deleted (200). A separate verification process then received 404 for both provider
resource GETs. Disposable Auth accounts and synthetic import data were removed
with the isolated project. Private proofs: `hosted-idle-proof.json`,
`staging-cleanup-actions.json` and `staging-cleanup-independent-proof.json`.
The free-project slot is available again for the owner to restore Milestone.
No paid resource, shared production recovery restart or privilege change occurred.

### Desktop and account scope

Native automation still returns missing-pipe OS error 2. The owner performed the
read-only dashboard, Peter Ahmed personal/performance, hierarchy search/person
selection and language/theme checks and reported all work correctly without
errors. This is owner-reported manual acceptance, not automated native input.

Hosted username-alias behavior has browser-test coverage. Disposable staging
Admin/HR identities passed actual Supabase password login and role checks; they
are not persistent public demonstration accounts. Hosted login requires an
existing authorized email/password; offline desktop passwords are not hosted
credentials. At the owner's request, the hosted organization's display name was
changed through the authorized settings API to **MyHR**, retaining the other
settings. The final recorder fixture uses the same name; its historical capture
predecessors retain their original branding as provenance.

## Populated comparison and media

The owner authorized desktop work records for the public demonstration. Capture
fixtures omit source login/password records and private/contact fields, use
owned disposable databases and verify that the source database hash is unchanged
within each capture. The earlier sealed source hash and final media source hash
are recorded separately because the source file changed around the owner
manual desktop check; this is not represented as one unchanged file across runs.
Private evidence lives under `.scratch/parity-2026-12-04/` and is excluded from Git.
These are actual Qt/browser captures, with offscreen Qt and local loopback web
environments explicitly identified. They do not prove native input or hosted
worker recovery. The final public recording was produced after the application/visual checks,
real idle/cold-start check and independently verified staging cleanup. It uses
the MyHR name, a production-mode browser build, 307 work records and 128 units,
with zero browser page errors and zero API mutation requests. MP4 and GIF are
each verified at exactly 30 seconds; public provenance records hashes, capture
time, source fingerprint and the source-database hash. The source stayed
unchanged throughout the final capture. See [MP4](media/web/myhr-web-demo.mp4),
[GIF](media/web/myhr-web-demo.gif) and [provenance](media/web/myhr-web-demo.provenance.json).

## Validation and release

Candidate validation is recorded above. Final artifact CI, media provenance,
merged revision and public deployed marker checks are recorded in PR #80 after
they complete. Historical December 3 runs retain their named revisions.

No `web-v1.0` acceptance tag or 100% claim is justified while required evidence is
missing. A completion percentage must name its checklist denominator and keep
excluded work separate from passes.

## Housekeeping and thesis use

Permanent branches, research evidence and the original desktop database are
preserved. Earlier temporary merged branches were backed up in a verified Git
bundle; desktop untracked frontend tooling and release caches were archived.
Private manifests record those actions. Remove only run-owned resources and
retain provenance for existing public acceptance results.

For thesis writing, cite each result's revision, environment and scope. Desktop
demonstration work records are application examples, not scientific findings.
No research experiment, holdout evaluation or automated personnel decision is
part of this release work. The Windows preview installer remains unsigned.

## Documentation and repository metadata

Permanent branch READMEs were updated without changing their application or
research content: master `86bdb7b`, thesis `32a60b5`, research `cac8b04`.
Their remote heads were independently checked. GitHub description and homepage
now identify MyHR and link to the live welcome page. Kiro removed its temporary
README worktrees; permanent checkouts and historical archives remain preserved.
The web README and final artifacts are included in PR #80.

## Visual acceptance limits

The owner supplied a screenshot of the older public build and disputed desktop
visual similarity during closeout. That page had 60 hosted employees; the populated
local review/media uses 307 copied work records. New charts require the PR #80 deployment
and matching revision markers before the live comparison is meaningful. The web
uses an embedded responsive employee detail layout while Qt uses full-page
panels; source/control equivalence and passing viewport checks do not establish
identical desktop appearance. Exact visual identity or owner approval of the
final deployed appearance is not claimed. A long populated progression-loading
transition observed during recording is excluded from the short showcase, not
represented as completed populated content.
