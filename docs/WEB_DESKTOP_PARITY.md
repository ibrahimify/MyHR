# Desktop/web release parity checklist — December 2, 2026

This is an engineering checklist, not a declaration of full parity. Historical
checkpoint evidence does not establish current deployed behavior. Source baseline:
desktop `thesis`, verified merged web `6321b7a`; see `WEB_RELEASE_HANDOFF_2026-12-03.md` for the latest follow-up.

Owner scope: desktop/laptop web only; mobile is not an acceptance gate.

| Area | Release implementation / evidence | Remaining gate |
|---|---|---|
| Login | Light on fresh entry, optional theme switch, password visibility, service-failure retry; 3 auth browser tests pass | Final hosted login and visual comparison |
| Dashboard | Timeline, promotion trend, organization distribution; existing browser coverage | Full desktop/chart/period comparison and deployed check |
| Employees | Role-filtered details, work facts, promotion race, capability-aware create/edit, admin private fields; degree-derived starting titles, full-name/work-email search, tenant unit filter and explicit typed-confirmed admin deletion with atomic cleanup/audit | Final hosted role checks; tenants must configure missing degree mappings explicitly |
| Employee profile | Five tabs, weighted performance add/edit, score bands, gauge/rubric/trend, paginated per-employee promotion/award/sanction histories | Final desktop comparison; web trend uses chronological review order on the current page |
| Hierarchy | Tenant-owned hierarchy create/edit/delete with browser coverage | Final desktop control and permission comparison |
| Titles | Shared settings/standalone panel, administrator API, promotion target/duration/shared target increase with tenant graph validation and atomic audit; hosted synthetic contention/cleanup passed; salary percentages capped at 100 and rule duration at 240 months | Exact final CI, Issue #49 acceptance audit and merged verification; ambiguous legacy multi-rule edits fail closed; legacy percentages require explicit correction |
| Commendations | Individual/team issuance and recipient histories | Final integrated role and desktop control comparison |
| Sanctions | Issuance, resolution, employee histories | Final integrated role and desktop control comparison |
| Promotions | Human preview/approval, race arithmetic, rules and complete paginated/searchable history with scoped approver | Final desktop preview/control comparison and deployed check; offset pages can shift during concurrent additions |
| Salary increments | Preview, human approval and batch review | Final permission and desktop control comparison |
| Reports | Settings/standalone shared panel, yearly CSV/PDF, embedded fonts | Final deployed and desktop filter comparison; mixed-direction PDF limits remain |
| Imports/audit | Durable jobs, onboarding/history, recovery controls, audit paging/exports | Hosted interruption recovery inconclusive; idle-sleep recovery unverified |
| Settings/account | Tenant settings, linked users, invitations, current-password change; rules/reports/title panels | Real second-account invitation/email and final role matrix |
| Synthetic review | Shared synthetic development demo; explicit truth/evidence separation | Final deployment/resource behavior; no personnel automation or holdout work |
| Platform | Separate server-owned operator boundary and organization controls | Final real operator/tenant matrix and deployed check |
| Languages/RTL | Explicit web login/navigation, employee/profile/forms, progression, titles, dashboard/charts, settings/account/invitations, recognition, report controls, hierarchy, audit, imports, platform and demo controls | Dynamic server prose/export/error coverage plus full RTL review remain incomplete; do not claim complete parity |
| Installer/landing | Unsigned Windows preview and published download link | Signing is not supplied; final landing/deployment verification |
| Release | Public Render/Vercel preview from `web` | Exact final CI, complete independent diff review, deployed commit verification and acceptance evidence before `web-v1.0` |

The owner confirmed the pictured password was fake; that screenshot is not an
outstanding credential-rotation requirement. No scientific boundary changed.
