# Web localization checkpoint — December 2, 2026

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
