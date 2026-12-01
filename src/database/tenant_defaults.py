"""Shared, credential-free defaults for a new organization."""
from src.database.models import Title, PromotionRule

OTHER_TITLE_NAME = "Other"


def seed_default_titles_and_rules(session, organization_id):
    # Default salary levels
    defaults = [
        {"name": "L7", "label": "Entry Level",      "degree_requirement": "BSc", "base_salary_min": 2000, "base_salary_max": 2800, "annual_increment_value": 3.0,  "promotion_salary_increase_pct": 15.0},
        {"name": "L6", "label": "Mid Level",        "degree_requirement": "MSc", "base_salary_min": 2800, "base_salary_max": 3500, "annual_increment_value": 3.0,  "promotion_salary_increase_pct": 20.0},
        {"name": "L5", "label": "Senior Level",     "degree_requirement": "PhD", "base_salary_min": 3500, "base_salary_max": 4500, "annual_increment_value": 3.5,  "promotion_salary_increase_pct": 25.0},
        {"name": "L4", "label": "Management Level", "degree_requirement": "any", "base_salary_min": 4500, "base_salary_max": 6000, "annual_increment_value": 4.0,  "promotion_salary_increase_pct": 25.0},
        {"name": "L3", "label": "Director Level",   "degree_requirement": "any", "base_salary_min": 6000, "base_salary_max": 9000, "annual_increment_value": 4.0,  "promotion_salary_increase_pct": 30.0},
        {"name": "L2", "label": "Board Member",     "degree_requirement": "any", "base_salary_min": 9000, "base_salary_max": 13000, "annual_increment_value": 4.0,  "promotion_salary_increase_pct": 30.0},
        {"name": "L1", "label": "CEO / Executive",  "degree_requirement": "any", "base_salary_min": 13000, "base_salary_max": 20000, "annual_increment_value": 4.0,  "promotion_salary_increase_pct": 35.0},
        {"name": OTHER_TITLE_NAME, "label": "Miscellaneous Employees", "degree_requirement": "any", "base_salary_min": 2000, "base_salary_max": 2800, "annual_increment_value": 3.0, "promotion_salary_increase_pct": 0.0},
    ]
    titles = {}
    for d in defaults:
        existing = session.query(Title).filter_by(
            organization_id=organization_id, name=d["name"]
        ).first()
        if not existing:
            obj = Title(organization_id=organization_id, **d)
            session.add(obj)
            session.flush()
            titles[d["name"]] = obj
        else:
            titles[d["name"]] = existing

    # Default promotion rules (base_months = race track duration)
    rules = [
        {"from": "L7", "to": "L6", "base_months": 36},
        {"from": "L6", "to": "L5", "base_months": 48},
        {"from": "L5", "to": "L4", "base_months": 60},
        {"from": "L4", "to": "L3", "base_months": 60},
        {"from": "L3", "to": "L2", "base_months": 72},
        {"from": "L2", "to": "L1", "base_months": 84},
    ]
    for r in rules:
        ft = titles.get(r["from"])
        tt = titles.get(r["to"])
        if ft and tt:
            exists = session.query(PromotionRule).filter_by(
                organization_id=organization_id,
                from_title_id=ft.id,
                to_title_id=tt.id,
            ).first()
            if not exists:
                session.add(PromotionRule(
                    organization_id=organization_id,
                    from_title_id=ft.id,
                    to_title_id=tt.id,
                    base_months=r["base_months"],
                ))
