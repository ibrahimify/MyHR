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
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Flowable

from src.core.i18n import t, is_rtl
from src.core.time import utc_now
from src.database.connection import calculate_months_remaining_batch, get_increment_due_employees
from src.database.models import Organization, Employee, OrgUnit, Title, PromotionHistory, Commendation, Sanction, AuditLog
from src.services.reporting_service import ReportFilters, available_report_years, build_yearly_report
from src.services.audit_pdf import fonts, runs, visible_text, visual_line, lines, line_width
from src.services.tenant_scope import tenant_scope

SCOPE_NOTE = ("Headcount and salary reflect current employee records; activity reflects the selected year. "
              "Employee filters do not restrict organization-wide audit totals.")

class ReportError(Exception):
    pass


class RTLText(Flowable):
    """Wrap logical text first, then shape each line for the embedded fonts."""
    def __init__(self, value, style, prepared=None):
        super().__init__()
        self.value, self.style, self.prepared = str(value), style, prepared
        self.keepWithNext = getattr(style, "keepWithNext", False)
        self.spaceBefore = getattr(style, "spaceBefore", 0)
        self.spaceAfter = getattr(style, "spaceAfter", 0)

    def wrap(self, available_width, available_height):
        self.width = available_width
        self.shaped_lines = self.prepared if self.prepared is not None else list(lines(self.value, available_width, self.style.fontSize))
        self.height = len(self.shaped_lines) * self.style.leading
        return self.width, self.height

    def split(self, available_width, available_height):
        self.wrap(available_width, available_height)
        count = int(available_height // self.style.leading)
        if count <= 0:
            return []
        if count >= len(self.shaped_lines):
            return [self]
        return [RTLText(self.value, self.style, self.shaped_lines[:count]),
                RTLText(self.value, self.style, self.shaped_lines[count:])]

    def draw(self):
        self.canv.setFillColor(self.style.textColor)
        for index, line in enumerate(self.shaped_lines):
            x = max(0, self.width - line_width(line, self.style.fontSize))
            y = self.height - (index + 1) * self.style.leading + self.style.leading - self.style.fontSize
            for name, value in runs(line):
                self.canv.setFont(name, self.style.fontSize)
                self.canv.drawString(x, y, value)
                from reportlab.pdfbase.pdfmetrics import stringWidth
                x += stringWidth(value, name, self.style.fontSize)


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
        eligible = [e for e in active if races.get(e.id, {}).get("has_next_level") and races[e.id].get("eligible")]
        increment_due = get_increment_due_employees(session)
        previous_start = datetime(now.year - 1, 1, 1)
        # Match the desktop's previous YTD cutoff (exclusive midnight), while
        # clamping Feb 29 so the dashboard is also available on leap day.
        previous_end = _anniversary(datetime(now.year, now.month, now.day), now.year - 1)
        def period_count(model, date_column, lower, upper, inclusive=False):
            query = session.query(model).filter(model.organization_id == organization_id,
                date_column >= lower)
            return query.filter(date_column <= upper if inclusive else date_column < upper).count()
        comparisons = {
            "employees": _comparison(
                sum(start <= e.created_at <= now for e in employees if e.created_at),
                sum(previous_start <= e.created_at < previous_end for e in employees if e.created_at)),
            "commendations": _comparison(awards, period_count(Commendation, Commendation.issued_at, previous_start, previous_end)),
            "sanctions": _comparison(
                period_count(Sanction, Sanction.issued_at, start, now, inclusive=True),
                period_count(Sanction, Sanction.issued_at, previous_start, previous_end)),
        }
        pipeline = {"eligible_now": len(eligible), "due_three": 0, "due_six": 0}
        for employee in active:
            race = races.get(employee.id, {})
            remaining = race.get("months_remaining")
            if not race.get("has_next_level") or remaining is None:
                continue
            if 1 <= remaining <= 3:
                pipeline["due_three"] += 1
            elif 4 <= remaining <= 6:
                pipeline["due_six"] += 1
        increment_queue = {"due_now": len(increment_due), "next_30": 0, "next_60": 0, "next_90": 0}
        due_ids = {employee.id for employee in increment_due}
        for employee in active:
            if employee.id in due_ids or not employee.join_date or (now - employee.join_date).days < 365:
                continue
            anniversary = _anniversary(employee.join_date, now.year)
            if anniversary <= now:
                anniversary = _anniversary(employee.join_date, now.year + 1)
            days_until = (anniversary - now).days
            if 0 < days_until <= 30:
                increment_queue["next_30"] += 1
            elif 30 < days_until <= 60:
                increment_queue["next_60"] += 1
            elif 60 < days_until <= 90:
                increment_queue["next_90"] += 1
        titles_by_id = {title.id: title.name for title in session.query(Title).filter_by(organization_id=organization_id)}
        upcoming = sorted(
            (
                dict(
                    name=e.full_name,
                    current_title=e.title.name if e.title else "-",
                    next_title=titles_by_id.get(races[e.id].get("next_title_id"), "-"),
                    months_remaining=races[e.id]["months_remaining"],
                    eligible=bool(races[e.id].get("eligible", races[e.id]["months_remaining"] == 0)),
                    progress_pct=int(races[e.id].get("progress_pct", 0) or 0),
                )
                for e in active
                if races.get(e.id, {}).get("has_next_level")
                and races[e.id].get("months_remaining") is not None
                and races[e.id]["months_remaining"] <= 12
            ),
            key=lambda row: (0 if row["eligible"] else 1, row["months_remaining"]),
        )[:3]
        departments = Counter(e.org_unit.name if e.org_unit else "Unassigned" for e in active)
        activity = session.query(AuditLog).filter(AuditLog.organization_id == organization_id,
            AuditLog.performed_at <= now).order_by(AuditLog.performed_at.desc(), AuditLog.id.desc()).limit(5).all()
        return {"total_employees": len(employees), "active_employees": len(active), "active_sanctions": len(sanctions),
            "commendations_this_year": awards, "eligible_promotions": len(eligible),
            "increments_due": len(increment_due), "comparative_ytd": comparisons,
            "promotion_pipeline": pipeline, "increment_queue": increment_queue,
            "attention_signals": {"active_sanctions": len(sanctions),
                "sanction_delay_months": sum(s.delay_months for s in sanctions),
                "other_track": sum(e.title is not None and e.title.name == "Other" for e in active)},
            "departments": [{"name": k, "count": v} for k, v in sorted(departments.items())],
            "upcoming": upcoming, "recent_activity": [{"action": a.action, "description": a.description,
                "actor": a.performed_by_name, "date": a.performed_at.isoformat()} for a in activity]}


def _anniversary(value, year):
    try:
        return value.replace(year=year)
    except ValueError:
        return value.replace(year=year, day=28)


def _comparison(current, previous):
    """Keep the desktop zero-baseline convention; never divide by zero."""
    if previous == 0:
        delta = "0%" if current == 0 else f"+{current}"
    else:
        change = (current - previous) / previous * 100
        delta = f"{'+' if change >= 0 else ''}{change:.0f}%"
    return {"current": current, "previous": previous, "delta": delta}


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
    audit = (t("audit_summary"), [t("category"), t("events"), t("most_recent_action")], data["audit_rows"])
    if data["report_type"] == "audit":
        return [audit]
    result = [(t("workforce_highlights"), [t("report_header_metric"), t("report_header_value"), t("report_header_detail")], [[x["label"], x["value"], x["detail"]] for x in data["metrics"]]),
              (t("salary_and_compliance"), [t("report_header_metric"), t("report_header_value"), t("report_header_detail")], [[x["label"], x["value"], x["detail"]] for x in data["salary_summary"]])]
    if data["report_type"] == "full":
        result += [(t("department_breakdown"), [t("department"), t("report_header_employees"), t("active"), t("report_metric_average_salary")], data["department_rows"]),
                   (t("level_breakdown"), [t("level"), t("name"), t("report_header_employees"), t("salary_range")], data["level_rows"]),
                   (t("monthly_activity"), [t("filter_month"), t("promotions"), t("report_metric_increments"), t("report_metric_commendations"), t("report_metric_sanctions")], data["monthly_rows"]), audit]
    return result


def scope_note():
    return t("web_report_scope_note")


def csv_export(data):
    output = StringIO(newline="")
    writer = csv.writer(output)
    def safe(value):
        value = str("" if value is None else value)
        return "'" + value if value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@")) else value
    writer.writerow([safe(data["company"]), data["year"], safe(data["filter_summary"])])
    writer.writerow([scope_note()])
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
        if is_rtl():
            style.alignment = 2

    def paragraph(value, style):
        if is_rtl():
            return RTLText(value, style)
        # Shape literal text before assigning fonts; never interpret user markup.
        # Replace unsupported glyphs both before and after shaping.
        shaped = [visible_text(visual_line(line)) for line in visible_text(value).split("\n")]
        markup = "<br/>".join("".join(
            f'<font name="{name}">{escape(text)}</font>' for name, text in runs(line)
        ) for line in shaped)
        return Paragraph(markup, style)

    story = [paragraph(data["company"], styles["Title"]),
             paragraph(f"{data['year']} {t({'full': 'yearly_workforce_report', 'executive': 'executive_report', 'audit': 'audit_report'}[data['report_type']])}", styles["Heading2"]),
             paragraph(data["filter_summary"], styles["Normal"]),
             paragraph(scope_note(), styles["Normal"]), Spacer(1, 14)]
    if data["report_type"] != "audit":
        story.extend([paragraph(data["executive_summary"], styles["Normal"]), Spacer(1, 12)])
    for title, headers, rows in sections(data):
        heading = paragraph(title, styles["Heading2"])
        heading.keepWithNext = True
        story.append(heading)
        cells = [[paragraph(str("" if value is None else value), styles["BodyText"]) for value in row] for row in [headers, *rows]]
        if is_rtl():
            cells = [list(reversed(row)) for row in cells]
        table = Table(cells, repeatRows=1, hAlign="LEFT", colWidths=[(A4[0] - 76) / len(headers)] * len(headers))
        table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eee9")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), .3, colors.HexColor("#d4dbd5")),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 7)]))
        story.extend([table, Spacer(1, 18)])
    doc.build(story)
    return output.getvalue()
