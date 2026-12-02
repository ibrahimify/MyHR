# Web localization checkpoint — December 2, 2026

Imports, platform administration and the synthetic demo controls/advisories now
have explicit Hungarian/Arabic messages too. Upload bytes, column identifiers,
request keys, job actions, invitation links and raw generated evidence are not
translated or rewritten. Import recovery guidance follows the reported policy,
including disabled or unavailable automatic recovery. The demo retains its
human-review-only and non-holdout scope; its browser check uses mocked data and
does not execute an experiment or holdout.

Six import/platform workflows passed, then three focused checks passed for
platform language/unchanged invitation links/mobile layout, mocked demo truth
separation/language switching and a 180-month track saved through both editors.
Seven progression API tests passed with 240 accepted and 241 rejected, matching
desktop's 1–240-month range throughout the existing rule editor. Independent
actual-diff review found no concrete blocker. Lint, catalog and production build
passed. Arabic platform mobile capture was inspected. Server-composed errors,
report summaries/export language, generated evidence prose, public marketing
copy and complete linguistic/RTL review remain outside this coverage.

The resumed continuation extends explicit localization to dashboard/timeline/
analytics, account/password and invitation screens, organization settings, shared
commendation/sanction workflows and report controls/table headings. Language
switching preserves selected period values, chart/table data, unsaved organization
data, user role values, invitation fields and account mode. Unknown API errors,
tenant names and employee-provided content remain verbatim. The award field uses
the distinct label `Award title` to avoid confusing it with job-title fields.
Report backend summaries, table cell prose and downloaded PDF/CSV are not
localized by these UI changes.

Five auth browser checks and eleven combined dashboard/settings/recognition/
report checks passed during development. Arabic dashboard mobile capture was
inspected: page fits without overflow. Its date labels initially reversed while
the SVG stayed chronological; explicit LTR date-label order now aligns with the
chart, with a matching browser assertion. Final exact-revision validation remains
required; this is not human linguistic review or full application parity.

Employee directory, create/edit form, performance reviews and history controls
now use explicit Hungarian/Arabic messages. Language switches preserve form
values and stored enums. Employee histories additionally expose tenant-scoped
structured fields for promotion basis, title names, award category/credit and
sanction type/delay/status; the UI translates these descriptions and preserves
references, title data and notes. Older servers retain their composed text.
Promotion review, increment review and rule controls are also being localized.
The named-parameter formatter substitutes once, preserving placeholder-like text
inside supplied data. Local validation: 29 employee API tests, four existing
affected browser workflows and two expanded language checks passed. Current
combined progression/title checks, independent delta review and exact final CI
remain required. These changes do not establish full application localization
or human linguistic review.

Visual inspection found that the employee drawer moved left in Arabic while its
fixed action bar stayed right. Logical inline-end anchoring fixes the mismatch;
the language browser check now asserts matching drawer/action-bar bounds. Arabic
mobile employee history and the Hungarian form were visually inspected; further
page/theme/viewport coverage remains necessary.

The release branch has a session language selector for English, Hungarian and
Arabic. Login, workspace navigation and theme controls use explicit translation
calls; stored language selection is optional sessionStorage state. English is
the server-rendered default, selection is restored after hydration, and Arabic
sets the document direction to RTL. Email/password inputs retain LTR direction.
Tenant branding, employee names, database enum values, API fields, audit action
codes and identifiers are not translated or rewritten.

The generated `frontend/src/lib/desktop-messages.json` reuses existing desktop
translations for matching static web labels. Regenerate it with
`python scripts/export_web_desktop_messages.py` and verify reproducibility using
`--check`. Additional web login/navigation text is in `language-provider.tsx`.
The generator is an inventory/export tool; it does not rewrite components or
infer translations for unmatched phrases. There is no DOM mutation translator.

This is partial localization. Page forms, dynamic results, business errors,
reports, platform and scientific demo explanations still need explicit coverage
and translation review; desktop-equivalent language/RTL support is not complete.
The non-English selector explicitly discloses that some content remains English.
Final layout checks must include Arabic at desktop/mobile sizes, real account
flows, chart labels and mixed-direction data. This checkpoint does not establish
human linguistic review or full accessibility conformance.

Initial lint/build passed, and four auth/login browser tests passed, including
live switching, reload restoration and Arabic direction. The initial shell run
passed language/RTL/data-preservation checks but exposed an outdated focus-trap
test expectation: the new language selector is now the last drawer control.
The test now checks wrapping from the trigger to that selector and back. All
seven affected shell/language/performance browser checks passed after the update.
The generated catalog also passed its reproducibility check. Full CI on the
final localization commit remains required.

The personal employee profile now translates its static fields, promotion-race
summary, missing-value labels, statuses and tab names; count/identifier templates
use explicit named placeholders. Date and currency display use the selected
locale without changing stored values. Arabic horizontal tab arrows follow RTL
order. Existing desktop translations cover the reused labels; the additional
web phrases remain explicit overrides. Five affected employee/profile/language/
performance browser tests and lint passed. Performance/history contents,
directory/forms and other page results are still incomplete; this is not full
page or application localization.
