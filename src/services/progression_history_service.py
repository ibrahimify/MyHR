"""Complete, tenant-scoped paging over promotion and increment events."""
from sqlalchemy import and_, func, literal, or_, select, union_all

from src.database.models import Employee, PromotionHistory, SalaryIncrementHistory, SystemUser, Title


def progression_history(session, organization_id, page=1, page_size=25, search=None):
    # Core columns keep explicit tenant joins intact when called inside the
    # legacy ORM tenant_scope listener (including aliased title joins).
    employee, approver = Employee.__table__.c, SystemUser.__table__.c
    branches = []
    for model, kind, occurred in (
        (PromotionHistory.__table__, "promotion", PromotionHistory.__table__.c.promoted_at),
        (SalaryIncrementHistory.__table__, "increment", SalaryIncrementHistory.__table__.c.applied_at),
    ):
        source, target = Title.__table__.alias(), Title.__table__.alias()
        columns = model.c
        promotion = kind == "promotion"
        statement = select(
            columns.id.label("id"), literal(kind).label("kind"), occurred.label("occurred_at"),
            employee.id.label("employee_id"), employee.employee_id.label("employee_ref"),
            (employee.first_name + " " + employee.last_name).label("name"),
            (source.c.name if promotion else literal(None)).label("from_title"),
            (target.c.name if promotion else literal(None)).label("to_title"),
            (columns.basis if promotion else literal(None)).label("basis"),
            (literal(None) if promotion else columns.salary_before).label("salary_before"),
            (literal(None) if promotion else columns.salary_after).label("salary_after"),
            approver.full_name.label("approved_by"), columns.notes.label("notes"),
        ).select_from(model).join(Employee.__table__, and_(
            employee.id == columns.employee_id, employee.organization_id == organization_id,
        )).outerjoin(SystemUser.__table__, and_(
            approver.id == columns.approved_by_id, approver.organization_id == organization_id,
        )).where(columns.organization_id == organization_id)
        if promotion:
            statement = statement.outerjoin(source, and_(
                source.c.id == columns.from_title_id, source.c.organization_id == organization_id,
            )).outerjoin(target, and_(
                target.c.id == columns.to_title_id, target.c.organization_id == organization_id,
            ))
        branches.append(statement)
    events = union_all(*branches).subquery()
    statement = select(events)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        statement = statement.where(or_(*(
            events.c[field].ilike(pattern)
            for field in ("name", "employee_ref", "from_title", "to_title", "approved_by", "notes")
        )))
    total = session.scalar(select(func.count()).select_from(statement.subquery()))
    rows = session.execute(statement.order_by(
        events.c.occurred_at.desc(), events.c.kind.asc(), events.c.id.desc(),
    ).offset((page - 1) * page_size).limit(page_size)).mappings()
    items = []
    for row in rows:
        item = dict(row)
        item["detail"] = (
            f"{item['from_title']} to {item['to_title']}"
            if item["kind"] == "promotion" and item["from_title"] and item["to_title"]
            else "Unavailable title" if item["kind"] == "promotion"
            else f"{item['salary_before']} to {item['salary_after']}"
        )
        items.append(item)
    return {"items": items, "total": total, "page": page, "page_size": page_size}
