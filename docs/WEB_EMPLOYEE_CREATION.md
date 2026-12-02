# Degree-derived employee creation

Standard `POST /api/employees` follows the desktop starting-title policy within
the authenticated tenant. The highest persistent title ID requiring the selected
degree wins. Without such a match, BSc falls back to exact `L7`, MSc to `L6` and
PhD to `L5`. Other always uses exact `Other`. Updating an old title does not
change this precedence. No title from another tenant can supply a fallback.

`title_id` is optional on creation: omission or null derives the current title.
A supplied tenant-owned title must match the current mapping; a stale selection
returns 422 rather than silently assigning another title. The organization lock
serializes mapping validation with title configuration changes. Missing mapping
returns a configuration error before employee, audit or reference-counter writes.
Salary and relationship validation still apply.

`GET /api/employees/options` adds `starting_title_ids`, mapping BSc, MSc, PhD and
Other to a title ID or null. The create form shows the derived title read-only,
updates it when degree changes, explains the fallback policy and disables saving
when configuration is missing. This requires the updated backend during rollout;
an older options response cannot silently enable an arbitrary create assignment.
Existing employee edits retain their explicit administrator title control.

Historical imports retain their explicit assignment path. Onboarding imports
without an explicit title reuse the same pure selector. No public request field
can switch standard creation into the trusted internal import behavior.
The disposable local demo configures BSc on newly created DEMO-L1 only; reseeding
preserves existing tenant title settings. No hosted tenant configuration changed.

Focused backend validation passed 86 employee/import/local-demo tests, including
newest-ID precedence, all degree fallbacks, foreign/missing configuration,
zero-write rejection, edit/import preservation and seed preservation. Browser
verification exercises actual API title creation, degree switching, missing PhD
configuration, employee creation and deletion of all synthetic fixtures.
An initial browser test used an exact label that omitted the required-field
asterisk; its lookup was corrected and cleanup now reserves its own time budget.
Independent static actual-diff review found no known concrete blocker.

The final continuation also adds public revision evidence: `/health` includes
`revision` only when Render provides a valid 40-character hexadecimal commit ID;
Vercel builds expose the equivalently validated commit in the
`myhr-source-revision` meta tag. Six health tests passed, including rejection of
invalid values. These markers identify deployed source, not database migration
state or end-to-end feature acceptance.

The provider variable names were checked against the official
[Render environment reference](https://render.com/docs/environment-variables)
and [Vercel system-variable reference](https://vercel.com/docs/environment-variables/system-environment-variables).
If system variables are disabled or unavailable, the marker is omitted rather
than invented; deployment verification must then use provider evidence.
