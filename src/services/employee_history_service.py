"""Read-only, paginated employee history with explicit tenant boundaries."""
from sqlalchemy.orm import selectinload
from src.database.models import Commendation, CommendationEmployee, PromotionHistory, Sanction
from src.services.employee_service import get_employee
from src.services.tenant_scope import tenant_scope


def employee_history(session, organization_id, employee_id, kind, page=1, page_size=25):
    with tenant_scope(session, organization_id):
        get_employee(session, organization_id, employee_id)
        model = {"promotions": PromotionHistory, "commendations": Commendation, "sanctions": Sanction}[kind]
        query = session.query(model).filter(model.organization_id == organization_id)
        if kind == "promotions":
            query = query.options(selectinload(PromotionHistory.from_title), selectinload(PromotionHistory.to_title))
        if kind == "commendations":
            query = query.join(CommendationEmployee).filter(CommendationEmployee.employee_id == employee_id)
        else:
            query = query.filter(model.employee_id == employee_id)
        date = model.promoted_at if kind == "promotions" else model.issued_at
        total = query.count()
        rows = query.order_by(date.desc(), model.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
        items = []
        for row in rows:
            fields = {}
            if kind == "promotions":
                fields = dict(from_title_name=row.from_title.name if row.from_title else None,
                              to_title_name=row.to_title.name if row.to_title else None,
                              basis=row.basis, months_taken=row.months_taken)
                heading = f"{row.from_title.name if row.from_title else 'Unavailable title'} → {row.to_title.name if row.to_title else 'Unavailable title'}"
                detail = row.basis.replace("_", " ")
                if row.months_taken is not None:
                    detail += f" · {row.months_taken} months in role"
                notes = row.notes
            elif kind == "commendations":
                fields = dict(title=row.title, reference=row.commendation_ref,
                              category=row.category, months_impact=row.months_impact)
                heading = row.title
                detail = f"{row.commendation_ref} · Category {row.category} · {row.months_impact} months credit"
                notes = row.description
            else:
                fields = dict(sanction_type=row.sanction_type, reference=row.sanction_ref,
                              delay_months=row.delay_months, is_resolved=row.is_resolved)
                heading = row.sanction_type.replace("_", " ")
                detail = f"{row.sanction_ref} · {row.delay_months} months delay · {'Resolved' if row.is_resolved else 'Active'}"
                notes = row.reason
            items.append(dict(id=row.id, occurred_at=getattr(row, date.key), heading=heading, detail=detail, notes=notes, **fields))
        return {"total": total, "items": items}
