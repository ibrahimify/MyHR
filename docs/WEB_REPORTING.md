# Web dashboard and reporting

The dashboard exposes tenant-scoped workforce, promotion, increment and recent
activity summaries to authorized administrators and HR officers. Administrators
can preview full, executive and audit yearly reports, filter by unit, title and
employee status, and download PDF or CSV. PDF/CSV exports record an audit event;
CSV cells are protected against spreadsheet formula interpretation. The shared
desktop report builder accepts an optional scoped session, preserving its
desktop defaults. A second application-level tenant boundary supplements RLS.

Headcount and salary describe current employee records; activity is for the
selected year. Employee filters do not restrict organization-wide audit totals.
The web dashboard is a concise overview and does not yet reproduce all desktop
dashboard timeframe and historical charts. PDF uses ReportLab's standard fonts;
coverage of non-Latin employee and organization names is not assured. The
report is a live snapshot, so a download can differ from an earlier preview.

Validation includes backend tenant/permission/export tests without RLS,
browser preview/download and mobile/denial checks, desktop regression, and
authenticated hosted checks with temporary own-tenant and foreign-tenant
fixtures and cleanup. The independent reviewer could only examine a behavioral
summary, not repository files; this is a limitation of the review environment.
