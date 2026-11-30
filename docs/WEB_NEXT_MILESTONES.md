# Next MyHR Web session

Recommended setup: use the same repository and local tool environment, the
current capable coding model, and **high reasoning effort** for the authorization,
schema and recovery work. This is a workflow recommendation, not a claim that
any particular model is available in the account. Official OpenAI guidance
recommends medium/high for diagnosis and code reasoning; reserve xhigh/max for
demonstrated quality gains: [reasoning settings](https://developers.openai.com/api/docs/guides/deployment-checklist).
Allow normal branch/commit/push operations and the already authorized hosted
synthetic verification. Use one final read-only reviewer per milestone, with
actual diff access if available. Do not start parallel implementation agents.

Paste the following prompt into a new chat:

---

Continue MyHR Web autonomously through the next two major milestones:
(1) organization settings and tenant user administration, and
(2) a human-review-only anomaly workspace using the verified background-job pattern.

Start by reading AGENTS.md, docs/WEB_PORT_HANDOVER.md,
docs/WEB_HOSTED_VERIFICATION.md, docs/WEB_AUDIT.md, docs/WEB_IMPORTS.md,
docs/WEB_PROGRESSION.md and docs/WEB_REPORTING.md. Inspect branch/worktree,
open PRs, issues and CI. Preserve all existing work and confirm audit PR #56
and the import PR identified in the handover are merged and their exact merge
commits passed CI. Reporting PR #55 merge
fd163a3409c45911c711fb2f151fb9454cc5c619 remains the historical reporting checkpoint.
Hosted schema head should be a27c0b96d431; confirm it without exposing secrets.
Use separate feature branches and PRs targeting web.

Milestone 1 — organization settings and tenant user administration:
- Study desktop settings/user management and schema before extracting behavior.
  Preserve the desktop's local configuration/password/backup behavior.
- Build tenant-scoped administrator APIs and web workflows for appropriate
  organization settings, user/profile list and active/role management. Keep
  platform superadmin/MASTER functions separate. Validate the real Supabase Auth
  boundary: do not create password-only profiles that cannot sign in, accept
  client-supplied roles/tenant claims, ship desktop seed passwords, or expose
  Auth service credentials. Reuse existing linking where suitable.
- Protect the last active organization administrator, reject cross-tenant
  targets/relationships independently of RLS, and audit atomic mutations with
  sensitive fields redacted. Define deactivation/session/job behavior explicitly.
- If Auth account provisioning needs essential access absent from the ignored
  configuration, finish independently testable work and ask only for that access;
  do not invent an invitation/provisioning result.

Milestone 2 — human-review-only anomaly workspace:
- Study desktop anomaly behavior and distinguish progression anomaly review from
  duplicate-record detection. Reuse the established service and approved model
  behavior rather than silently changing hypotheses, endpoints or evaluation.
- Use bounded tenant-scoped asynchronous jobs with IDs, polling, progress,
  reproducible configuration, retry/failure semantics and explicit authorization.
  Generalize the import runner only where safe; keep import/personnel mutation
  jobs and read-only scoring results clearly separated.
- Scores and explanations are advisory and may only support human review.
  Never connect them to promotions, sanctions, salary changes, hiring/firing or
  any automatic personnel decision. Never claim human expert review or supervisor
  endorsement. Do not generate, inspect, score or unlock research holdouts.
- Use synthetic data only for verification. If scientific literature informs
  a change, apply the repository researcher skill and update all required
  citation/provenance/evidence records; keep scientific decisions human-gated.

For each milestone, fix genuine failures, run focused checks and the applicable
full backend/desktop/browser/frontend suites once; repeat only affected checks
after fixes. Exercise real authenticated hosted access with bounded synthetic
own/foreign-tenant fixtures. Remove only the run-owned fixtures/audits/jobs;
verify zero residue and preserve shared reference counters. Record any gap in
the signed-in role/account matrix or deployed-host verification.

Use one final read-only reviewer per milestone and state whether it inspected
the actual diff. Update handover/evidence with exact revisions, behavior,
limitations and cleanup. Commit/push without secrets or temporary artifacts.
Inspect CI on the exact final feature commit and merge only when required checks
pass, then inspect merged-web CI. Leave research draft PRs and permanent
master/thesis/research branches untouched; no force-push/reset/git-clean.

Known remaining gaps: the first web importer is CSV with existing relationship
IDs, not desktop XLSX/named hierarchy/custom ID/historical-import parity; raw
interrupted uploads have no cancellation/retention workflow. Current background
jobs need explicit Resume after a process restart or saturated executor, rather
than assuming an external production worker. Audit exports cap at 2,000 rows;
PDF non-Latin font coverage and large-tenant query performance remain limited.
Treat these as explicit backlog items, and fix a concrete blocker encountered
in scope rather than claiming complete desktop parity.

After both milestones, continue to the next unblocked major milestone only if
time/context permit. Public deployment, landing page, Windows packaging and
platform administration remain broader deliverables. Finish with completed and
remaining work, exact PR/commit/CI status, validation, review limits, cleanup,
and an updated detailed prompt for the following two milestones.

Continue autonomously within this scope. Routine engineering decisions and
normal pushes are authorized. Use ignored .scratch/LOCAL_AUTH_HANDOVER.md and
local encrypted sign-in configuration where available; never print or commit
credentials. Ask only for essential access or a genuinely human-only decision.

---
