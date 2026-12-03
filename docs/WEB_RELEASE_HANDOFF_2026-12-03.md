> Current result: PR [#73](https://github.com/ibrahimify/MyHR/pull/73) delivered parity fixes at `db85bed95bcf20180f15aa9e782d44b26ef1c984`; PR [#74](https://github.com/ibrahimify/MyHR/pull/74) preserved theme preferences at `c7f529a5e87fae293838c54ce8b6d767eb13b11d`. Both candidates and merged CI passed, both public revision markers matched each tested application revision, translated exports/roles and theme reload checks passed, and independent cleanup found zero checked run-owned residue with 60 pre-existing employee rows unchanged. See [WEB_PARITY_ACCEPTANCE_2026-12-03.md](WEB_PARITY_ACCEPTANCE_2026-12-03.md) for the screenshot index and four BLOCKED acceptance gaps. The rest of this handoff is historical context; its approximate completion score is not a current measured result.

# Web release and Kiro handoff — 2026-12-03

Latest application follow-up: PR [#76](https://github.com/ibrahimify/MyHR/pull/76),
`609ecec7e507a2b9327e080b39dd8f3a99720684`, corrected the HU/AR edit-dialog heading.
Candidate and merged CI passed; both public markers matched, and all 24 final
dialog/localization/cancel checks passed without an employee mutation request.
See the acceptance matrix and local `web-deployed-form-final/manifest.json`.
Subsequent documentation-only source revisions keep their final CI/marker proof
in `.scratch/parity-2026-12-03/final-release-proof.json`; no application code or
business fixture needs changing to update this handoff. The four blocked gaps remain.

Invitation follow-up on `58e35ad` now proves consumed-token replay and expiry
rejection using the actual verified HR identity and a guarded, directly seeded
invitation-only control. The control changed from 409 (already-linked account) to
404 after expiry alone changed; it was independently cleaned with all organization
profiles unchanged. No email or new account was created. The remaining onboarding
gap is specifically fresh hosted signup/email confirmation, not those rejection
cases. Evidence and limits are in the acceptance matrix and local
`invitation-hosted-state-proof.json`.

## Verified outcome

PR #71 merged to `web` at `6321b7a8a3339be481aaf7e6c583adc1e39d2ce7`.
Candidate CI 46989902764 and merged CI 46990485867 passed: 333 desktop,
200 backend, 62 browser and five auth checks, plus build/catalog checks.
Public Render health and Vercel HTML independently reported this exact revision.
The Windows preview download returned HTTP 200.

With explicit owner authorization, the actual public frontend/backend and saved
administrator organization passed degree-derived employee creation, all five
profile tabs, weighted performance creation/correction (80 then 84), and typed
employee deletion. Independently committed checks found zero disposable
employees/titles/reviews/audits afterward and the original starting-title mapping.
The reference counter intentionally remains monotonic. No real employee changed.
Private probe scripts and captures remain locally in `MyHR/.scratch`.

The follow-up fixes desktop profile action placement and long-name wrapping.
Its desktop long-name regression passes at 1366x768 in English and Arabic;
the prior six affected deletion/edit browser checks also passed.
Check the follow-up PR's exact-head CI before merging; this file does not claim
that a future revision is deployed.

## Supported scope and remaining acceptance

Owner explicitly excludes mobile: support desktop/laptop widths only. Stop
adding mobile work. Existing historical mobile checks are not release gates.
Engineering is approximately 90/100 complete; this is a judgment, not a measured
test-coverage percentage. Do not claim 100% or create `web-v1.0` yet.

Remaining work: final desktop control/permission comparison against `thesis`,
real second-account invitation/redemption and configured operator-versus-tenant
matrix, interruption/idle-sleep recovery, deployed report/export checks, and
explicitly resolve supported localization/RTL PDF limitations. Prior hosted
interruption evidence was inconclusive; do not silently relabel it passed.
Sending invitation email requires explicit owner instruction; use existing
authorized accounts or request that narrow authorization if needed.

## Kiro master instruction

Continue this repository autonomously to desktop/laptop web release completion.
Use exactly two concurrent agents maximum INCLUDING the coordinator; assign one
bounded implementation/verification task to the helper, with no nested agents.
Read AGENTS.md, this file, WEB_DESKTOP_PARITY.md and the current Git/PR/CI state.
Use short updates, targeted searches and affected checks; run the full required
CI once per final candidate. Do not reimplement merged work or repeat successful
live fixture tests for documentation/CSS-only changes. Preserve dirty work,
credentials, evidence and permanent master/thesis/research/web branches. Never
force-push, reset destructively or git-clean. Engineering commits and normal
pushes are authorized. Do not merge the draft research PR, freeze the protocol,
inspect/run/score/unlock holdout data, claim expert review, or automate personnel
decisions. Use disposable synthetic records only within existing authorization;
clean them independently and keep counters monotonic. No outbound email without
explicit authorization. Read relevant skills before Supabase/schema/UI work.

First finish the current follow-up CI/merge/deployment. Then work through the
remaining desktop acceptance above, fixing concrete failures and recording exact
revision, test command, result and limitations. Coordinate implementation and
independent actual-diff review; do not stop merely because a commit completed.
If an external authorization blocks one item, document it and continue all
independent work rather than inventing a passing result.

DONE means: every agreed desktop web workflow and role boundary works on the
public deployment; laptop/desktop light/dark and English/Hungarian/Arabic controls
are checked; invitations/account, imports and recovery, employee lifecycle,
performance, hierarchy, titles/rules, recognition, promotions/increments,
reports/exports, tenant settings and operator controls have recorded acceptance;
all required CI is green on the final revision; independent review has no known
blocker; frontend and backend revision markers match that merged revision;
disposable data is removed; installer/landing links work; limitations are explicitly
agreed, docs/issues reflect reality, and the repository has no abandoned active
worktrees. Only then report 100% and prepare the release tag. Preserve research
scientific gates regardless of application release status.
