"""Tenant-scoped dashboard and reuse of the desktop yearly report DTO."""
from dataclasses import asdict
from collections import Counter
from datetime import datetime
from io import BytesIO, StringIO
import csv
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from src.core.time import utc_now
from src.database.connection import calculate_months_remaining_batch, get_increment_due_employees
from src.database.models import Organization, Employee, OrgUnit, Title, PromotionHistory, Commendation, Sanction, AuditLog
from src.services.reporting_service import ReportFilters, available_report_years, build_yearly_report
from src.services.audit_pdf import fonts, runs, visible_text, visual_line
from src.services.tenant_scope import tenant_scope

SCOPE_NOTE = ("Headcount and salary reflect current employee records; activity reflects the selected year. "
              "Employee filters do not restrict organization-wide audit totals.")

class ReportError(Exception):
    pass


def dashboard(session, organization_id):
    with tenant_scope(session, organization_id):
        employees = session.query(Employee).filter_by(organization_id=organization_id).all()
        active = [e for e in employees if e.status == "active"]
        races = calculate_months_remaining_batch(active, session)
        sanctions = session.query(Sanction).filter_by(organization_id=organization_id, is_resolved=False).all()
        now = utc_now()
        start = datetime(now.year, 1, 1)
        awards = session.query(Commendation).filter(Commendation.organization_id == organization_id,
            Commendation.issued_at >= start, Commendation.issued_at <= now).count()
        eligible = [e for e in active if races.get(e.id, {}).get("eligible")]
        upcoming = sorted((dict(name=e.full_name, current_title=e.title.name if e.title else "-",
            months_remaining=races[e.id]["months_remaining"]) for e in active
            if races.get(e.id, {}).get("has_next_level") and races[e.id]["months_remaining"] <= 12),
            key=lambda row: (row["months_remaining"], row["name"]))[:5]
        departments = Counter(e.org_unit.name if e.org_unit else "Unassigned" for e in active)
        activity = session.query(AuditLog).filter(AuditLog.organization_id == organization_id,
            AuditLog.performed_at <= now).order_by(AuditLog.performed_at.desc(), AuditLog.id.desc()).limit(5).all()
        return {"total_employees": len(employees), "active_employees": len(active), "active_sanctions": len(sanctions),
            "commendations_this_year": awards, "eligible_promotions": len(eligible),
            "increments_due": len(get_increment_due_employees(session)),
            "departments": [{"name": k, "count": v} for k, v in sorted(departments.items())],
            "upcoming": upcoming, "recent_activity": [{"action": a.action, "description": a.description,
                "actor": a.performed_by_name, "date": a.performed_at.isoformat()} for a in activity]}


def report_options(session, organization_id):
    with tenant_scope(session, organization_id):
        return {"years": available_report_years(session),
            "units": [{"id": x.id, "name": x.name} for x in session.query(OrgUnit).filter_by(organization_id=organization_id).order_by(OrgUnit.name)],
            "titles": [{"id": x.id, "name": x.name} for x in session.query(Title).filter_by(organization_id=organization_id).order_by(Title.name)]}


def report(session, organization_id, year, report_type, org_unit_id=None, title_id=None, status=None):
    if not 1900 <= year <= 9998 or report_type not in ("full", "executive", "audit") or status not in (None, "active", "inactive"):
        raise ReportError("Invalid report filters.")
    with tenant_scope(session, organization_id):
        org = session.query(Organization).filter_by(id=organization_id).first()
        if org is None:
            raise ReportError("Organization is unavailable.")
        for model, value in ((OrgUnit, org_unit_id), (Title, title_id)):
            if value is not None and session.query(model.id).filter_by(id=value, organization_id=organization_id).first() is None:
                raise ReportError("The selected filter is not available in this organization.")
        result = build_yearly_report(year, ReportFilters(report_type, org_unit_id, title_id, status),
                                     session=session, organization_name=org.name)
        return asdict(result)


def sections(data):
    if data["report_type"] == "audit":
        return [("Audit summary", ["Category", "Events", "Most recent action"], data["audit_rows"])]
    result = [("Workforce highlights", ["Metric", "Value", "Detail"], [[x["label"], x["value"], x["detail"]] for x in data["metrics"]]),
              ("Salary and compliance", ["Metric", "Value", "Detail"], [[x["label"], x["value"], x["detail"]] for x in data["salary_summary"]])]
    if data["report_type"] == "full":
        result += [("Department breakdown", ["Department", "Employees", "Active", "Average salary"], data["department_rows"]),
                   ("Level breakdown", ["Level", "Name", "Employees", "Salary range"], data["level_rows"]),
                   ("Monthly activity", ["Month", "Promotions", "Increments", "Commendations", "Sanctions"], data["monthly_rows"]),
                   ("Audit summary", ["Category", "Events", "Most recent action"], data["audit_rows"])]
    return result


def csv_export(data):
    output = StringIO(newline="")
    writer = csv.writer(output)
    def safe(value):
        value = str(value or "")
        return "'" + value if value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@")) else value
    writer.writerow([safe(data["company"]), data["year"], safe(data["filter_summary"])])
    writer.writerow([SCOPE_NOTE])
    for title, headers, rows in sections(data):
        writer.writerow([]); writer.writerow([safe(title)]); writer.writerow(headers)
        writer.writerows([[safe(value) for value in row] for row in rows])
    return ("\ufeff" + output.getvalue()).encode("utf-8")


def pdf_export(data):
    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=A4, leftMargin=38, rightMargin=38, topMargin=42, bottomMargin=40)
    styles = getSampleStyleSheet()
    fonts()
    for style in styles.byName.values():
        style.fontName = "AuditLatin"
        style.wordWrap = "CJK"

    def paragraph(value, style):
        # Shape literal text before assigning fonts; never interpret user markup.
        # Replace unsupported glyphs both before and after shaping.
        shaped = [visible_text(visual_line(line)) for line in visible_text(value).split("\n")]
        markup = "<br/>".join("".join(
            f'<font name="{name}">{escape(text)}</font>' for name, text in runs(line)
        ) for line in shaped)
        return Paragraph(markup, style)

    story = [paragraph(data["company"], styles["Title"]),
             paragraph(f"{data['year']} {data['report_type'].title()} report", styles["Heading2"]),
             paragraph(data["filter_summary"], styles["Normal"]),
             paragraph(SCOPE_NOTE, styles["Normal"]), Spacer(1, 14)]
    if data["report_type"] != "audit":
        story.extend([paragraph(data["executive_summary"], styles["Normal"]), Spacer(1, 12)])
    for title, headers, rows in sections(data):
        heading = paragraph(title, styles["Heading2"])
        heading.keepWithNext = True
        story.append(heading)
        cells = [[paragraph(str(value or ""), styles["BodyText"]) for value in row] for row in [headers, *rows]]
        table = Table(cells, repeatRows=1, hAlign="LEFT", colWidths=[(A4[0] - 76) / len(headers)] * len(headers))
        table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eee9")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), .3, colors.HexColor("#d4dbd5")),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 7)]))
        story.extend([table, Spacer(1, 18)])
    doc.build(story)
    return output.getvalue()
