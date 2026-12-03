"""Read-only, explicitly tenant-scoped audit inspection and safe exports."""
import csv
import json
import re
from datetime import datetime, timedelta
from io import BytesIO, TextIOWrapper

from sqlalchemy import String, cast, or_, func, case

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
        query = query.filter(actor_expression() == actor)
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


def actor_expression():
    return func.coalesce(func.nullif(AuditLog.performed_by_username, ""), func.nullif(AuditLog.performed_by_name, ""), "System")


def metadata(session, organization_id):
    now = utc_now(); midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    scope = (AuditLog.organization_id == organization_id, AuditLog.performed_at <= now)
    counts = session.query(func.count(AuditLog.id),
        func.sum(case((AuditLog.performed_at >= midnight, 1), else_=0)),
        func.sum(case((AuditLog.performed_at >= midnight-timedelta(days=6), 1), else_=0))).filter(*scope).one()
    # Reuse the same bound expression: PostgreSQL treats different bind slots in
    # SELECT/GROUP BY as distinct expressions even when their values are equal.
    actor = actor_expression()
    actors = session.query(actor.label("actor"), func.count(AuditLog.id).label("count")).filter(*scope).group_by(actor).order_by(func.count(AuditLog.id).desc(), actor).all()
    targets = [row[0] for row in session.query(AuditLog.target_table).filter(*scope, AuditLog.target_table.is_not(None), AuditLog.target_table != "").distinct().order_by(AuditLog.target_table)]
    return dict(total=counts[0], today=counts[1] or 0, last_7=counts[2] or 0,
                most_active=actors[0][0] if actors else None, actors=sorted(row[0] for row in actors), targets=targets)


def write_csv(rows, output):
    from src.core.i18n import get_language, t
    stream = TextIOWrapper(output, encoding="utf-8-sig", newline="", write_through=True)
    writer = csv.writer(stream)
    writer.writerow(["Timestamp", "User", "Action Code", "Target", "Details", "Category", "Before", "After"] if get_language() == "en" else
                    [t(key) for key in ("timestamp", "user", "action", "target", "details", "category", "before", "after")])
    def safe(value):
        text = str(value or "")
        return "'" + text if text.startswith(("\t", "\r", "\n")) or text.lstrip().startswith(("=", "+", "-", "@")) else text
    count = 0
    for row in rows:
        count += 1
        item = serialize(row, True)
        writer.writerow([safe(item["timestamp"]), safe(item["actor"]), safe(item["action"]),
                         safe(f'{item["target_table"] or ""} #{item["target_id"] or ""}'),
                         safe(item["description"]), item["category"],
                         safe(json.dumps(item["before"], ensure_ascii=False)), safe(json.dumps(item["after"], ensure_ascii=False))])
    stream.flush(); stream.detach()
    return count


def export_pdf(rows):
    from src.services.audit_pdf import write_pdf
    stream = BytesIO()
    write_pdf(rows, stream, serialize)
    return stream.getvalue()


def export_csv(rows):
    stream = BytesIO(); write_csv(rows, stream)
    return stream.getvalue()
