# Title promotion-track configuration

The desktop level editor configures a promotion target, duration and the target
title's salary increase. The web title editor now exposes these controls, and
the title detail shows the configured tracks. Saving configuration does not
approve a promotion, change an employee's salary or advance a personnel record.

Title create/update accepts an optional nested `promotion_track` object with
`target_title_id`, `base_months` (1–240) and `target_salary_increase_pct` (0–100).
Omitting the object preserves existing tracks. An object with a null target
removes the single outgoing rule. Outer null is rejected. Existing clients can
still create terminal titles without a track. The UI sends the object only after
a track control changes, and freezes form fields during save.

Responses add `promotion_tracks` with rule ID, target ID, duration, active flag
and target increase. More than one existing outgoing rule is preserved; explicit
track edits are rejected until the ambiguous configuration is resolved. No rule
is silently selected or discarded. Setting a target enables that track.

All title mutations require an administrator and acquire the existing tenant
organization lock before reading or changing configuration. Active tenant graph
validation rejects missing/foreign references, the fallback Other title, self
transitions, multiple sources sharing a target, multiple active outgoing rules
and cycles. For equal currencies, the source salary maximum must stay below the
target maximum, matching desktop validation. Different currencies follow the
desktop behavior without inventing an exchange rate. Updating a title also
validates its existing active incoming/outgoing salary relationships.

The target increase is stored on the target title and applies to all promotions
into it. The atomic title audit includes track snapshots and the shared target
effect before/after, with tenant-filtered affected source IDs. Failed validation
or audit persistence rolls back the title, rule and target increase together.
No schema migration or permission-policy change is required.

Validation: all 157 backend tests and the 25 focused title API tests passed.
Lint, production build and catalog verification passed. Six existing hierarchy/title
browser workflows passed; the new track create/remove workflow and both audit
checks passed after correcting a test selector for the nested select label.
The independent reviewer inspected the actual delta and found no confirmed
blocker. This was static automated review, not human linguistic certification.

A bounded hosted PostgreSQL check used a real authorized JWT against the release
TestClient. Two concurrent synthetic source updates competed for one synthetic
target: one succeeded and one was rejected. Foreign target access was denied;
the winning target-effect audit and explicit track removal were verified.
Independent cleanup queries returned zero run-owned titles, rules, audits and
organization. No employee data or reference counters changed. This does not
establish that the public Render deployment contains these unmerged endpoints.
