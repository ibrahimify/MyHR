"""Tenant-scoped equivalent of the desktop workforce timeline."""

from bisect import bisect_left
from datetime import datetime, timedelta

from src.core.time import utc_now
from src.database.models import Employee, PromotionHistory, SalaryIncrementHistory
from src.services.tenant_scope import tenant_scope


def _next_month(value):
    return datetime(value.year + (value.month == 12), value.month % 12 + 1, 1)


def _buckets(period, now):
    today = datetime(now.year, now.month, now.day)
    if period == "week":
        start = today - timedelta(days=6)
        return [(start + timedelta(days=i), start + timedelta(days=i + 1)) for i in range(7)]
    if period == "month":
        start = today - timedelta(days=27)
        return [(start + timedelta(days=7 * i), start + timedelta(days=7 * (i + 1))) for i in range(4)]
    if period not in ("year", "ytd"):
        raise ValueError("Invalid timeline period")
    first = datetime(now.year, now.month, 1)
    cursor = datetime(now.year, 1, 1) if period == "ytd" else first
    if period == "year":
        for _ in range(11):
            cursor = datetime(cursor.year - (cursor.month == 1), (cursor.month - 2) % 12 + 1, 1)
    result = []
    while cursor <= first:
        end = _next_month(cursor)
        result.append((cursor, end))
        cursor = end
    return result


def dashboard_timeline(session, organization_id, period):
    buckets = _buckets(period, utc_now())
    start, end = buckets[0][0], buckets[-1][1]
    with tenant_scope(session, organization_id):
        joins = [row[0] for row in session.query(Employee.join_date).filter(
            Employee.organization_id == organization_id, Employee.status == "active",
            Employee.join_date.is_not(None), Employee.join_date < end)]
        def dates(model, column):
            return [row[0] for row in session.query(column).join(Employee, model.employee_id == Employee.id).filter(
                model.organization_id == organization_id, Employee.organization_id == organization_id,
                column >= start, column < end)]
        promotions = sorted(dates(PromotionHistory, PromotionHistory.promoted_at))
        increments = sorted(dates(SalaryIncrementHistory, SalaryIncrementHistory.applied_at))
    joins.sort()
    return {"period": period, "buckets": [{
        "start": a.date().isoformat(), "end_exclusive": b.date().isoformat(),
        "headcount": bisect_left(joins, b),
        "promotions": bisect_left(promotions, b) - bisect_left(promotions, a),
        "increments": bisect_left(increments, b) - bisect_left(increments, a),
    } for a, b in buckets]}
