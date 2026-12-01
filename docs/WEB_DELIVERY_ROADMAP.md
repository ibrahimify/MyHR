# MyHR delivery audit and overnight plan — 2026-12-01

Audited at approximately 00:50 Europe/Budapest. The upcoming deadline is
**09:00 on 2026-12-01**, not the following calendar day's morning.

## Definition of 100% delivery

The handover defines four end products: a public hosted web application with
relevant desktop parity, a downloadable Windows setup.exe, a public MyHR landing
page linking both products, and a separate platform/MASTER administrator panel.
Code alone is insufficient: each needs applicable authorization/isolation tests,
working release artifacts or deployed URLs, exact-commit CI and honest evidence.
Research approval, protocol freezing, holdouts and automatic personnel decisions
are outside this engineering goal and remain prohibited/human gated.

## Audited status

| Work | Evidence/status | Remaining completion gate |
|---|---|---|
| Auth, employees, hierarchy, titles, recognition, progression | Implemented and merged, prior hosted synthetic verification | Final integrated role/browser regression and parity audit |
| Dashboard/reporting | Implemented and merged | Documented desktop timeframe/historical-chart and non-Latin reporting PDF gaps need resolution or an explicit approved scope decision |
| Audit/import completion | PR58 draft, head a30afc740de0e629aacf975ffa427451c5e0e712; all checks passed, Web CI46469282213 | Merged PR58 at329575cd95635405e96273eb8b40f5f9ad555800 after exact green CI; hosted checks and cleanup passed; merged CI46541306516 passed |
| Organization settings/users | Desktop implementation exists; no web route/workspace | Tenant settings, linked Auth profiles, role/active management, last-admin protection, audit, session/job semantics and verification |
| Anomaly review | Desktop is explicitly a synthetic-only demonstration; web navigation disabled | Faithful asynchronous synthetic demo/review workflow, explanations, separate duplicate task, reproducibility, tenant job isolation; no new scientific experiment or personnel automation |
| Platform/MASTER administration | Reserved role in roadmap; no implemented platform workspace found | Explicit platform identity boundary, organization lifecycle and administrator assignment, cross-tenant authorization tests, audit and hosted verification |
| Public application hosting | No checked-in deployment configuration, linked Vercel directory or hosting CLI found | Verify existing account/access, choose compatible backend/job runtime, deploy API and Vercel frontend, configure Auth/CORS/secrets and validate deployed access/restart behavior |
| Landing page | No product landing page found; frontend root is employee directory | Product page, accurate web/installer links, responsive/accessibility checks and deploy |
| Windows installer/download | No packaging spec/installer script or PyInstaller/Inno Setup command found | Reproducible build, bundled resources/models, writable data path, install/launch/upgrade/uninstall smoke, publish tested downloadable artifact; report signing status accurately |
| Final release | Not reached | Integrated parity/security/accessibility pass, documentation, release/tag/artifact links, exact final CI and cleanup evidence |

Connection check during this audit succeeded on both Postgres pooler ports5432
and6543; Auth HTTPS health returned200. This is a read-only connectivity result,
not hosted mutation verification. No fixtures or migration were created here.
No privileged Auth provisioning or hosting access has yet been confirmed.
Issues49/50 remain open despite their corresponding implemented features; audit
their acceptance criteria before closing them rather than assuming either state.

## Overnight execution order

Times are timeboxes and prioritization, not guaranteed completion estimates.
Do not trade away release gates or invent working URLs/artifacts to fit a clock.

1. **Now–01:40:** finish PR58 hosted gate using the prepared bounded driver;
   fix genuine failures, assert run-owned cleanup, update evidence, merge only
   on exact-head green checks, inspect merged CI. Check hosting/Auth access early.
2. **01:40–03:20:** settings and tenant user administration, preserving desktop
   behavior. Reuse verified Auth links; protect the last active administrator.
   If provisioning access is missing, isolate the blocked operation and continue
   independent work; never fabricate invitations or create unusable profiles.
3. **03:20–04:50:** human-review-only anomaly workspace, preserving the existing
   synthetic desktop demo and scientific boundaries. Reuse the durable job
   pattern safely; test job isolation, failure/retry and reproducibility.
4. **04:50–06:15:** platform administration and remaining desktop parity gaps.
   Platform privileges must be server-owned and distinct from tenant admin.
5. **06:15–07:45:** public deployment, landing and Windows packaging, using a
   bounded helper only for a genuinely independent implementation task. Public
   backend runtime must support the verified job execution/recovery semantics.
   No paid infrastructure purchase, fake signing or placeholder download link.
6. **07:45–09:00:** finish whichever release is actually ready, integrated
   verification, strict fixture cleanup, exact PR/merge CI, artifacts/URLs and
   morning report. Record unfinished/blocked items explicitly; do not mark the
   four-product goal complete without its evidence.

If an earlier milestone consumes its timebox, prioritize a verified checkpoint
and adjust later work. Do not scatter unfinished changes across every milestone
to create an appearance of progress. Continue independent authorized work when
one external gate blocks, keeping dependent changes unmerged.

## Token and autonomy policy

- One primary agent. At most one bounded implementation helper when useful,
  plus the requested final read-only reviewer; no recursive delegation.
- Give helpers narrow tasks and the necessary files, not the entire chat.
- Read the resume/evidence once, then inspect targeted source and diffs.
- Focused checks during implementation; applicable full suites once per
  completed milestone, repeating only affected checks after genuine fixes.
- Let tools/CI do the waiting; no model loops or repeated unchanged log dumps.
- Record a compact durable checkpoint after each milestone, preserving work.
- Use a conservative soft planning allowance of approximately25,000 additional
  tokens for the overnight sprint, including delegated work where measurable.
  This is not a guaranteed account-level cap; no numeric budget was supplied by
  the user. Reassess before expanding scope or consuming the reserve. Do not
  spend tokens merely to stay active until09:00.
- Make routine implementation, branch, commit and push decisions autonomously.
  Do not interrupt sleep for ordinary choices; record essential access/human-only
  blockers and continue unblocked work. Never bypass required checks.

The local Windows computer must remain powered, awake, online and the agent
session available. A sleeping/closed/offline host cannot run local engineering
tools. No cloud migration or scheduled execution is implied by this plan.

## Morning report

List completed and remaining acceptance criteria, PR/head/merge/CI identifiers,
actual URLs/artifacts, test counts, hosted fixture cleanup, review limits and
the smallest next action for every blocker. Report an evidence-backed fraction
of completed deliverables if useful; do not invent a project completion percent.
