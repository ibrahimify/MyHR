# Populated desktop/web visual review — 4 December 2026

Status: populated visual review and all twelve dashboard viewport configurations passed; corrected welcome-auth suite 8/8 passed locally.

The reviewed dashboard data, chart meanings and principal employee/hierarchy controls are equivalent within the scope below. The applications are not pixel-identical. This review does not certify every repository feature, native interaction, hosted deployment or universal 100% completion.

## Evidence and scope

The desktop reference is thesis commit `21eed90579a789b61b7c3919d31ced474e35305e`. Actual offscreen Qt screenshots are in the local-only `.scratch/parity-2026-12-04/desktop-populated-reviewer` directory. They are rendered desktop evidence, not proof of interactive Windows automation.

The sealed web representative set is `.scratch/parity-2026-12-04/web-populated-review/manifest.json`: 24 captures covering English/light/1366×768 and Arabic/dark/1920×1080. Its application-source fingerprint is `905abdf996c4dfd50dbbdeebf84e0f7f948762bc5458cbf4c944f006f25defbe`. Development indicators were hidden and transitions disabled for settled screenshots. These private local evidence paths are not published repository artifacts.

The owner-authorized copied desktop work-data snapshot contains 307 employees, 128 organization units and six performance records. The source was opened read-only; private/contact fields and source users were excluded; attribution uses a disposable local actor. The representative manifest records an unchanged source, zero employee mutation requests, no page errors and no viewport overflow. This is local loopback evidence, not hosted or production validation.

The reviewer inspected actual images rather than relying solely on layout assertions. Representative web inspection covered dashboard viewport/full content, Peter Ahmed (employee 34) personal/performance views, hierarchy fit and selected reporting inspector. All twelve desktop dashboard combinations were inspected. The reviewer implemented part of the dashboard correction and independently reviewed the other agents' employee/hierarchy changes; this is a bounded team review, not an external certification.

## Matched populated results

| Item | Desktop and web result |
| --- | --- |
| Workforce | 307 employees; 111 eligible for promotion |
| Current YTD | 25 commendations; 24 active sanctions; 254 salary increments due |
| YTD comparison | +307 new employees; +111 eligible; commendations −70%; issued sanctions −38% |
| Promotion pipeline | 111 eligible; 8 within 1–3 months; 17 within 4–6 months |
| Division distribution | 112, 31, 27, 26, 23, 21, 13, 11, 10, 8, 7, 7, 6 |
| Peter 34 promotion race | L4 → L3; 23% progress; 17 elapsed / 46 remaining months; 2025-07-01 → 2030-10-01 |
| Peter 34 performance | 82.2/100 latest; five radar axes; four dated trend periods: 66.2 → 79.2 → 87.8 → 82.2 |

The desktop rounds the gauge centre to 82/100; the web retains the exact 82.2/100 and its percentage. Five history rows include one blank-period record, correctly excluded from the dated trend. The five radar axes include the weighted total. Trend scaling follows the desktop's 50–100 range, with explicit clipping information and exact history values available.

## Controls and source review

The dashboard defaults to YTD and all indexed series. Each series uses its own peak for indexing; the raw table retains exact counts and zero values. Distribution and promotion charts precede the timeline, and all thirteen populated distribution bars fit the reviewed 1366×768 viewport. Priority counts derive from shared server calculations rather than invented increments.

The employee view includes promotion race/sub-races, performance history and charts, deep links, and guarded CSV export. Race content is confined to the personal tab. CSV export is administrator-only, audited, formula-neutralized, tenant-scoped and marked private/no-store. Performance trend responses validate employee tenancy and expose restricted fields.

The hierarchy provides unit/reporting modes, visible search/filter controls, zoom, fit, focus, collapse/expand, diagram export and profile navigation. The selected reporting inspector shows the selected employee, manager and direct reports, with no stale unit-edit controls. Manager/report selection can clear filters to reveal the selected person. Empty-search results are distinct from an actually empty structure. Cycle guards and the reduced minimum zoom support the populated graph; fit is an overview, with zoom/focus needed to read individual labels.

Optional username aliases still authenticate through Supabase with the supplied password; they do not bypass authentication or grant a role. Organization-person responses are tenant-filtered and sanitize invalid cross-tenant references. Existing HR-account deactivation matches the desktop's soft-deactivation behavior; physical identity deletion is not required for parity.

## Implemented presentation differences

Qt uses full-page employee panels; the web retains its responsive directory/detail layout and facts grid. The web performance view places its trend below the radar/gauge rather than forcing three charts across the narrower detail column. Browser SVG charts and exact-data tables replace Qt painting. Some filters use selects instead of desktop pills. Native window chrome is outside the comparison. Arabic is readable and right-to-left, while font rendering differs between Qt and the browser.

These differences prevent an honest claim of identical UI pixels. They do not change the matched metric definitions or the reviewed principal actions.

## Twelve-configuration populated dashboard sweep

The final reviewer directly opened all twelve populated dashboard viewport images
from `.scratch/parity-2026-12-04/web-populated/manifest.json` (252 sealed captures;
application fingerprint `905abdf996c4dfd50dbbdeebf84e0f7f948762bc5458cbf4c944f006f25defbe`).
This is the 307-employee fixture, distinct from the earlier three-employee
`dashboard/` layout captures and the 24 representative `web-populated-review/` images.
No recapture or application change was needed.

| Viewport | English light/dark | Hungarian light/dark | Arabic light/dark |
| --- | --- | --- | --- |
| 1366x768 | PASS / PASS | PASS / PASS | PASS / PASS |
| 1920x1080 | PASS / PASS | PASS / PASS | PASS / PASS |

Every image shows the matched 307/111/25/24 workforce cards, 254 increment notice,
all thirteen division bars and a populated promotion line. At 1920x1080 the
viewport also shows the timeline and 111/8/17 promotion pipeline. Longer Hungarian
labels wrap without collisions; Arabic mirrors the sidebar, panels and bar
direction while preserving readable data labels. Light/dark controls, user card
and language selector remain separate, with no observed overlap or horizontal
clipping. Lower content at 1366x768 requires normal vertical scrolling; full-page
captures and representative review cover that content. Names in the source work
data remain in their original language, as disclosed by the localized interface.

The earlier small-fixture inspection examined five representative images; it
must not be treated as direct inspection of all twelve. The final populated
review above inspected every individual configuration and supersedes that scope.

## Corrected welcome-auth suite

The eight-test welcome-auth Playwright suite
(`frontend/playwright.welcome-auth.config.ts`) was run locally and all eight
passed (48.3s): desktop admin and hr_officer username sign-in still require
hosted password verification; signup confirmation does not send its secret to
the auth service; invitation language switching preserves credentials and account
mode; login language switches live, survives reload and supports Arabic
direction; the public page stays public while the workspace redirects to sign-in;
the login screen opens in light mode even with a stored dark workspace theme; and
sign-in errors allow retry and distinguish an unavailable service from invalid
credentials. These are the two previously CI-failing auth checks (mock
`error_code` and scoped `.form-alert`) now proven green locally; the final
required CI run remains the authoritative record at its exact revision.

## Validation boundaries

During dashboard implementation this reviewer executed 14 focused backend checks, 23 frontend dashboard checks and three subsequent focused default-selection checks; TypeScript, lint and whitespace checks passed at those stages. Later combined suite and capture results belong to the release acceptance record and should be read there at their exact revision.

No hosted worker interruption, invitation delivery, production privilege change or native interaction is proved by this review. A passing capture matrix also does not prove every modal, role combination or mutation. Remaining external access limitations and release qualification are tracked in the release-readiness document.
