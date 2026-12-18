
# MyHR - Employee Management System



A standalone, offline desktop application for managing employee records, organizational hierarchy, promotions, commendations, and sanctions in structured organizations.

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![Qt](https://img.shields.io/badge/PySide6-Qt6-41CD52?logo=qt&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white) <br/>
![Status](https://img.shields.io/badge/Status-Project%20Lab%20Checkpoint-brightgreen)


<p align="center">
  <img src="docs/media/demo.gif" alt="MyHR Demo" width="800"/>
</p>

---

**Supervisor:** Dr. Husam Al-Magsoosi   
**Developer:** Muhammad Ibrahim Shoeb  
**Institution:** Budapest University of Technology and Economics   
**Status:** Preserved Project Lab submission checkpoint.

---

## Repository Branches

This branch preserves the original Project Lab application and demonstration.
Later work is maintained separately so the submitted checkpoint remains
reproducible:

| Branch | Purpose |
|---|---|
| [`master`](https://github.com/ibrahimify/MyHR/tree/master) | Project Lab submission and original demonstration |
| [`thesis`](https://github.com/ibrahimify/MyHR/tree/thesis) | Verified full application with the current product walkthrough |
| [`research`](https://github.com/ibrahimify/MyHR/tree/research) | TDK policy-aware anomaly-detection research and professor demonstration |

The public website is maintained on [`feat/landing-page`](https://github.com/ibrahimify/MyHR/tree/feat/landing-page).

---

## Hosted web platform

MyHR has since been extended with a Next.js/FastAPI web platform that shares the
desktop Python business services and SQLAlchemy models. It is maintained on the
[`web`](https://github.com/ibrahimify/MyHR/tree/web) branch.

- [Website](https://ibrahimify.github.io/MyHR/)
- [Web app](https://project-lw3ef.vercel.app/login)
- [Web welcome](https://project-lw3ef.vercel.app/welcome)
- [Hosted dashboard](https://project-lw3ef.vercel.app/dashboard)
- [Windows installer](https://github.com/ibrahimify/MyHR/releases/download/v1.0.2/MyHR-setup.exe) (unsigned)

Hosted preview data is synthetic. Signing in requires an existing authorized
MyHR account email and password; no credentials are published, and the offline
desktop accounts below do not authenticate to the hosted platform.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.12+ |
| UI Framework | PySide6 6.11.0 (Qt6) |
| Database | SQLite (local, offline -  no networking required) |
| ORM | SQLAlchemy 2.0 |
| Icons | qtawesome 1.4.2 (Font Awesome 5) |
| Spreadsheet Support | openpyxl (XLSX import) |
| Version Control | GitHub |
| UI Reference | Figma MockUI (React + Tailwind, in `MockUI/` folder) |

---

## Getting Started

## 1. Running the MockUI

The MockUI is a React-based interactive prototype of the application interface built with Vite, TypeScript, and Tailwind CSS. It was used as the design reference for the desktop app's UI.

### Prerequisites
- Node.js 16+ and npm/pnpm installed

### Setup & Run

1. Navigate to the MockUI directory:
```bash
cd MockUI
```

2. Install dependencies:
```bash
npm install
# or if using pnpm:
pnpm install
```

3. Start the development server:
```bash
npm run dev
```

4. Open your browser and navigate to `http://localhost:5173` (or the port shown in terminal)

### Build for Production
```bash
npm run build
npm run preview
```

---
## 2. Running the Desktop Application

## Install & Run

```bash
pip install -r requirements.txt
python main.py
```

### Default Credentials

| Role | Username | Password |
|---|---|---|
| Administrator | `admin` | `admin123` |
| HR Officer | `hr_officer` | `hr123` |

---

### Load Demo Data (Optional)

To populate the app with a realistic 300-person company dataset for testing:

```bash
python scripts/seed_demo_company.py
```

> This resets the database and creates employees, departments, promotions, commendations, and sanctions.

## Project Structure

```
MyHR/
|-- main.py                         # Desktop app entry point
|-- requirements.txt                # Python dependencies
|-- README.md                       # Project overview and setup
|-- docs/
|   |-- guides/
|   |   |-- MyHR_User_Guide.docx
|   |   |-- MyHR_Developer_Guide.docx
|   |-- media/
|   |   |-- demo.gif
|   |   |-- screenshots/
|   |-- Presentation/
|   |-- Analysis Module/
|-- scripts/
|   |-- seed_demo_company.py        # Rebuilds the demo company dataset
|   |-- generate_docs.py            # Rebuilds Word documentation
|-- MockUI/                         # React design reference only
|-- src/
|   |-- core/
|   |   |-- i18n.py                 # EN/HU/AR translations and RTL support
|   |   |-- app_settings.py         # Company branding via QSettings
|   |-- database/
|   |   |-- models.py               # SQLAlchemy schema
|   |   |-- connection.py           # DB init, business logic, audit helpers
|   |-- ui/
|       |-- styles.py               # Shared Qt styles
|       |-- login_window.py         # Login and language selector
|       |-- main_window.py          # Sidebar navigation shell
|       |-- assets/
|       |-- pages/
|           |-- dashboard.py
|           |-- employees.py
|           |-- hierarchy.py
|           |-- promotions.py
|           |-- commendations.py
|           |-- sanctions.py
|           |-- audit_log.py
|           |-- import_data.py
|           |-- settings.py
```

---

## Features

### Employee Management
- Add, edit, view, and delete employees with auto-generated unique IDs (EMP-XXXX)
- Degree-based level auto-assignment on hire: BSc → L7, MSc → L6, PhD → L5
- Other/Miscellaneous employee track for non-standard roles (janitors, guards, etc.)
- Employee profile with promotion race status, commendation and sanction history
- Search, filter, and paginated employee list

### Organizational Hierarchy
- Unlimited depth tree: Organization → Division → Department → Unit → Team → Position
- Self-referencing structure with head/in-charge assignment per node
- Inline add, edit, and delete with dependency checks
- Dedicated OTHERS branch for miscellaneous employees

### Promotion Race Engine
- Each level is a race track with a configurable base duration in months
- Employees advance 1 checkpoint per month automatically
- Commendations speed up the race (−1, −3, or −6 months)
- Sanctions delay the race (+1 to +12 months)
- Months remaining calculated live -  never stored in the database
- Clock resets to zero after each promotion
- Sub-race milestones (L7.1, L7.2, etc.) tracked for annual checkpoints
- Promotion levels: L7 → L6 → L5 → L4 → L3 → L2 (Board) → L1 (CEO)

### Commendations
- Three categories: Category 1 (−1 month), Category 2 (−3 months), Category 3 (−6 months)
- Maximum 3 commendations per employee per role -  enforced in backend
- Single employee or bulk team awards
- Team awards skip employees at max limit with warning instead of blocking
- Unique auto-generated IDs: COM-YYYY-MMDD-NNN

### Sanctions
- Disciplinary actions with 1–12 month promotion delay
- Types: verbal warning, written warning, suspension, final warning
- Active/resolved tracking -  only unresolved sanctions affect the promotion race
- Unique auto-generated IDs: SAN-YYYY-MMDD-NNN

### Annual Salary Increment
- Separate from promotion -  every employee's salary increases on their anniversary date
- Dashboard alert banner when employees are due for increment
- Admin reviews and approves individually or in bulk
- Configurable per level: percentage or fixed amount
- Full before/after salary audit trail

### Data Import & Export
- CSV and XLSX bulk import with validation and preview
- Error rows highlighted before import -  only valid rows are written
- Downloadable CSV template with sample data
- Employee data export to CSV
- SQLite database backup to any location

### Audit Log
- Immutable record of every admin and HR action
- Stores username snapshot at time of action -  survives account renames
- Searchable by action, description, user, and category
- Filterable with full-text tooltips for long descriptions

### User Management (Admin Only)
- Create, edit, and deactivate HR Officer accounts
- Each HR account has its own username and password
- Soft delete: deactivated accounts cannot log in but remain in audit history
- Admin can edit their own username and password for handover scenarios
- Audit logs preserve the original username even after account changes

### Settings (Admin Only)
- Company name and subtitle (reflected on login screen and sidebar)
- Salary ranges per level with live currency badge
- Annual increment rules per level (percentage or fixed)
- Promotion track base duration configuration
- Password management
- Database backup and export

### Multi-language Support
- Language selector on login: English, Hungarian, Arabic
- Arabic applies right-to-left layout automatically via Qt
- Per-session language selection -  resets on logout

### Access Control

| Capability | Admin | HR Officer |
|---|:---:|:---:|
| Dashboard | ✓ | ✓ |
| Employee Management | ✓ | ✓ |
| Organization Hierarchy | ✓ | ✓ |
| Promotions | ✓ | ✓ |
| Commendations | ✓ | ✓ |
| Sanctions | ✓ | ✓ |
| Audit Log | ✓ | ✓ |
| Import Data | ✓ | ✓ |
| Settings & Configuration | ✓ | X |
| User Management | ✓ | X |
| Export & Backup | ✓ | X |

---

## Database Schema

| Table | Purpose |
|---|---|
| `system_user` | Admin and HR Officer accounts (employees never log in) |
| `org_unit` | Self-referencing organizational hierarchy |
| `employee` | Core employee records with personal and work-facing data |
| `title` | Salary levels L1–L7 + Other, with ranges and increment config |
| `promotion_rule` | Base months per level transition (configurable) |
| `promotion_history` | Every promotion applied (immutable) |
| `commendation` | Awards with category and month impact |
| `commendation_employee` | Junction -  one commendation to many employees |
| `sanction` | Disciplinary actions with delay months and resolution tracking |
| `salary_increment_history` | Annual increment records with before/after values |
| `audit_log` | Immutable activity trail with username snapshots |

---

## Architecture Decisions

| Decision | Choice | Reason |
|---|---|---|
| Promotion months remaining | Calculated live, never stored | Avoids stale data, fully auditable from raw records |
| Annual salary increment | Manual approval via dashboard | Appropriate for offline app without background services |
| Language preference | Per session, not stored in DB | Minimal overhead for 1–2 concurrent users |
| Employee system access | None -  data subjects only | Per professor requirement |
| Audit log identity | Username snapshot at write time | Survives account renames, ensures accountability |
| HR account deletion | Soft delete (is_active=False) | Preserves audit log references |
| Page data freshness | Recreated per visit | Ensures live data without manual refresh |
| List page performance | Batched race calculation | Same formula, fewer DB queries |

---

## Documentation

The current guide edition is **v1.2.0** for the MyHR **v1.0.2** desktop release. It is maintained on the [`thesis` branch](https://github.com/ibrahimify/MyHR/blob/thesis/docs/guides/README.md).

| Guide | PDF | Word |
|---|---|---|
| User Guide | [Read the User Guide](https://github.com/ibrahimify/MyHR/blob/thesis/docs/guides/v1.2.0/MyHR_User_Guide.pdf) | [Download the Word file](https://github.com/ibrahimify/MyHR/blob/thesis/docs/guides/v1.2.0/MyHR_User_Guide.docx) |
| Developer Guide | [Read the Developer Guide](https://github.com/ibrahimify/MyHR/blob/thesis/docs/guides/v1.2.0/MyHR_Developer_Guide.pdf) | [Download the Word file](https://github.com/ibrahimify/MyHR/blob/thesis/docs/guides/v1.2.0/MyHR_Developer_Guide.docx) |

For UI experiments, run `MockUI/` with `cd MockUI && npm install && npm run dev`. The demo dataset generator is `scripts/seed_demo_company.py`.

---

## Original Thesis Plans (Historical)

- Configurable promotion and allowance policies via dedicated UI editor
- Audit log before/after diff view for change comparison
- Yearly reporting summaries with PDF export
- Improved input validation and error handling
- Email reminders for salary increment due dates
- Dark mode and extended multi-language support
- Desktop app packaging as a standalone installer
- Automated test suite for promotion math, imports, and access control
- Encrypted backups for sensitive HR data
- Formal database migration tooling

---

## Check the Teleprompter
*[Launch Teleprompter](https://raw.githack.com/ibrahimify/MyHR/master/teleprompter.html)*
---

## License

Academic project -  Budapest University of Technology and Economics, 2025–2026.
