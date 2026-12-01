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
The workforce timeline follows the desktop's week, four-week, rolling-year and
year-to-date buckets. It shows currently active employees whose join dates fall
before each bucket end, plus recorded promotion and increment events. The
headcount series is not a reconstruction of past employment status, and deleted
or currently inactive employees are absent, matching the desktop calculation.
The current bucket can include future-dated records through its end, as on
desktop. Large-tenant memory and query performance have not been benchmarked.
Other desktop dashboard timeframe controls and charts are not yet reproduced.
The report is a live snapshot, so a download can differ from an earlier preview.

Focused local timeline tests verify period boundaries, both authorized roles,
and foreign-tenant history exclusion without relying on RLS; browser checks
cover selection, exact-value tables and mobile layout. Desktop and mobile
synthetic screenshots were inspected. Authenticated hosted verification covered
all four periods and foreign-tenant exclusion; unauthenticated access was denied.
Independent post-cleanup counts were zero for all run-owned audit entries,
history, employees, titles, foreign user and organization. Full exact-head CI
remains pending for this checkpoint.

## PDF character coverage

The web report PDF embeds the same Noto Sans, Amiri and Noto Sans CJK fonts as
the audit export, shapes Arabic, and displays unsupported characters and
invisible controls as explicit `[U+XXXX]` markers. User-supplied values are
escaped before ReportLab markup is constructed; CSV retains its existing text
and spreadsheet-formula protections. The desktop report renderer is unchanged.
The renderer shapes each complete explicit line before ReportLab wraps it, so
complex mixed-direction text spanning wrapped lines has not been verified for
typographic fidelity. Glyph coverage is limited to the bundled fonts, and PDF
text extraction can differ from logical reading order for shaped Arabic.

Focused local verification: four backend reporting tests passed, including
synthetic Latin, Arabic and CJK text, embedded font checks, literal HTML-like
text, an unsupported emoji marker, tenant isolation and export audit entries.
The synthetic checks are not a hosted or assistive-technology validation.
An additional two-page synthetic PDF with a long, wrapped Arabic/Latin/CJK
line and literal markup was rendered to images. Visual inspection of page one
confirmed that those scripts and literal tags appeared; correct mixed-direction
ordering across wrapped lines remains unverified. The temporary sample contained
no real or hosted data and was removed after inspection.

Authenticated hosted verification on 2026-12-01 used a unique temporary copy
of the reporting fixture, synthetic Arabic/CJK title labels, and an owned
loopback server with background dispatch disabled. Sign-in, filtered report,
foreign filter rejection, CSV/PDF tenant isolation, PDF character extraction,
and unauthenticated denial passed. Fixture business/history/organization rows
were checked for zero residue; deletion of the run's export audit entries was
committed, though no separate post-delete audit count was recorded. The unique
temporary PDF, manifest, and scripts were removed and the owned server stopped.
This verifies hosted Auth and database integration with a loopback server, not a
public deployment or complex mixed-direction typography.

Validation includes backend tenant/permission/export tests without RLS,
browser preview/download and mobile/denial checks, desktop regression, and
authenticated hosted checks with temporary own-tenant and foreign-tenant
fixtures and cleanup. The independent reviewer could only examine a behavioral
summary, not repository files; this is a limitation of the review environment.
