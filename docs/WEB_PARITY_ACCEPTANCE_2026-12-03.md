# Desktop/web parity acceptance - 2026-12-03

**Historical scope:** the owner subsequently narrowed December 4 acceptance to
administrator/HR workflows. Operator access and fresh signup/email confirmation
are now out of scope, not passed. The
[current handoff](WEB_RELEASE_READINESS_2026-12-04.md) and
[control audit](THESIS_WEB_CONTROL_AUDIT_2026-12-04.md) supersede the outstanding
gate count below; the dated results and their original provenance remain intact.

PR [#73](https://github.com/ibrahimify/MyHR/pull/73) is merged. Main parity revision
`db85bed95bcf20180f15aa9e782d44b26ef1c984` was verified on both public services.
It adds identity-bound navigation, invitation confirmation recovery and localized
exports. Supported engineering checks passed; four external acceptance gaps remain.
This is not a claim of 100% completion.

Theme follow-up PR [#74](https://github.com/ibrahimify/MyHR/pull/74) is also merged
at `c7f529a5e87fae293838c54ce8b6d767eb13b11d`. Both public services matched this
revision, and dark/light reload persistence plus read-only saved demonstration
evidence drill-down passed. Earlier export/action checks below retain their exact
`db85bed` provenance; the only subsequent application change is theme preference.

Later dialog audit PR [#76](https://github.com/ibrahimify/MyHR/pull/76) added the
missing Hungarian/Arabic edit-heading translation and regression assertions.
Its deployed application revision `609ecec7e507a2b9327e080b39dd8f3a99720684`
matched both public markers. All 24 create/edit dialog checks passed on that
revision, including exact translated headings and Escape cancellation, with
zero employee mutation requests and an unchanged selected synthetic record.
Evidence: `web-deployed-form-final/manifest.json`; before-correction evidence is
retained separately. No business fixture was recreated.

## Environments and evidence

- Desktop baseline: sibling `MyHR`, thesis commit `21eed90579a789b61b7c3919d31ced474e35305e`.
- Native automation failed with `Computer Use native pipe is unavailable: failed to connect native pipe: The system cannot find the file specified. (os error 2)` after documented retry/reset.
- Fallback desktop evidence uses the actual thesis Qt widgets, an isolated in-memory database, explicit installed font registration and temporary branding overrides. These are offscreen widget captures, **not interactive native-desktop acceptance**. No real database or stored branding was changed.
- The desktop and local web fixtures use Ada Lovelace, Grace Hopper and Alan Turing with matching work fields. Desktop screenshots: `.scratch/parity-2026-12-03/desktop/` (288 images; 12 size/language/theme combinations, pages, five profile tabs, create/edit forms and settings tabs).
- Local browser evidence: `.scratch/parity-2026-12-03/web-local-final/`; 1366x768 and 1920x1080, English/Hungarian/Arabic, light/dark. Named screenshots cover 12 routes and five profile tabs in each combination. The first sweep is retained separately in `web-local/`.
- Public before screenshots: `web-deployed-before/` (8 administrator page captures) and `hr-before-profile-0.png` through `hr-before-profile-4.png`, all under the same evidence root.
- Public after screenshots: `web-deployed-final/manifest.json` indexes **48 settled captures** of reports, audit, imports and synthetic review in all 12 size/language/theme combinations. Additional saved-run views cover queue, evidence, method comparison and evaluation; the empty evidence view asks for a queue selection. `admin-delete-guard.png` records typed confirmation; `public-welcome.png` records the landing page. Earlier unthemed files are retained but are not the final indexed set.
- Exact deployed exports: `deployed-exports/` contains **9 PDFs, 12 CSVs and 3 JSON previews**. `verified.json` records PDF pages/fonts. Arabic report, audit and Hungarian synthetic output were visually inspected; all PDFs parsed with fonts and no links. Zeros, EUR amounts, canonical import statuses and employee references were checked. The first export batch exceeded the browser kernel timeout after writing 22 files; the remaining two were fetched successfully in a bounded retry. The completed file set, not an uninterrupted batch, is the evidence.
- PDF proofs: `report-{en,hu,ar}.pdf`, `audit-{en,hu,ar}.pdf` and rendered PNG pages under the evidence root. Unsupported codepoints are explicitly represented, not silently dropped.
- Live fixture manifest: `.scratch/parity-2026-12-03/live-manifest.json`; it contains IDs and outcomes, no passwords or access tokens. Evidence stays local and is excluded from Git.
- Clickable local screenshot/export index: `.scratch/parity-2026-12-03/INDEX.md`. Follow-up proof: `theme-release-proof.json`, `theme-{dark,light}-reloaded.png` and `synthetic-evidence-populated.png`. The populated drill-down reads an existing saved development result; it starts no new run and changes no stored result.
- Additional hosted dialog audit on `dda2fe3`: `web-deployed-form-cancels/manifest.json` records 24 create/edit Escape-cancel checks in all 12 target combinations, zero employee mutation requests and an unchanged existing synthetic record. It exposed an English edit heading in HU/AR. The single missing key is now translated; the existing language-switching integration test verifies both corrected headings. Deployed correction evidence is kept separately from that before-correction capture set.
- Hosted invitation state proof on `58e35ad`: `invitation-hosted-state-proof.json` verifies the saved accepted invitation's secret matches, recipient/profile match, accepted-before-expiry state and still-future expiry; the actual verified HR identity receives 404 on replay. A DB-seeded disposable invitation with the same verified recipient first reaches the existing-account guard (409), then receives 404 after only its expiry changes. This proves the expired/replay rejection cases without sending email or creating an account; it is not a fresh-signup acceptance test. Separate cleanup process: zero invitation/audit residue and organization profile count/hash unchanged.

## Page/action matrix

`PASS (local)` is not hosted proof. `PASS (live before release)` refers to deployed
`79fcac76b5ab2e7c1e3a714ff27c1dc32608aa50`, not to an undeployed candidate.

| Surface / action | Desktop reference | Expected behavior | Observed result / priority | Evidence / status |
|---|---|---|---|---|
| Login / account | Local desktop auth; web uses hosted identity | Separate admin and HR sessions authenticate | Both real authorized sessions work | Public Playwright login; PASS (live before release) |
| Signup / invitation | Web-only onboarding | Return to invitation, retain secret locally, reject expired/consumed tokens | Same-tab recovery and safe redirect tested; cross-device requires reopening original link. Actual HR replay of confirmed accepted/unexpired invitation returned 404. Matching-recipient control reached 409 existing-account guard; changing only expiry yielded 404 | `welcome-auth.spec.ts` (6 passed), `invitation-hosted-state-proof.json`; recovery PASS local, replay/expiry PASS live; fresh hosted signup/confirmation BLOCKED |
| Role navigation / errors | Desktop settings visibility | Resolve role server-side, hide privileged entries from HR, retry failures | Final public admin and HR sessions resolve correctly; HR hides Settings/Audit/Import; private,no-store and Vary Authorization verified | `workspace-shell.spec.ts`, `test_session.py`, `deployed-release-proof.json`; PASS local/live |
| Dashboard | `*-dashboard.png` | Usable metrics, charts and filters in supported layouts | 12 desktop combinations fit; HR endpoint 200 | `desktop-parity.spec.ts`, dashboard browser tests; PASS local/live reads |
| Theme preference | Desktop QSettings theme preference | Keep selected light/dark theme through navigation and reload | Validated browser preference; unavailable storage retains a working session toggle. Keyboard navigation and both theme reload directions pass locally; both directions also passed on public c7f529a | `workspace-shell.spec.ts`, `theme-release-proof.json`; PASS local/live |
| Directory / five profile tabs | `*-employees.png`, `*-profile-{0..4}.png` | Search, paginate, keyboard tabs, persist work details | All five tabs captured on authorized HR synthetic employee; tenant IDs and names preserved | employee browser tests; HR live captures and manifest; PASS |
| Employee creation / degree-derived title | Add employee / profile | HR can create work record; selected degree chooses configured title | Initial unconfigured tenant correctly rejected creation; temporary synthetic L7 title enabled degree-derived creation | Live manifest; PASS (live before release) |
| Create/edit dialog cancel and headings | Desktop create/edit forms | Form controls fit supported layouts; cancel saves nothing; translated headings | Missing HU/AR edit heading corrected; 24 final hosted checks on 609ecec verified exact translated headings, Escape cancellation and zero employee mutation requests | `web-deployed-form-final/manifest.json`, `language.spec.ts`; PASS local/live |
| Work edit / private data / deletion | Profile actions | HR work edits allowed; private writes and deletion denied; admin typed deletion | HR update persisted; private create/update and deletion returned 403. Final admin empty confirmation disabled; cancel retained record; typed EMP-0007 deletion returned subsequent 404 | Live manifest, `admin-delete-guard.png`, `api-cleanup-actions.json`; PASS |
| Hierarchy / validation | `*-hierarchy.png` | Enforce parent levels; create/edit/delete disposable tree | Missing division returned 422; HR root/division/department create, edit and delete passed | Live manifest; PASS (live before release) |
| Titles / promotion rules | Settings salary/rules tabs | Admin configuration only; valid bounds and stable shared target effects | Admin created disposable L7/L6 rule; HR titles endpoint denied | title/rule backend/browser tests and manifest; PASS |
| Promotions / salary increments | `*-promotions.png` | Preview plus revision-bound explicit approval | HR approved increment and promotion only on synthetic employee; resulting salary 2945.80 EUR persisted | Live manifest; PASS (live before release) |
| Performance | Profile performance tab | Create/correct weighted reviews; no personnel decision automation | HR synthetic score 80 creation passed; existing correction tests pass | employee backend/browser tests; live manifest; PASS |
| Commendations / sanctions | Corresponding desktop pages | Issue, enforce limits, resolve, preserve history | HR synthetic commendation, sanction and resolution passed | recognition tests and manifest; PASS (live before release) |
| Yearly reports / CSV / PDF | Desktop reports settings tab | EN/HU/AR labels, numbers and Arabic layout; retain names, zeros and formula safety | Final public JSON/CSV/PDF in three languages; zero monthly counts and 2945.80 EUR meaning retained; Arabic PDF inspected | reporting tests, `deployed-exports/yearly-*`; PASS local/live |
| Audit / CSV / PDF | Audit page | Admin only; tenant scope and redaction survive translated exports | Final public CSV/PDF in three languages; marker-scoped synthetic events; Arabic PDF inspected, stable codes/snapshots; HR 403 before release | audit tests, `deployed-exports/audit-*`; PASS local/live |
| Imports / result CSV | Import page | Durable row checkpoints, replay safety, recover browser disconnect | Hosted 3-row submissions completed without duplicates; same idempotency key reused same job; second 3-row job completed while viewing browser was offline, then reloaded. Final public result CSVs translate headers in all three languages and preserve imported/EMP references | `hosted-import-reconnected.png`, manifest, `deployed-exports/import-*`; PASS hosted browser reconnect and exports |
| Forced worker termination / hosted idle sleep | No equivalent hosted desktop worker | Isolated infrastructure; never restart shared production | Local crash/recovery tests are distinct from hosted evidence. No isolated hosted worker available | `test_import_restart.py`; hosted termination/sleep BLOCKED |
| Settings / users | Desktop settings tabs | Admin settings/users; HR denied; avoid touching real account data | Real HR settings/users 403; admin UI rendered; synthetic title/rule mutations only | settings tests and live screenshots; PASS reads/role boundary |
| Synthetic demonstration / exports | No thesis equivalent | Artificial histories only, admin-only; no holdout/personnel inputs | Fixed development scenario completed 100% using 240 artificial histories; admin scenarios 200 and HR 403. Final public saved result views and EN/HU/AR CSV/PDF verified. No scientific experiment or new research evidence claimed | synthetic tests, manifest, `synthetic-*.png`, `deployed-exports/synthetic-*`; PASS development smoke |
| Platform control plane | Web-only | Actual configured operator positive path; tenant accounts denied | Both saved admin and HR return 403; no privilege granted to manufacture success | Live manifest; tenant boundary PASS; operator positive path BLOCKED |
| Public landing / installer | Public distribution | Public welcome and working Windows link | Final public welcome rendered and installer HEAD returned 200 | `public-welcome.png`, `deployed-release-proof.json`; PASS live |

## Validation and review

- Desktop regression: `python -m pytest tests -q` - **333 passed**.
- Exact candidate [CI 47061486482](https://github.com/ibrahimify/MyHR/actions/runs/47061486482) and merged [CI 47062717923](https://github.com/ibrahimify/MyHR/actions/runs/47062717923) are green: **333 desktop, 216 backend, 79 browser and 6 authentication checks**, plus frontend build, lint, TypeScript, dependency audit and catalog guards.
- Theme follow-up exact candidate [CI 47066584603](https://github.com/ibrahimify/MyHR/actions/runs/47066584603) and merged [CI 47067309203](https://github.com/ibrahimify/MyHR/actions/runs/47067309203) are also green. Focused theme browser check, lint and TypeScript passed locally. The saved preference is read only after mounting; initial server/client state both remain light. Excerpt review found no concrete blocker.
- Edit-heading exact candidate [CI 47071080298](https://github.com/ibrahimify/MyHR/actions/runs/47071080298) and merged [CI 47071936007](https://github.com/ibrahimify/MyHR/actions/runs/47071936007) passed. Focused language integration, lint and desktop catalog guard passed. A bounded AST audit found zero missing catalog keys for literal/conditional-literal `t()` arguments; dynamic labels are excluded. Excerpt review found both translations accurate and no concrete blocker.
- Vercel initially rejected the candidate because its branch lacked public Preview configuration. Only the four existing public production settings were copied to that Preview branch; production settings were unchanged. Deployment `dpl_5qboPRKH5tofeKZ4N5EC8ZnTx7iH` then passed before merge.
- Render `/health` and Vercel `myhr-source-revision` both returned `db85bed95bcf20180f15aa9e782d44b26ef1c984` during the production checks above. The later theme-preference follow-up is separately identified; those earlier smoke results do not prove its hosted behavior.
- Both markers subsequently returned `c7f529a5e87fae293838c54ce8b6d767eb13b11d` for the completed theme smoke. Later documentation-only revisions require matching marker/CI checks but do not require recreating cleaned business fixtures.
- Independent helper reviewed supplied actual session/invitation/export excerpts, found no concrete blocker, and suggested avoiding an empty RTL split continuation; implemented. It had no filesystem/tools, so this is not an independent test execution or a whole-repository audit.
- No research holdout was inspected, no protocol frozen, no research PR merged, and no scientific experiment or personnel decision was performed.

## Cleanup and remaining acceptance gaps

Run-owned 7 employees and 2 titles were deleted through authorized API/UI flows;
the 3 temporary hierarchy units had already been deleted. A guarded transaction
removed the isolated foreign-tenant fixture, completed jobs, orphan award and
48 run-scoped audit events. A **separate process and database session** then found
zero residue across 14 checked categories. All 60 pre-existing employee rows
matched their precleanup SHA-256 exactly; all 7 reference-counter namespaces
were preserved. Starting-title mapping returned to all-null; original demo title
was retained. Evidence: `cleanup-committed.json`, `cleanup-independent-verification.json`,
`api-cleanup-actions.json`. No real employee record was edited.

The later invitation-only fixture was deleted in a guarded transaction and
verified from another process/session. `invitation-cleanup-independent-proof.json`
records zero fixture invitation/audit residue and unchanged organization profile
count and full-row checksum. Neither the accepted owner-authorized HR invitation
nor any existing user was changed; no new Auth user or email was created.

Four acceptance gaps remain **BLOCKED**, not failed implementation tests:

1. Interactive native desktop acceptance: native pipe unavailable; Qt offscreen captures are the explicitly labelled fallback.
2. Hosted forced worker termination and idle-sleep: no isolated hosted worker available; browser reconnect and local restart tests cannot establish this.
3. Configured platform operator positive path: tenant admin and HR are correctly denied; no operator credential was available and none was manufactured.
4. Fresh hosted signup/email confirmation: local recovery/auth tests and hosted existing-recipient replay/expiry controls pass, but a new recipient's actual confirmation-email flow was not exercised. No new invitation or confirmation email was sent.

Professor delivery: **suitable for a supervised demonstration of the verified workflows**,
with these four gaps disclosed. It is not a fully accepted parity release; do not
create a final `web-v1.0` release tag or claim 100% on this evidence.
