"""Read-only, explicitly tenant-scoped audit inspection and safe exports."""
import csv
import json
import re
from datetime import datetime, timedelta
from io import StringIO

from sqlalchemy import String, cast, or_

from src.core.time import utc_now
from src.database.models import AuditLog

CATEGORIES = {
    "employee": ("employee",), "promotion": ("promotion", "promotion_rule"),
    "commendation": ("commendation",), "sanction": ("sanction",),
    "import": ("import",), "settings": ("settings",),
    "hierarchy": ("org_unit",), "salary": ("salary", "salary_increment"),
}
SECRET = re.compile(r"password|passwd|secret|token|credential|authorization|cookie|api.?key", re.I)


def snapshot(value):
    if not value:
        return None
    try:
        data = json.loads(value)
        if not isinstance(data, (dict, list)):
            return "[Legacy snapshot withheld]"
        def clean(item, depth=0):
            if depth > 20:
                return "[Depth limit]"
            if isinstance(item, dict):
                return {k: "[Redacted]" if SECRET.search(k) else clean(v, depth + 1) for k, v in item.items()}
            if isinstance(item, list):
                return [clean(v, depth + 1) for v in item]
            return item
        return clean(data)
    except (ValueError, TypeError, RecursionError):
        return "[Legacy snapshot withheld]"


def category(action):
    root = (action or "").split(".")[0].lower()
    return next((key for key, roots in CATEGORIES.items() if root in roots), "other")


def serialize(row, detail=False):
    # Use actor snapshots, never lazy-load a potentially foreign profile/target.
    result = dict(id=row.id, timestamp=row.performed_at.isoformat() if row.performed_at else None,
                  actor=row.performed_by_username or row.performed_by_name or "System",
                  actor_name=row.performed_by_name, action=row.action, category=category(row.action),
                  target_table=row.target_table, target_id=row.target_id,
                  description=row.description or "")
    if detail:
        result.update(before=snapshot(row.before_value), after=snapshot(row.after_value))
    return result


def query_events(session, organization_id, search="", category=None, actor=None, target=None,
                 date_range="all", start=None, end=None):
    now = utc_now()
    query = session.query(AuditLog).filter(AuditLog.organization_id == organization_id, AuditLog.performed_at <= now)
    if search.strip():
        pattern = "%" + search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        query = query.filter(or_(*(column.ilike(pattern, escape="\\") for column in (
            AuditLog.action, AuditLog.description, AuditLog.target_table, cast(AuditLog.target_id, String),
            AuditLog.performed_by_username, AuditLog.performed_by_name))))
    if category:
        expressions = {key: or_(*(AuditLog.action.like(root.replace("_", "\\_") + ".%", escape="\\") for root in roots))
                       for key, roots in CATEGORIES.items()}
        query = query.filter(~or_(*expressions.values()) if category == "other" else expressions[category])
    if actor:
        query = query.filter(AuditLog.performed_by_username == actor)
    if target:
        query = query.filter(AuditLog.target_table == target)
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    ranges = {"today": midnight, "last_7": midnight - timedelta(days=6),
              "last_30": midnight - timedelta(days=29), "this_year": datetime(now.year, 1, 1)}
    if date_range in ranges:
        query = query.filter(AuditLog.performed_at >= ranges[date_range])
    if start:
        query = query.filter(AuditLog.performed_at >= datetime.combine(start, datetime.min.time()))
    if end:
        query = query.filter(AuditLog.performed_at < datetime.combine(end, datetime.min.time()) + timedelta(days=1))
    return query.order_by(AuditLog.performed_at.desc(), AuditLog.id.desc())


def export_csv(rows):
    stream = StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["Timestamp", "User", "Action Code", "Target", "Details", "Category", "Before", "After"])
    def safe(value):
        text = str(value or "")
        return "'" + text if text.startswith(("\t", "\r", "\n")) or text.lstrip().startswith(("=", "+", "-", "@")) else text
    for row in rows:
        item = serialize(row, True)
        writer.writerow([safe(item["timestamp"]), safe(item["actor"]), safe(item["action"]),
                         safe(f'{item["target_table"] or ""} #{item["target_id"] or ""}'),
                         safe(item["description"]), item["category"],
                         safe(json.dumps(item["before"], ensure_ascii=False)), safe(json.dumps(item["after"], ensure_ascii=False))])
    return ("\ufeff" + stream.getvalue()).encode("utf-8")


def export_pdf(rows):
    from io import BytesIO
    from xml.sax.saxutils import escape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    stream = BytesIO()
    styles = getSampleStyleSheet()
    story = [Paragraph("MyHR audit log", styles["Title"])]
    for row in rows:
        item = serialize(row, True)
        story.append(Paragraph(escape(f'{item["timestamp"]} | {item["actor"]} | {item["action"]}'), styles["Heading3"]))
        for label, value in (("Target", f'{item["target_table"]} #{item["target_id"]}'), ("Details", item["description"]),
                             ("Before", json.dumps(item["before"], ensure_ascii=False)), ("After", json.dumps(item["after"], ensure_ascii=False))):
            story.append(Paragraph(escape(f"{label}: {value}"), styles["BodyText"]))
        story.append(Spacer(1, 12))
    if not rows:
        story.append(Paragraph("No matching events.", styles["BodyText"]))
    SimpleDocTemplate(stream).build(story)
    return stream.getvalue()
