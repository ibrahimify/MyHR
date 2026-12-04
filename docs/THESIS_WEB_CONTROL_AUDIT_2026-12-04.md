# Thesis and web control audit — 2026-12-04

This is a bounded source/control audit, not a claim that every control was
interactively exercised. Desktop reference: `thesis` revision
`21eed90579a789b61b7c3919d31ced474e35305e`, `src/ui/main_window.py` and all nine
business pages under `src/ui/pages/`. Web references: `frontend/src/app/`,
profile components, `backend/app/routers/` and shared `src/services/`.
Final release validation and exact application revision belong in the acceptance
matrix; this audit was conducted while the follow-up was being implemented.

`PASS` means a corresponding control/capability was found in the inspected
source. It is not a substitute for its regression or live test. `DIFF` means a
material difference remains or needs an explicit disposition. `OUT OF SCOPE`
is an exclusion, not a passed test. `BLOCKED` means required evidence is absent.

| Surface | Desktop control inventory and web finding | Disposition |
| --- | --- | --- |
| Dashboard | Workforce metrics, organization distribution levels, promotion trend periods, workforce timeline/metric selection, due increments, employee/import shortcuts and recent activity. Follow-up adds the missing distribution/promotion-line presentation and shortcut/alert hierarchy; timeline retains exact accessible values. Native pills and browser selects differ. | PASS capability; DIFF native control appearance |
| Directory and forms | Search/filter/pagination, create, degree-derived title, work edit, manager-cycle protection, salary guidance, administrator private fields and typed employee deletion have web counterparts. | PASS capability |
| Employee profile | Five tabs, latest score gauge, rubric radar, review trend/history/edit, promotion progression and milestones, awards and sanctions have counterparts. Follow-up adds authoritative race dates/progress/milestones, a score/maximum gauge with native band colors, and the five-axis radar including weighted total. Missing rubric dimensions use the overall percentage with an explicit caption, matching the desktop fallback without misrepresenting recorded measurements. | PASS capability; DIFF embedded web detail versus full desktop page |
| Performance trend | Desktop `_trend_card` selects every review with a nonempty `review_period` and sorts chronologically. `_trend_period_label` is a label formatter, **not a period-filter control**. Web previously plotted only the current history page. Follow-up adds a separate tenant-scoped all-period trend and annual `FY` labels; editable history remains paginated. Native 50–100% plotting is retained with a translated warning that values below 50% are drawn at the lower edge; raw values and tooltips/history remain exact. | PASS after focused regression; no invented period filter |
| Hierarchy | Desktop has an expandable node-link canvas, division filter/search, unit/employee selection and inspector, employee/report navigation, CRUD, zoom/fit/focus/reset and snapshot export. Web follow-up has diagram/list/reporting views, division/search controls, person/unit inspectors and navigation, zoom/fit/focus/reset, selected-node collapse/expand and SVG export. | PASS source counterparts; DIFF native control mechanics and export format; populated visual review and 129-unit focused controls passed |
| Promotions | Promotion, increment, rules and combined-history views; search, current-evidence single approval, batch increment review, policy bounds and explicit approval are present. Dashboard increment action is relocated to progression. | PASS capability; DIFF action placement |
| Commendations | Single/team issue, employee selection, category impact, three-per-role cap, searchable/paginated history are present. | PASS capability |
| Sanctions | Issue, type/delay preview, active/history lists and resolution are present. | PASS capability |
| Audit | Filtering, event inspection, before/after evidence and CSV/PDF export exist. Web exports all matching events. Web restricts access to administrator whereas desktop exposes the audit page to HR. | PASS administrator capability; DIFF intentional hosted role hardening |
| Imports | CSV/XLSX upload/template/preview/validation, managers and hierarchy, optional recognition/performance history are supported. Web commits durable row checkpoints and exposes job results/retry history. Web administrator restriction is stricter than desktop HR access. | PASS administrator capability; DIFF hosted role/transaction model |
| Settings | Branding, title/salary/increment policy, progression rules, reports and user management have counterparts. Hosted identity management differs from local credential management. SQLite backup/raw export/local health tools are not appropriate hosted PostgreSQL controls. | PASS business settings; OUT OF SCOPE local SQLite maintenance |
| Localization/theme | EN/HU/AR and light/dark controls exist. Prior 12-combination screenshot/export evidence and persisted browser preference are separately recorded. Matching translations and layout do not imply identical Qt/browser rendering. | PASS supported capability; final changed surfaces require fresh captures |
| Native desktop acceptance | Offscreen actual Qt widgets were captured. The fresh native helper retry again returned missing-pipe OS error 2 before listing a window. Automated native input remains unavailable. The owner subsequently completed read-only dashboard, Peter Ahmed profile/performance, hierarchy selection and language/theme checks without errors. | PASS owner-reported manual scope; automation unavailable |
| Hosted worker interruption | Browser reconnect and local restart evidence do not establish hosted worker termination/recovery. Requires isolated hosted evidence. | PASS provider-restart recovery: 2/200 checkpoint to200/200, unique references and one completion audit; idle shutdown/cold-start and independent staging deletion also passed |
| Operator and fresh signup/email | Owner narrowed this release to administrator/HR and excluded operator/onboarding acceptance. Previous denial/replay evidence remains historical. | OUT OF SCOPE, not passed |
| Media/release | Genuine browser recording scripts use disposable loopback services and an owned SQLite fixture. Existing desktop work data can be read-only copied with source hash protection, no source users/passwords, and omitted private/contact fields. Video must be recorded last and verified to exactly 30 seconds; media alone proves no hosted/native gate. | Final30s recording and README complete; final CI/deployment tracked in PR80; isolated staging deleted and independently verified |

## Explicit differences requiring disclosure

The interfaces are separate Qt and browser implementations. Identical pixels,
native window chrome and widget mechanics are not established. Hosted tenant
permissions remain enforced server-side. Do not loosen private writes, audit or
bulk import merely to reproduce the desktop's client-side visibility.

Hierarchy canvas fit/focus/SVG export, division filtering, unit employee
drill-down and reporting-line/profile navigation now have source counterparts;
focused hierarchy/profile tests and populated visual review are recorded below. Selected-node
collapse/expand is implemented through browser buttons rather than the native
node interaction. SVG export is a different format from a native canvas image.
A diagram screenshot or zoom test alone does not establish that entire set, and
fit behavior needs a large-tree check rather than only the small local seed.

The acceptance score, if reported, must use an explicit checklist denominator.
Excluded operator/signup work must not inflate passes; native and hosted recovery
evidence limits must remain visible. No scientific experiment, holdout or automated
personnel decision is part of this engineering audit.

## Focused follow-up evidence

- Backend all-period trend: **2 passed**, including more than 25 periods,
  chronological normalization, minimal response fields, HR read and tenant denial.
- Performance browser checks: **3 passed** in 41.8 seconds: weighted review
  creation/correction, all-period chart across paginated history, five-axis
  fallback geometry and all four desktop gauge color bands.
- Final hierarchy/profile browser checks: **5 passed** in 42.3 seconds,
  including a 129-unit fit/collapse/no-match case, unit CRUD, selected-person
  manager/direct-report navigation and authoritative profile milestones.
- Targeted lint and TypeScript checks passed. The desktop message export was
  regenerated and its catalog guard passed.
- Two representative populated configurations are sealed locally in
  `.scratch/parity-2026-12-04/web-populated-review/manifest.json`: **24 images**,
  no document-width overflow, JavaScript page errors or API mutation requests.
  The original desktop database hash remained unchanged. This is a local
  read-only-copy browser check, not hosted or native interaction evidence.

The two earlier interrupted capture folders are explicitly diagnostic. One
exposed an unbounded 128-unit dashboard list and an unconditional promotion card
above nonpersonal profile tabs; another exposed a stale unit inspector in person
reporting view. Those concrete findings were corrected before the representative
capture above. They must not be presented as the final matrix.

## Closeout follow-up

Candidate CI 47404441937 passed 333 desktop, 226 backend, 100 browser and eight
authentication tests. The final reviewer directly inspected all twelve populated
dashboard viewport configurations in the 252-capture `web-populated/` matrix;
all passed. See the [visual review](WEB_POPULATED_VISUAL_REVIEW_2026-12-04.md)
and [release record](WEB_RELEASE_READINESS_2026-12-04.md) for precise environments,
manual desktop acceptance, isolated hosted recovery and final media/deployment.
The earlier pending dispositions describe audit-time status, superseded only by
explicit follow-up evidence. No universal pixel or feature identity is claimed.
