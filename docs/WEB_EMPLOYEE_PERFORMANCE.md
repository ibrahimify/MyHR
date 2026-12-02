# Employee performance review parity — December 2, 2026

The release branch adds per-employee performance history and add/edit workflows.
It reuses the desktop 40/30/20/10 goal, competency, conduct and teamwork rubric
and score-band calculation. Overall-only historical reviews remain supported;
partial legacy rubrics remain readable. Inputs require either all four dimensions
or none, finite bounded scores, a nonempty period and one of the five desktop
review types. The server computes weighted scores. Reviews are evidence for
human decisions and never approve promotions or other personnel actions.

GET history is paginated, with stable date/ID ordering and at most 100 records
per response. POST and PUT resolve the organization and evaluator from verified
server context, reject foreign employee/review IDs and inactive or foreign
evaluators, and commit explicitly tenant-owned records and audit snapshots
together. Both administrator and HR officer evaluators match desktop behavior.
An employee row lock serializes duplicate type/period checks in PostgreSQL for
this API. There is no new database uniqueness constraint: independent desktop
or import writers must follow a compatible convention to provide that guarantee
across different writer paths. No schema migration was needed.
Corrections preserve the original evaluator, matching desktop behavior; the
audit identifies the correcting user. A regression uses a different HR officer
to verify that distinction.

Verification at this checkpoint:

- Full backend: 141 passed, with two upstream/existing deprecation warnings.
- Full browser suite: 47 passed in 2.7 minutes, including real-API weighted
  creation, duplicate rejection, correction and employee switching.
- Frontend production build and initial lint passed.
- A local release TestClient used a real verified Supabase JWT and hosted
  PostgreSQL: create/correct, two simultaneous submissions (201 and 409), foreign
  employee denial, restricted-role RLS across commit, and both audited mutations
  passed. Independently queried cleanup counts were zero for all run-owned
  employees, titles, users, organization, reviews and audit entries. Shared
  reference counters were unchanged. This was not a public-deployment test.
- The independent helper lacked filesystem tools. It reviewed the supplied
  backend code excerpt and found no blocker; it did not inspect the complete
  release diff, rerun checks or review the frontend implementation.

Follow-up added the existing desktop score-band helper and all five profile tabs,
including paginated promotion/commendation/sanction histories. Each new read
checks tenant and employee ownership; relationship loading also applies tenant
criteria. Foreign title references become unavailable titles rather than leaking
foreign names. The commendation junction already has a composite primary key.
Personal fields render only when present in the existing administrator response.
Tabs support arrows/Home/End and reset on employee changes. History errors offer
retry and review save errors preserve input. A screenshot inspection exposed and
fixed overly broad contact CSS that squeezed the promotion facts and table.

After those changes, 29 employee API tests, nine affected browser workflows and
lint passed. The browser check includes dark theme and a 390px mobile viewport;
light/dark/mobile captures remain ignored test artifacts. The three auth/login
browser tests also passed. Hosted verification was repeated with synthetic
promotions, commendations and sanctions: all three own-employee histories,
unauthenticated denial, foreign-employee denial and zero-residue cleanup passed.
The helper reviewed the supplied history code excerpt
and found no blocker; full diff and frontend review remain unfulfilled. Desktop
and exact PR CI are still gates. English/Hungarian/Arabic
web localization, full page-by-page visual comparison and final deployed
verification remain incomplete. No release-complete claim or `web-v1.0` tag is
justified by this checkpoint.

Performance visuals now show the latest score gauge, the recorded four-dimension
rubric, and the chronological normalized trend for the current page (up to 25
reviews). Missing rubric data is explicitly unavailable. Exact values remain in
the history/evidence tables; no score is treated as an error probability. Lint,
production build and the affected real-API browser test passed. The browser test
asserts chart semantics, dark/mobile containment and bounded chart sizing. The
final light capture was visually inspected after rerunning the browser server
without a concurrent production build; concurrent Next build/dev use produced
inconsistent development CSS artifacts and will be avoided for visual checks.

The later independent actual-diff review is recorded in
`WEB_RELEASE_REVIEW_2026-12-02.md`. Its pending-save/editor-switch finding was
fixed and re-reviewed, with a delayed-PUT regression passing. Earlier excerpt-only
review limitations above describe that earlier checkpoint, not the later review.
# Structured history localization — December 2 continuation

Employee history responses retain `heading`/`detail` and add typed structured
fields for title transitions, promotion basis/duration, award reference/category/
credit and sanction type/reference/delay/resolution. They use the existing
tenant-filtered queries and relationship scope; no new query or database change
is needed. Browser rendering translates registered labels/templates, retaining
employee notes, title names and references verbatim. Missing structured fields
fall back to the original composed descriptions for older deployed backends.
All 29 employee API tests passed, including foreign-title redaction and the new
structured response assertions. The expanded language browser test passed in
Hungarian/Arabic with unchanged references/notes and mobile overflow checks.
