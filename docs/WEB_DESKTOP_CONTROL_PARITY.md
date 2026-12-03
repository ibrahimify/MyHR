# Web vs Desktop control & permission parity (DESKTOP scope)

Scope: laptop/monitor desktop app (`origin/thesis:src/ui/pages/*.py`) vs the web app
(`frontend/src/app`, `frontend/src/components`, `backend/app/routers`, `src/services`).
Mobile is out of scope. Reports/exports and the tenant-admin-vs-operator 403 boundary are
already verified PASS on live production and are not re-audited here.

## How permissions are modelled on each side

- **Desktop**: role lives on `self.user.role` (`"admin"` | `"hr_officer"`). The sidebar
  (`src/ui/main_window.py`) hides a page only if it is in `ADMIN_ONLY_PAGES = {"settings"}`.
  Individual pages then hide admin-only controls inline (`if self.user.role == "admin"`).
  Enforcement is purely client-side (single-user local SQLite app).
- **Web**: role is resolved server-side from the verified Supabase identity in
  `backend/app/context.py` (`OrganizationContext.role`). Every mutation is gated in the
  FastAPI router or service layer, so the browser UI is a convenience, not the security
  boundary. The frontend derives per-employee capability from the API flag
  `can_edit_admin_fields` rather than trusting a client-held role.

Net effect: the web permission model reproduces the desktop admin/hr_officer split at the
API layer and is **stricter** in a few places (documented below). No web control was found
that is more permissive than its desktop equivalent.

## Per-page comparison

### Dashboard
| Control | Desktop | Web | Verdict |
|---|---|---|---|
| View workforce metrics / analytics | both roles | both roles | MATCH |
| Approve single / all increments | inline on dashboard, both roles | on Promotions page, both roles | MATCH (capability present on both; web relocates the action to Promotions) |
| Add employee / Import shortcuts | navigation buttons | navigation links | MATCH |

GAP: none. The dashboard-vs-promotions placement of the approve action is a UI layout
choice, not a control or permission difference.

### Employees
| Control | Desktop | Web | Verdict |
|---|---|---|---|
| List / view work details | both roles | both roles (`EmployeeWorkDetail`) | MATCH |
| View PII (first/last name shown always; DOB, personal email, phone, address, degree) | admin-only (`if self.user.role == "admin"`) | admin-only (`EmployeeAdminDetail` vs `EmployeeWorkDetail`) | MATCH |
| Edit PII / administrative fields | admin-only | admin-only (service raises 403 for hr_officer) | MATCH |
| Create employee – name + work fields | both roles (AddEmployeeView has no role gate) | both roles | MATCH |
| Create employee – private fields (DOB, personal email, phone, address) | both roles (AddEmployeeView exposes them to hr_officer) | **admin-only** (service blocks hr_officer, 403) | GAP (b) — web is stricter |
| Degree-derived starting title on create | yes | yes | MATCH (already confirmed) |
| Delete employee (typed reference confirmation) | admin-only (service) | admin-only (router + service) | MATCH (already confirmed) |
| Five profile tabs | yes | yes | MATCH (already confirmed) |

GAP (employee create private fields): **(b) intentional web hardening.** On desktop an
hr_officer can type personal email / phone / address / date-of-birth into the add form; on
web the server rejects those four fields from an hr_officer with 403 (`employee_service.create_employee`,
covered by `tests/test_employees.py` private-create 403 case). Loosening this to match
desktop would hand PII-write to hr_officer on a multi-tenant hosted system — a product/
security decision, not a parity bug. Documented, not changed.

### Org hierarchy
| Control | Desktop | Web | Verdict |
|---|---|---|---|
| View tree | both roles | both roles | MATCH |
| Add / edit / delete org unit | both roles (no role gate) | both roles (`org_units` router, not admin-gated) | MATCH |

GAP: none.

### Promotions
| Control | Desktop | Web | Verdict |
|---|---|---|---|
| Review profile / approve promotion / approve increment | both roles | both roles (`progression` router, not admin-gated) | MATCH |
| Edit promotion rule bounds | base_months 1..240, salary increase 0..100% | base_months `ge=1,le=240`, salary `ge=0,le=100` (`progression.py` schema; frontend dialog min=1/max=240, 0..100) | MATCH |

GAP: none. Note: the task brief cited "base_months 1..120"; the desktop reference and web
both use **1..240**, and they agree, so this is a MATCH at the desktop value.

### Commendations
| Control | Desktop | Web | Verdict |
|---|---|---|---|
| Issue single / team commendation | both roles | both roles (`recognition` router) | MATCH |
| 3-per-role cap | enforced | enforced (service + UI `>= 3` skip) | MATCH (already confirmed) |

GAP: none.

### Sanctions
| Control | Desktop | Web | Verdict |
|---|---|---|---|
| Issue sanction | both roles | both roles | MATCH |
| Resolve sanction | both roles | both roles | MATCH |
| Delay months 1..12 | enforced | enforced | MATCH (already confirmed) |

GAP: none.

### Audit log
| Control | Desktop | Web | Verdict |
|---|---|---|---|
| View audit log / filter / export | both roles (sidebar shows `nav_audit` to hr_officer; page has no role gate) | **admin-only** (`audit.py` `admin` dependency, 403 for hr_officer) | GAP (b) — web is stricter |

GAP: **(b) intentional web hardening.** The audit log aggregates every admin/HR action
across the tenant, including references to PII-bearing operations. The web restricts it to
admin (403 for hr_officer, covered by `tests/test_audit.py`). Granting hr_officer audit
access to match desktop would be a security/product decision; documented, not changed.

### Import data
| Control | Desktop | Web | Verdict |
|---|---|---|---|
| Choose file / download template / import | both roles (sidebar shows `nav_import` to hr_officer; page has no role gate) | **admin-only** (`imports.py` uses the `admin` dependency, 403 for hr_officer) | GAP (b) — web is stricter |

GAP: **(b) intentional web hardening.** Bulk import can create/modify employee records
(including PII) at scale and runs as a durable job. The web restricts it to admin. Matching
desktop would require granting hr_officer bulk-write; documented, not changed.

### Settings
| Control | Desktop | Web | Verdict |
|---|---|---|---|
| Settings page visibility | admin-only (`ADMIN_ONLY_PAGES = {"settings"}` hides the nav entry from hr_officer) | nav link shown to all; backend `tenant_admin` + `titles` + `reporting` endpoints are admin-only (403) | GAP (b) — see note |
| Manage job titles / levels (add/edit/delete) | admin-only | admin-only (`titles` router fully `Depends(title_admin)`) | MATCH |
| Manage HR user accounts (add/edit/deactivate/invite) | admin-only | admin-only (`tenant_admin` router, `admin` dependency) | MATCH |
| Change own password / account | all users (desktop password card) | `/account` page for all authenticated users | MATCH |
| View title list (read) | hr_officer can open Settings' title tab on desktop | admin-only on web (whole `titles` router is admin-gated, including GET) | GAP (b) — web is stricter on the read |

GAP (Settings): **(b) intentional + a documented UX rough edge.** The admin-only *mutations*
match. Two divergences: (1) the web `titles` GET is admin-only where desktop lets hr_officer
view the title list read-only; this is web hardening and safe. (2) The web sidebar shows the
Settings / Audit log / Import data nav links to an hr_officer even though those pages' data
calls 403. The page renders the backend error in its alert region rather than hiding the nav
entry the way desktop hides Settings. This is cosmetic (no privilege is granted — the server
still refuses), so it is left as **remaining UX polish**, described exactly below.

## Web-only surfaces (no desktop equivalent)

- **SQLite "Database" tab**: desktop-only (local file maintenance). Correctly absent on web;
  the hosted app uses Supabase Postgres with RLS. (b) by design.
- **Supabase Auth / login / invitations / accept-invitation / platform operator console**:
  web-only identity and multi-tenant onboarding. Desktop is single-user local auth. (b) by design.
- **Anomaly review / synthetic reviews (`/anomaly-review`, `synthetic_reviews` router)**:
  web-only research feature, admin-only on the backend. Out of the desktop parity surface;
  the research PR stays unmerged and its protocol frozen per standing instruction.

## Summary of GAPs and dispositions

| # | Page | GAP | Class | Disposition |
|---|---|---|---|---|
| 1 | Employees | hr_officer may enter PII on create in desktop; web blocks those 4 fields (403) | (b) web stricter | Documented, not changed |
| 2 | Audit log | desktop shows to hr_officer; web admin-only | (b) web stricter | Documented, not changed |
| 3 | Import data | desktop shows to hr_officer; web admin-only | (b) web stricter | Documented, not changed |
| 4 | Settings | web `titles` GET admin-only vs desktop hr_officer read | (b) web stricter | Documented, not changed |
| 5 | Settings nav | web shows Settings/Audit/Import nav links to hr_officer; pages 403 instead of hiding the link | (a) UX only (no privilege leak) | Documented as remaining UX polish |

No GAP was found where the web grants an hr_officer a control that the desktop restricts to
admin. Every desktop admin-only mutation (PII view/edit, employee delete, title management,
HR-user management, audit, imports, reports) is enforced on the web at the API layer and is
covered by existing backend tests with hr_officer → 403 assertions
(`tests/test_employees.py`, `tests/test_audit.py`, `tests/test_titles.py`,
`tests/test_imports.py`, `tests/test_reporting.py`, `tests/test_tenant_admin.py`).

## Remaining work (exact description, not rushed)

- **Item 5 — hide admin-only nav links from hr_officer on web.** The frontend shell
  (`frontend/src/components/app-shell.tsx`) renders a static `navigationGroups` list with no
  role input. To mirror desktop's `ADMIN_ONLY_PAGES`, the shell would need the caller's role
  (e.g. fetch `/api/employees/options` → `can_edit_admin_fields`, or add a dedicated
  `/api/me` returning `role`) and then conditionally render the Settings, Audit log, and
  Import data entries. Scope: one new/role-aware data fetch in the shell, a boolean guard per
  nav item, and a small test. Not done here because it is a cross-cutting frontend change
  that adds a new data dependency to the shell (out of this bounded sweep's low-risk remit),
  and it closes a UX edge only — the backend already denies the actions, so no privilege is
  currently exposed. Theme (light-on-load / dark-during-use) and localization are unaffected
  by this change when implemented.
