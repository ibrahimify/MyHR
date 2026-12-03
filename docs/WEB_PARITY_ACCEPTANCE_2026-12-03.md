# Desktop/web parity acceptance - 2026-12-03

This is functional acceptance, not a claim of 100% completion. The release candidate
adds identity-bound navigation, invitation confirmation recovery and localized exports.
Public deployment proof and final cleanup are recorded below after release.

## Environments and evidence

- Desktop baseline: sibling `MyHR`, thesis commit `21eed90579a789b61b7c3919d31ced474e35305e`.
- Native automation failed with `Computer Use native pipe is unavailable: failed to connect native pipe: The system cannot find the file specified. (os error 2)` after documented retry/reset.
- Fallback desktop evidence uses the actual thesis Qt widgets, an isolated in-memory database, explicit installed font registration and temporary branding overrides. These are offscreen widget captures, **not interactive native-desktop acceptance**. No real database or stored branding was changed.
- The desktop and local web fixtures use Ada Lovelace, Grace Hopper and Alan Turing with matching work fields. Desktop screenshots: `.scratch/parity-2026-12-03/desktop/` (264 images; 12 size/language/theme combinations, pages, five profile tabs and settings tabs).
- Local browser evidence: `.scratch/parity-2026-12-03/web-local-final/`; 1366x768 and 1920x1080, English/Hungarian/Arabic, light/dark. Named screenshots cover 12 routes and five profile tabs in each combination. The first sweep is retained separately in `web-local/`.
- Public before screenshots: `web-deployed-before/` (8 administrator page captures) and `hr-before-profile-0.png` through `hr-before-profile-4.png`, all under the same evidence root.
- PDF proofs: `report-{en,hu,ar}.pdf`, `audit-{en,hu,ar}.pdf` and rendered PNG pages under the evidence root. Unsupported codepoints are explicitly represented, not silently dropped.
- Live fixture manifest: `.scratch/parity-2026-12-03/live-manifest.json`; it contains IDs and outcomes, no passwords or access tokens. Evidence stays local and is excluded from Git.

## Page/action matrix

`PASS (local)` is not hosted proof. `PASS (live before release)` refers to deployed
`79fcac76b5ab2e7c1e3a714ff27c1dc32608aa50`, not to an undeployed candidate.

| Surface / action | Desktop reference | Expected behavior | Observed result / priority | Evidence / status |
|---|---|---|---|---|
| Login / account | Local desktop auth; web uses hosted identity | Separate admin and HR sessions authenticate | Both real authorized sessions work | Public Playwright login; PASS (live before release) |
| Signup / invitation | Web-only onboarding | Return to invitation, retain secret locally, reject unavailable tokens | Same-tab recovery and safe redirect tested; cross-device requires reopening original link; saved consumed invitation returns 404, so hosted duplicate-versus-expired distinction remains unproven | `welcome-auth.spec.ts` (6 passed); PASS local; hosted lifecycle distinction BLOCKED |
| Role navigation / errors | Desktop settings visibility | Resolve role server-side, hide privileged entries from HR, retry failures | Identity-bound state, obsolete request aborts, no-store response; no role escalation | `workspace-shell.spec.ts`, `test_session.py`; PASS local; final hosted check pending |
| Dashboard | `*-dashboard.png` | Usable metrics, charts and filters in supported layouts | 12 desktop combinations fit; HR endpoint 200 | `desktop-parity.spec.ts`, dashboard browser tests; PASS local/live reads |
| Directory / five profile tabs | `*-employees.png`, `*-profile-{0..4}.png` | Search, paginate, keyboard tabs, persist work details | All five tabs captured on authorized HR synthetic employee; tenant IDs and names preserved | employee browser tests; HR live captures and manifest; PASS |
| Employee creation / degree-derived title | Add employee / profile | HR can create work record; selected degree chooses configured title | Initial unconfigured tenant correctly rejected creation; temporary synthetic L7 title enabled degree-derived creation | Live manifest; PASS (live before release) |
| Work edit / private data / deletion | Profile actions | HR work edits allowed; private writes and deletion denied; admin typed deletion | HR update persisted; private create/update and deletion returned 403 | Live manifest; PASS HR before release; final admin deletion pending |
| Hierarchy / validation | `*-hierarchy.png` | Enforce parent levels; create/edit/delete disposable tree | Missing division returned 422; HR root/division/department create, edit and delete passed | Live manifest; PASS (live before release) |
| Titles / promotion rules | Settings salary/rules tabs | Admin configuration only; valid bounds and stable shared target effects | Admin created disposable L7/L6 rule; HR titles endpoint denied | title/rule backend/browser tests and manifest; PASS |
| Promotions / salary increments | `*-promotions.png` | Preview plus revision-bound explicit approval | HR approved increment and promotion only on synthetic employee; resulting salary 2945.80 EUR persisted | Live manifest; PASS (live before release) |
| Performance | Profile performance tab | Create/correct weighted reviews; no personnel decision automation | HR synthetic score 80 creation passed; existing correction tests pass | employee backend/browser tests; live manifest; PASS |
| Commendations / sanctions | Corresponding desktop pages | Issue, enforce limits, resolve, preserve history | HR synthetic commendation, sanction and resolution passed | recognition tests and manifest; PASS (live before release) |
| Yearly reports / CSV / PDF | Desktop reports settings tab | EN/HU/AR labels, numbers and Arabic layout; retain names, zeros and formula safety | Request-local language, localized preview/download, embedded fonts, RTL table order; rendered proofs inspected | reporting tests and PDF proofs; PASS local; final live exports pending |
| Audit / CSV / PDF | Audit page | Admin only; tenant scope and redaction survive translated exports | EN/HU/AR labels and embedded fonts; stable action codes and snapshots; HR 403 | audit tests and PDF proofs; PASS local/live denial; final live exports pending |
| Imports / result CSV | Import page | Durable row checkpoints, replay safety, recover browser disconnect | Hosted 3-row submissions completed without duplicates; same idempotency key reused same job; second 3-row job completed while viewing browser was offline, then reloaded | `hosted-import-reconnected.png`, manifest; PASS hosted browser reconnect; localized results local |
| Forced worker termination / hosted idle sleep | No equivalent hosted desktop worker | Isolated infrastructure; never restart shared production | Local crash/recovery tests are distinct from hosted evidence. No isolated hosted worker available | `test_import_restart.py`; hosted termination/sleep BLOCKED |
| Settings / users | Desktop settings tabs | Admin settings/users; HR denied; avoid touching real account data | Real HR settings/users 403; admin UI rendered; synthetic title/rule mutations only | settings tests and live screenshots; PASS reads/role boundary |
| Synthetic demonstration / exports | No thesis equivalent | Artificial histories only, admin-only; no holdout/personnel inputs | Admin scenarios 200 and HR 403; export labels/font support tested from a static synthetic result without running an experiment | synthetic tests; live access manifest; final demonstration smoke pending |
| Platform control plane | Web-only | Actual configured operator positive path; tenant accounts denied | Both saved admin and HR return 403; no privilege granted to manufacture success | Live manifest; tenant boundary PASS; operator positive path BLOCKED |
| Public landing / installer | Public distribution | Public welcome and working Windows link | Prior release evidence exists; final exact-revision recheck pending | welcome tests; final proof pending |

## Validation and review

- Desktop regression: `python -m pytest tests -q` - **333 passed**.
- Backend baseline before the final export batch: **207 passed**; focused reporting/audit after final wrapping: **16 passed**. Required exact-head full CI remains the release gate.
- Browser checks: **22 passed** for desktop combinations, shell and reports; **6 authentication checks passed**; live prepared report language/download check passed after correcting its expected abbreviated month.
- Lint, TypeScript and preview configuration guard passed before the final export batch; rerun results belong to the final candidate CI.
- Independent helper reviewed supplied actual session/invitation/export excerpts, found no concrete blocker, and suggested avoiding an empty RTL split continuation; implemented. It had no filesystem/tools, so this is not an independent test execution or a whole-repository audit.
- No research holdout was inspected, no protocol frozen, no research PR merged, and no scientific experiment or personnel decision was performed.

## Remaining release gates

1. Exact-head green application CI, reviewed merge, merged CI and matching public frontend/backend revision markers.
2. Repeat changed-role/navigation and translated export checks on that exact public revision.
3. Delete only run-owned fixtures, then verify zero residue from a separate committed database session; preserve pre-existing 60 employees, synthetic demo title and all counters.
4. Native interactive desktop automation, hosted worker termination/idle-sleep, configured operator positive path and full hosted invitation expiry/replay lifecycle remain explicit limitations until evidence exists.

Professor delivery: **not a fully accepted parity release yet**. A supervised desktop/web
demonstration can use the verified workflows, but the remaining gates must be disclosed.
