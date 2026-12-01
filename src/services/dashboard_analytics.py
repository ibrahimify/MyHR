"""Tenant-scoped desktop dashboard trend and organization distribution."""

from collections import Counter
from datetime import date, datetime, time, timedelta

from sqlalchemy.orm import aliased

from src.core.time import utc_now
from src.database.models import Employee, OrgUnit, PromotionHistory, SystemUser, Title
from src.services.tenant_scope import tenant_scope


def promotion_trend(session, organization_id, period, start_date=None, end_date=None):
    now = utc_now()
    today = now.date()
    if period == "custom":
        if not start_date or not end_date or start_date > end_date or (end_date - start_date).days >= 366:
            raise ValueError("Choose a date range of at most 366 days.")
        if start_date.year < 1900 or end_date.year > 9998:
            raise ValueError("Dates must be between 1900 and 9998.")
        start = datetime.combine(start_date, time.min)
        end = datetime.combine(end_date + timedelta(days=1), time.min)
    else:
        if start_date is not None or end_date is not None:
            raise ValueError("Dates are only allowed with a custom period.")
        if period == "week":
            first = today - timedelta(days=6)
        elif period == "month":
            first = today - timedelta(days=29)
        elif period == "year":
            first = date(today.year - 1, today.month, 1)
        elif period == "ytd":
            first = date(today.year, 1, 1)
        else:
            raise ValueError("Invalid period.")
        start = datetime.combine(first, time.min)
        end = now + timedelta(microseconds=1)

    end_day = (end - timedelta(microseconds=1)).date()
    days = (end_day - start.date()).days + 1
    buckets = []
    cursor = start.date()
    if days <= 46:
        step = 3 if days > 14 else 1
        while cursor <= end_day:
            next_day = min(cursor + timedelta(days=step), end_day + timedelta(days=1))
            buckets.append((cursor, next_day))
            cursor = next_day
    else:
        while cursor <= end_day:
            next_month = date(cursor.year + (cursor.month == 12), cursor.month % 12 + 1, 1)
            next_day = min(next_month, end_day + timedelta(days=1))
            buckets.append((cursor, next_day))
            cursor = next_day

    from_title, to_title = aliased(Title), aliased(Title)
    # Explicit predicates cover every joined relationship, including aliases.
    dates = [row[0].date() for row in session.query(PromotionHistory.promoted_at)
        .join(Employee, Employee.id == PromotionHistory.employee_id)
        .join(from_title, from_title.id == PromotionHistory.from_title_id)
        .join(to_title, to_title.id == PromotionHistory.to_title_id)
        .join(SystemUser, SystemUser.id == PromotionHistory.approved_by_id)
        .filter(PromotionHistory.organization_id == organization_id,
            Employee.organization_id == organization_id,
            from_title.organization_id == organization_id,
            to_title.organization_id == organization_id,
            SystemUser.organization_id == organization_id,
            PromotionHistory.promoted_at >= start, PromotionHistory.promoted_at < end)]
    counts = Counter(dates)
    return {"period": period, "start": start.date().isoformat(),
        "end_exclusive": (end_day + timedelta(days=1)).isoformat(),
        "through": end.isoformat(),
        "buckets": [{"start": a.isoformat(), "end_exclusive": b.isoformat(),
            "count": sum(count for day, count in counts.items() if a <= day < b)} for a, b in buckets]}


def organization_distribution(session, organization_id, level):
    if level not in ("division", "department", "unit", "team"):
        raise ValueError("Invalid organization level.")
    with tenant_scope(session, organization_id):
        units = {unit.id: unit for unit in session.query(OrgUnit).filter(OrgUnit.organization_id == organization_id)}
        employee_units = session.query(Employee.org_unit_id).filter(
            Employee.organization_id == organization_id, Employee.status == "active").all()
        counts = Counter()
        for (unit_id,) in employee_units:
            unit = units.get(unit_id)
            fallback = unit.name if unit else "Unassigned"
            seen = set()
            while unit is not None and unit.id not in seen:
                seen.add(unit.id)
                if unit.unit_type == level:
                    fallback = unit.name
                    break
                unit = units.get(unit.parent_id)
            counts["Other track" if fallback == "OTHERS" else fallback] += 1
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0].casefold(), item[0]))
    if level != "division" and len(ranked) > 14:
        ranked = ranked[:13] + [(f"All other {level}s", sum(value for _, value in ranked[13:]))]
    return {"level": level, "items": [{"name": name, "count": count} for name, count in ranked]}
