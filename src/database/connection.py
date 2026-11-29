"""
Database connection, session management, seeding, and core business logic.

Business logic included here:
- verify_login
- generate_employee_id
- generate_commendation_ref
- generate_sanction_ref
- calculate_promotion_months_remaining (LIVE calculation - never stored)
- get_salary_increment_due_employees
- log_action (audit trail)
"""

import os
import json
import calendar
from collections import defaultdict
from datetime import datetime, date
from hashlib import sha256
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import sessionmaker, Session, joinedload

from src.core.i18n import t
from src.core.time import utc_now
from src.services.promotion_policy import PromotionRaceInput, calculate_promotion_race
from src.database.models import (
    Base, Organization, ReferenceCounter, SystemUser, Title, PromotionRule, Employee, OrgUnit,
    Commendation, CommendationEmployee, Sanction,
    PromotionHistory, SalaryIncrementHistory, PerformanceScore, AuditLog
)

# Database path
_BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
DB_PATH   = os.path.join(_BASE_DIR, "myhr.db")
DB_URL    = f"sqlite:///{os.path.abspath(DB_PATH)}"

engine       = create_engine(DB_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)

OTHER_TITLE_NAME = "Other"
OTHER_ORG_UNIT_NAME = "OTHERS"
DEFAULT_ORGANIZATION_ID = 1
DEFAULT_ORGANIZATION_SLUG = "default"


# Initialization and seed data
def init_db():
    """Create all tables and seed default data on first run."""
    Base.metadata.create_all(engine)
    _migrate_schema()
    with SessionLocal() as session:
        _seed_defaults(session)


def _migrate_schema():
    """Apply small SQLite migrations that create_all cannot add to existing DBs."""
    with engine.begin() as conn:
        conn.exec_driver_sql(
            """
            INSERT OR IGNORE INTO organization (id, name, slug, created_at, updated_at)
            VALUES (1, 'MyHR Demo Organization', 'default', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """
        )
        tenant_tables = (
            "employee", "org_unit", "title", "promotion_rule", "commendation",
            "sanction", "promotion_history", "salary_increment_history",
            "performance_score", "audit_log", "system_user",
        )
        for table_name in tenant_tables:
            table_columns = {
                row[1]
                for row in conn.exec_driver_sql(
                    f"PRAGMA table_info({table_name})"
                ).fetchall()
            }
            if table_columns and "organization_id" not in table_columns:
                conn.exec_driver_sql(
                    f"ALTER TABLE {table_name} "
                    "ADD COLUMN organization_id INTEGER NOT NULL DEFAULT 1"
                )
            if table_columns:
                conn.exec_driver_sql(
                    f"UPDATE {table_name} SET organization_id = 1 "
                    "WHERE organization_id IS NULL"
                )
        columns = {
            row[1]
            for row in conn.exec_driver_sql("PRAGMA table_info(audit_log)").fetchall()
        }
        if "performed_by_username" not in columns:
            conn.exec_driver_sql("ALTER TABLE audit_log ADD COLUMN performed_by_username VARCHAR(100)")
        if "performed_by_name" not in columns:
            conn.exec_driver_sql("ALTER TABLE audit_log ADD COLUMN performed_by_name VARCHAR(255)")
        conn.exec_driver_sql(
            """
            UPDATE audit_log
            SET performed_by_username = (
                SELECT username FROM system_user WHERE system_user.id = audit_log.performed_by_id
            )
            WHERE performed_by_id IS NOT NULL
              AND (performed_by_username IS NULL OR performed_by_username = '')
            """
        )
        perf_columns = {
            row[1]
            for row in conn.exec_driver_sql("PRAGMA table_info(performance_score)").fetchall()
        }
        if perf_columns:
            if "review_type" not in perf_columns:
                conn.exec_driver_sql("ALTER TABLE performance_score ADD COLUMN review_type VARCHAR(50) NOT NULL DEFAULT 'annual'")
            if "review_period" not in perf_columns:
                conn.exec_driver_sql("ALTER TABLE performance_score ADD COLUMN review_period VARCHAR(100)")
            if "goal_score" not in perf_columns:
                conn.exec_driver_sql("ALTER TABLE performance_score ADD COLUMN goal_score FLOAT")
            if "competency_score" not in perf_columns:
                conn.exec_driver_sql("ALTER TABLE performance_score ADD COLUMN competency_score FLOAT")
            if "conduct_score" not in perf_columns:
                conn.exec_driver_sql("ALTER TABLE performance_score ADD COLUMN conduct_score FLOAT")
            if "teamwork_score" not in perf_columns:
                conn.exec_driver_sql("ALTER TABLE performance_score ADD COLUMN teamwork_score FLOAT")
        for statement in [
            "CREATE INDEX IF NOT EXISTS ix_employee_status ON employee(status)",
            "CREATE INDEX IF NOT EXISTS ix_employee_employee_id ON employee(employee_id)",
            "CREATE INDEX IF NOT EXISTS ix_employee_work_email ON employee(work_email)",
            "CREATE INDEX IF NOT EXISTS ix_employee_title_id ON employee(title_id)",
            "CREATE INDEX IF NOT EXISTS ix_employee_org_unit_id ON employee(org_unit_id)",
            "CREATE INDEX IF NOT EXISTS ix_employee_reports_to_id ON employee(reports_to_id)",
            "CREATE INDEX IF NOT EXISTS ix_org_unit_parent_id ON org_unit(parent_id)",
            "CREATE INDEX IF NOT EXISTS ix_org_unit_name ON org_unit(name)",
            "CREATE INDEX IF NOT EXISTS ix_promotion_history_employee_date ON promotion_history(employee_id, promoted_at)",
            "CREATE INDEX IF NOT EXISTS ix_commendation_employee_employee ON commendation_employee(employee_id, commendation_id)",
            "CREATE INDEX IF NOT EXISTS ix_commendation_issued_at ON commendation(issued_at)",
            "CREATE INDEX IF NOT EXISTS ix_sanction_employee_active_date ON sanction(employee_id, is_resolved, issued_at)",
            "CREATE INDEX IF NOT EXISTS ix_salary_increment_employee_date ON salary_increment_history(employee_id, applied_at)",
            "CREATE INDEX IF NOT EXISTS ix_performance_score_employee_date ON performance_score(employee_id, evaluation_date)",
            "CREATE INDEX IF NOT EXISTS ix_audit_log_performed_at ON audit_log(performed_at)",
            *(
                f"CREATE INDEX IF NOT EXISTS ix_{table_name}_organization_id "
                f"ON {table_name}(organization_id)"
                for table_name in tenant_tables
            ),
        ]:
            conn.exec_driver_sql(statement)
        conn.exec_driver_sql(
            """
            UPDATE audit_log
            SET performed_by_name = (
                SELECT full_name FROM system_user WHERE system_user.id = audit_log.performed_by_id
            )
            WHERE performed_by_id IS NOT NULL
              AND (performed_by_name IS NULL OR performed_by_name = '')
            """
        )


def _seed_defaults(session: Session):
    """Seed default admin, HR officer, salary levels, and promotion rules."""

    organization = session.get(Organization, DEFAULT_ORGANIZATION_ID)
    if organization is None:
        organization = Organization(
            id=DEFAULT_ORGANIZATION_ID,
            name="MyHR Demo Organization",
            slug=DEFAULT_ORGANIZATION_SLUG,
        )
        session.add(organization)
        session.flush()

    # Default users
    if not session.query(SystemUser).filter_by(
        organization_id=organization.id, username="admin"
    ).first():
        session.add(SystemUser(
            organization_id=organization.id,
            username="admin",
            password_hash=_hash("admin123"),
            role="admin",
            full_name="System Administrator",
        ))
    if not session.query(SystemUser).filter_by(
        organization_id=organization.id, username="hr_officer"
    ).first():
        session.add(SystemUser(
            organization_id=organization.id,
            username="hr_officer",
            password_hash=_hash("hr123"),
            role="hr_officer",
            full_name="HR Officer",
        ))
    session.flush()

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
            organization_id=organization.id, name=d["name"]
        ).first()
        if not existing:
            obj = Title(organization_id=organization.id, **d)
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
                organization_id=organization.id,
                from_title_id=ft.id,
                to_title_id=tt.id,
            ).first()
            if not exists:
                session.add(PromotionRule(
                    organization_id=organization.id,
                    from_title_id=ft.id,
                    to_title_id=tt.id,
                    base_months=r["base_months"],
                ))

    _seed_demo_performance_reviews(session)
    session.commit()


def _seed_demo_performance_reviews(session: Session):
    """Seed review examples for the demo employee without overwriting user data."""
    employee = session.query(Employee).filter_by(
        organization_id=DEFAULT_ORGANIZATION_ID,
        employee_id="EMP-0034",
    ).first()
    if not employee:
        return
    evaluator = (
        session.query(SystemUser).filter_by(
            organization_id=DEFAULT_ORGANIZATION_ID,
            username="admin",
        ).first()
        or session.query(SystemUser).order_by(SystemUser.id.asc()).first()
    )
    if not evaluator:
        return
    examples = [
        {
            "review_type": "quarterly",
            "review_period": "Q1 2025",
            "evaluation_date": datetime(2025, 3, 31),
            "goal_score": 62,
            "competency_score": 68,
            "conduct_score": 72,
            "teamwork_score": 66,
            "notes": "Early baseline review after role transition.",
        },
        {
            "review_type": "quarterly",
            "review_period": "Q3 2025",
            "evaluation_date": datetime(2025, 9, 30),
            "goal_score": 78,
            "competency_score": 80,
            "conduct_score": 82,
            "teamwork_score": 76,
            "notes": "Delivery quality improved across assigned objectives.",
        },
        {
            "review_type": "annual",
            "review_period": "2026",
            "evaluation_date": datetime(2026, 6, 30),
            "goal_score": 84,
            "competency_score": 82,
            "conduct_score": 86,
            "teamwork_score": 80,
            "notes": "Reliable annual performance with strong goal delivery.",
        },
        {
            "review_type": "promotion",
            "review_period": "Q3 2026",
            "evaluation_date": datetime(2026, 9, 30),
            "goal_score": 90,
            "competency_score": 86,
            "conduct_score": 88,
            "teamwork_score": 84,
            "notes": "Promotion readiness review with sustained high performance.",
        },
    ]
    for item in examples:
        score = calculate_performance_rubric_score(
            goal_score=item["goal_score"],
            competency_score=item["competency_score"],
            conduct_score=item["conduct_score"],
            teamwork_score=item["teamwork_score"],
        )
        existing = session.query(PerformanceScore).filter_by(
            employee_id=employee.id,
            review_type=item["review_type"],
            review_period=item["review_period"],
        ).first()
        if existing:
            if any(getattr(existing, attr, None) is None for attr in PERFORMANCE_RUBRIC_WEIGHTS):
                existing.score = score
                existing.max_score = 100
                existing.goal_score = item["goal_score"]
                existing.competency_score = item["competency_score"]
                existing.conduct_score = item["conduct_score"]
                existing.teamwork_score = item["teamwork_score"]
                existing.notes = existing.notes or item["notes"]
            continue
        session.add(PerformanceScore(
            employee_id=employee.id,
            evaluator_id=evaluator.id,
            score=score,
            max_score=100,
            review_type=item["review_type"],
            review_period=item["review_period"],
            goal_score=item["goal_score"],
            competency_score=item["competency_score"],
            conduct_score=item["conduct_score"],
            teamwork_score=item["teamwork_score"],
            evaluation_date=item["evaluation_date"],
            notes=item["notes"],
        ))


def get_session() -> Session:
    return SessionLocal()


# Authentication
class UserSession:
    """
    Plain Python object holding logged-in user data.
    Avoids SQLAlchemy DetachedInstanceError - no session dependency.
    """
    def __init__(self, id, username, full_name, role, organization_id):
        self.id              = id
        self.username        = username
        self.full_name       = full_name
        self.role            = role
        self.organization_id = organization_id


def verify_login(
    username: str,
    password: str,
    organization_id: int = DEFAULT_ORGANIZATION_ID,
):
    """Returns UserSession if valid credentials, else None."""
    hashed = _hash(password)
    with SessionLocal() as session:
        user = session.query(SystemUser).filter_by(
            organization_id=organization_id,
            username=username,
            password_hash=hashed,
            is_active=True
        ).first()
        if user:
            user.last_login = utc_now()
            session.commit()
            return UserSession(
                id=user.id,
                username=user.username,
                full_name=user.full_name,
                role=user.role,
                organization_id=user.organization_id,
            )
        return None


# ID generators
def _next_reference_value(
    session: Session,
    *,
    organization_id: int,
    namespace: str,
    current_max: int,
) -> int:
    """Atomically increment a tenant-scoped counter on SQLite or Postgres."""
    dialect_name = session.get_bind().dialect.name
    if dialect_name == "postgresql":
        insert = postgresql_insert
    elif dialect_name == "sqlite":
        insert = sqlite_insert
    else:
        raise RuntimeError(f"Unsupported database dialect: {dialect_name}")

    statement = insert(ReferenceCounter).values(
        organization_id=organization_id,
        namespace=namespace,
        value=current_max + 1,
    )
    statement = statement.on_conflict_do_update(
        index_elements=[
            ReferenceCounter.organization_id,
            ReferenceCounter.namespace,
        ],
        set_={"value": ReferenceCounter.value + 1},
    ).returning(ReferenceCounter.value)
    return session.execute(statement).scalar_one()


def _max_reference_suffix(values: list[str], prefix: str) -> int:
    suffixes = []
    for value in values:
        if not value or not value.startswith(prefix):
            continue
        try:
            suffixes.append(int(value.rsplit("-", 1)[-1]))
        except ValueError:
            continue
    return max(suffixes, default=0)


def generate_employee_id(
    session: Session,
    organization_id: int = DEFAULT_ORGANIZATION_ID,
) -> str:
    """Generate the next tenant-scoped sequential EMP-XXXX ID."""
    values = [
        row[0]
        for row in session.query(Employee.employee_id).filter_by(
            organization_id=organization_id
        ).all()
    ]
    next_num = _next_reference_value(
        session,
        organization_id=organization_id,
        namespace="employee",
        current_max=_max_reference_suffix(values, "EMP-"),
    )
    return f"EMP-{next_num:04d}"


def generate_commendation_ref(
    session: Session,
    organization_id: int = DEFAULT_ORGANIZATION_ID,
) -> str:
    """Generate a tenant-scoped COM-YYYY-MMDD-NNN reference."""
    today = utc_now()
    prefix = f"COM-{today.year}-{today.month:02d}{today.day:02d}"
    values = [
        row[0]
        for row in session.query(Commendation.commendation_ref).filter(
            Commendation.organization_id == organization_id,
            Commendation.commendation_ref.like(f"{prefix}%"),
        ).all()
    ]
    next_num = _next_reference_value(
        session,
        organization_id=organization_id,
        namespace=f"commendation:{prefix}",
        current_max=_max_reference_suffix(values, prefix),
    )
    return f"{prefix}-{next_num:03d}"


def generate_sanction_ref(
    session: Session,
    organization_id: int = DEFAULT_ORGANIZATION_ID,
) -> str:
    """Generate a tenant-scoped SAN-YYYY-MMDD-NNN reference."""
    today = utc_now()
    prefix = f"SAN-{today.year}-{today.month:02d}{today.day:02d}"
    values = [
        row[0]
        for row in session.query(Sanction.sanction_ref).filter(
            Sanction.organization_id == organization_id,
            Sanction.sanction_ref.like(f"{prefix}%"),
        ).all()
    ]
    next_num = _next_reference_value(
        session,
        organization_id=organization_id,
        namespace=f"sanction:{prefix}",
        current_max=_max_reference_suffix(values, prefix),
    )
    return f"{prefix}-{next_num:03d}"


# Promotion race calculation (LIVE - never stored)
def calculate_months_remaining(
    employee: Employee,
    session: Session,
    as_of: datetime | None = None,
) -> dict:
    """
    Calculates the employee's current position in the promotion race.
    
    Formula:
      months_elapsed = months since last promotion (or join date)
      commendation_reduction = sum of months_impact for all commendations in current role
      sanction_addition = sum of delay_months for all active sanctions
      months_remaining = base_months - months_elapsed - commendation_reduction + sanction_addition
      floor at 0.
    
    Returns dict with full breakdown for UI display.
    """
    now = as_of or utc_now()
    if is_other_employee(employee):
        outcome = calculate_promotion_race(PromotionRaceInput(
            has_next_level=False,
            base_months=None,
            months_elapsed=_months_between(employee.join_date, now) if employee.join_date else 0,
        ))
        return {
            "has_next_level": outcome.has_next_level,
            "months_remaining": outcome.months_remaining,
            "base_months": outcome.base_months,
            "months_elapsed": outcome.months_elapsed,
            "commendation_reduction": 0,
            "sanction_addition": 0,
            "eligible": False,
            "next_title_id": None,
            "progress_pct": 0,
        }

    # Get promotion rule for current title
    rule = session.query(PromotionRule).filter_by(
        from_title_id=employee.title_id,
        is_active=True
    ).first()

    if not rule:
        return {
            "has_next_level": False,
            "months_remaining": None,
            "base_months": None,
            "months_elapsed": None,
            "commendation_reduction": 0,
            "sanction_addition": 0,
            "eligible": False,
            "next_title_id": None,
        }

    # Start date = last promotion date or join date
    last_promo = session.query(PromotionHistory).filter_by(
        employee_id=employee.id
    ).order_by(PromotionHistory.promoted_at.desc()).first()

    race_start = last_promo.promoted_at if last_promo else employee.join_date
    # Months elapsed since race start
    months_elapsed = _months_between(race_start, now)

    # Commendation reduction - commendations since race start
    # Using simpler subquery approach to avoid JOIN issues
    comm_links = session.query(CommendationEmployee).filter_by(
        employee_id=employee.id
    ).all()
    comm_ids = [cl.commendation_id for cl in comm_links]

    commendations = []
    if comm_ids:
        commendations = session.query(Commendation).filter(
            Commendation.id.in_(comm_ids),
            Commendation.issued_at > race_start,
            Commendation.issued_at <= now,
        ).all()

    commendation_reduction = sum(abs(c.months_impact) for c in commendations)

    # Sanction addition - active sanctions since race start
    sanctions = session.query(Sanction).filter(
        Sanction.employee_id == employee.id,
        Sanction.is_resolved == False,
        Sanction.issued_at > race_start,
        Sanction.issued_at <= now,
    ).all()

    sanction_addition = sum(s.delay_months for s in sanctions)

    outcome = calculate_promotion_race(PromotionRaceInput(
        has_next_level=True,
        base_months=rule.base_months,
        months_elapsed=months_elapsed,
        commendation_credit_months=commendation_reduction,
        active_sanction_delay_months=sanction_addition,
    ))

    return {
        "has_next_level": outcome.has_next_level,
        "months_remaining": outcome.months_remaining,
        "base_months": outcome.base_months,
        "months_elapsed": outcome.months_elapsed,
        "commendation_reduction": outcome.commendation_credit_months,
        "sanction_addition": outcome.active_sanction_delay_months,
        "eligible": outcome.eligible,
        "next_title_id": rule.to_title_id,
        "progress_pct": outcome.progress_pct,
    }


def calculate_months_remaining_batch(employees: list[Employee], session: Session) -> dict[int, dict]:
    """
    Batched version of calculate_months_remaining for list pages.
    Uses the same formula, but preloads rules, race starts, commendations,
    sanctions, and titles once instead of issuing queries per employee.
    """
    employees = list(employees or [])
    if not employees:
        return {}

    now = utc_now()
    employee_ids = [employee.id for employee in employees]
    title_ids = {employee.title_id for employee in employees if employee.title_id}
    titles_by_id = {
        title.id: title
        for title in session.query(Title).filter(Title.id.in_(title_ids)).all()
    } if title_ids else {}

    results = {}
    standard_employees = []
    for employee in employees:
        title = titles_by_id.get(employee.title_id)
        if is_other_title(title) or (title is None and employee.title_id is None and employee.degree == "Other"):
            results[employee.id] = {
                "has_next_level": False,
                "months_remaining": None,
                "base_months": None,
                "months_elapsed": _months_between(employee.join_date, now) if employee.join_date else 0,
                "commendation_reduction": 0,
                "sanction_addition": 0,
                "eligible": False,
                "next_title_id": None,
                "progress_pct": 0,
            }
        else:
            standard_employees.append(employee)

    if not standard_employees:
        return results

    standard_title_ids = {employee.title_id for employee in standard_employees if employee.title_id}
    rules_by_title_id = {
        rule.from_title_id: rule
        for rule in session.query(PromotionRule).filter(
            PromotionRule.from_title_id.in_(standard_title_ids),
            PromotionRule.is_active == True,
        ).all()
    } if standard_title_ids else {}

    last_promotion_by_employee = {}
    promotions = (
        session.query(PromotionHistory)
        .filter(PromotionHistory.employee_id.in_(employee_ids))
        .order_by(PromotionHistory.employee_id, PromotionHistory.promoted_at.desc())
        .all()
    )
    for promotion in promotions:
        last_promotion_by_employee.setdefault(promotion.employee_id, promotion)

    race_start_by_employee = {
        employee.id: (
            last_promotion_by_employee[employee.id].promoted_at
            if employee.id in last_promotion_by_employee
            else employee.join_date
        )
        for employee in standard_employees
    }

    comm_ids_by_employee = defaultdict(list)
    comm_ids = set()
    links = (
        session.query(CommendationEmployee)
        .filter(CommendationEmployee.employee_id.in_(employee_ids))
        .all()
    )
    for link in links:
        comm_ids_by_employee[link.employee_id].append(link.commendation_id)
        comm_ids.add(link.commendation_id)

    commendations_by_id = {
        commendation.id: commendation
        for commendation in session.query(Commendation).filter(Commendation.id.in_(comm_ids)).all()
    } if comm_ids else {}

    commendation_reduction_by_employee = defaultdict(int)
    for employee_id, ids in comm_ids_by_employee.items():
        race_start = race_start_by_employee.get(employee_id)
        if not race_start:
            continue
        for commendation_id in ids:
            commendation = commendations_by_id.get(commendation_id)
            if commendation and commendation.issued_at and commendation.issued_at > race_start:
                commendation_reduction_by_employee[employee_id] += abs(commendation.months_impact)

    sanction_addition_by_employee = defaultdict(int)
    sanctions = (
        session.query(Sanction)
        .filter(
            Sanction.employee_id.in_(employee_ids),
            Sanction.is_resolved == False,
        )
        .all()
    )
    for sanction in sanctions:
        race_start = race_start_by_employee.get(sanction.employee_id)
        if sanction.issued_at and race_start and sanction.issued_at > race_start:
            sanction_addition_by_employee[sanction.employee_id] += sanction.delay_months

    for employee in standard_employees:
        rule = rules_by_title_id.get(employee.title_id)
        if not rule:
            results[employee.id] = {
                "has_next_level": False,
                "months_remaining": None,
                "base_months": None,
                "months_elapsed": None,
                "commendation_reduction": 0,
                "sanction_addition": 0,
                "eligible": False,
                "next_title_id": None,
            }
            continue

        race_start = race_start_by_employee.get(employee.id)
        months_elapsed = _months_between(race_start, now)
        commendation_reduction = commendation_reduction_by_employee[employee.id]
        sanction_addition = sanction_addition_by_employee[employee.id]
        raw_remaining = rule.base_months - months_elapsed - commendation_reduction + sanction_addition
        months_remaining = max(0, raw_remaining)
        results[employee.id] = {
            "has_next_level": True,
            "months_remaining": months_remaining,
            "base_months": rule.base_months,
            "months_elapsed": months_elapsed,
            "commendation_reduction": commendation_reduction,
            "sanction_addition": sanction_addition,
            "eligible": months_remaining == 0,
            "next_title_id": rule.to_title_id,
            "progress_pct": max(0, min(100, int((months_elapsed + commendation_reduction - sanction_addition) / rule.base_months * 100))),
        }

    return results


def get_race_start(employee: Employee, session: Session) -> datetime:
    """Return the date from which the current role race started."""
    last_promo = session.query(PromotionHistory).filter_by(
        employee_id=employee.id
    ).order_by(PromotionHistory.promoted_at.desc()).first()
    return last_promo.promoted_at if last_promo else employee.join_date


def calculate_sub_race(employee: Employee, session: Session) -> dict:
    """
    Build yearly sub-race milestones for the employee profile.
    Standard employees get L7.1/L7.2 style checkpoints before the next level.
    Other/Misc employees get ongoing Other.1/Other.2 service checkpoints.
    """
    race_start = get_race_start(employee, session)
    today = utc_now()
    months_elapsed = _months_between(race_start, today) if race_start else 0
    current_title = employee.title.name if employee.title else OTHER_TITLE_NAME
    title = employee.title
    increment_label = _increment_label(title)

    if is_other_employee(employee):
        completed_years = max(0, months_elapsed // 12)
        visible_years = max(1, completed_years + 1)
        steps = []
        for year in range(1, visible_years + 1):
            due_date = _add_months(race_start, year * 12) if race_start else None
            steps.append({
                "label": f"{OTHER_TITLE_NAME}.{year}",
                "kind": "annual_increment",
                "completed": bool(due_date and due_date <= today),
                "due_date": due_date,
                "increment": increment_label,
            })
        return {
            "is_other_track": True,
            "current_title": OTHER_TITLE_NAME,
            "next_title": None,
            "race_start": race_start,
            "expected_promotion_date": None,
            "months_left": None,
            "progress_pct": 0,
            "steps": steps,
            "current_step_label": steps[completed_years - 1]["label"] if completed_years > 0 and completed_years <= len(steps) else OTHER_TITLE_NAME,
        }

    race = calculate_months_remaining(employee, session)
    if not race["has_next_level"]:
        return {
            "is_other_track": False,
            "current_title": current_title,
            "next_title": None,
            "race_start": race_start,
            "expected_promotion_date": None,
            "months_left": None,
            "progress_pct": 0,
            "steps": [],
            "current_step_label": current_title,
        }

    next_title = session.query(Title).filter_by(id=race["next_title_id"]).first()
    effective_months = max(1, race["base_months"] - race["commendation_reduction"] + race["sanction_addition"])
    expected_date = _add_months(race_start, effective_months)
    annual_checkpoints = max(0, (effective_months - 1) // 12)
    steps = []
    for year in range(1, annual_checkpoints + 1):
        due_date = _add_months(race_start, year * 12)
        steps.append({
            "label": f"{current_title}.{year}",
            "kind": "annual_increment",
            "completed": due_date <= today,
            "due_date": due_date,
            "increment": increment_label,
        })
    steps.append({
        "label": next_title.name if next_title else "-",
        "kind": "promotion",
        "completed": bool(expected_date and expected_date <= today),
        "due_date": expected_date,
        "increment": f"+{next_title.promotion_salary_increase_pct:.1f}%" if next_title else "",
    })
    completed_regular_steps = [step["label"] for step in steps if step["kind"] == "annual_increment" and step["completed"]]
    return {
        "is_other_track": False,
        "current_title": current_title,
        "next_title": next_title.name if next_title else None,
        "race_start": race_start,
        "expected_promotion_date": expected_date,
        "months_left": race["months_remaining"],
        "progress_pct": race["progress_pct"],
        "steps": steps,
        "current_step_label": completed_regular_steps[-1] if completed_regular_steps else current_title,
    }


# Commendation cap checks
def count_commendations_in_current_role(employee: Employee, session: Session) -> int:
    """
    Returns count of commendations for this employee since their last promotion.
    Used to enforce max 3 per role.
    """
    last_promo = session.query(PromotionHistory).filter_by(
        employee_id=employee.id
    ).order_by(PromotionHistory.promoted_at.desc()).first()

    race_start = last_promo.promoted_at if last_promo else employee.join_date

    comm_links = session.query(CommendationEmployee).filter_by(
        employee_id=employee.id
    ).all()
    comm_ids = [cl.commendation_id for cl in comm_links]
    if not comm_ids:
        return 0
    return session.query(Commendation).filter(
        Commendation.id.in_(comm_ids),
        Commendation.issued_at > race_start
    ).count()


def count_commendations_in_current_role_batch(employees: list[Employee], session: Session) -> dict[int, int]:
    """
    Batched version of count_commendations_in_current_role for picker/list pages.
    Preserves the rule: max 3 commendations since the employee's latest promotion.
    """
    employees = list(employees or [])
    if not employees:
        return {}

    employee_ids = [employee.id for employee in employees]
    race_start_by_employee = {
        employee.id: employee.join_date
        for employee in employees
        if employee.join_date
    }

    promotions = (
        session.query(PromotionHistory)
        .filter(PromotionHistory.employee_id.in_(employee_ids))
        .order_by(PromotionHistory.employee_id, PromotionHistory.promoted_at.desc())
        .all()
    )
    latest_promotion_by_employee = {}
    for promotion in promotions:
        latest_promotion_by_employee.setdefault(promotion.employee_id, promotion.promoted_at)
    race_start_by_employee.update(latest_promotion_by_employee)

    comm_ids_by_employee = defaultdict(list)
    comm_ids = set()
    links = (
        session.query(CommendationEmployee)
        .filter(CommendationEmployee.employee_id.in_(employee_ids))
        .all()
    )
    for link in links:
        comm_ids_by_employee[link.employee_id].append(link.commendation_id)
        comm_ids.add(link.commendation_id)

    commendations_by_id = {
        commendation.id: commendation
        for commendation in session.query(Commendation).filter(Commendation.id.in_(comm_ids)).all()
    } if comm_ids else {}

    counts = {employee.id: 0 for employee in employees}
    for employee_id, ids in comm_ids_by_employee.items():
        race_start = race_start_by_employee.get(employee_id)
        if not race_start:
            continue
        counts[employee_id] = sum(
            1 for commendation_id in ids
            if (
                commendation_id in commendations_by_id
                and commendations_by_id[commendation_id].issued_at
                and commendations_by_id[commendation_id].issued_at > race_start
            )
        )
    return counts


def can_receive_commendation(employee: Employee, session: Session) -> bool:
    """Returns True if employee has fewer than 3 commendations in current role."""
    return count_commendations_in_current_role(employee, session) < 3


# Annual salary increment
def get_increment_due_employees(session: Session) -> list:
    """
    Returns list of employees due for annual salary increment.
    Eligibility: employee has completed at least one full year of service,
    the current year's join anniversary has passed, and no increment was
    applied for that anniversary.
    """
    today = utc_now()
    due = []

    employees = (
        session.query(Employee)
        .options(joinedload(Employee.title))
        .filter_by(status="active")
        .all()
    )
    for emp in employees:
        if not emp.join_date:
            continue

        if _months_between(emp.join_date, today) < 12:
            continue

        # Check if anniversary has passed this year
        try:
            anniversary_this_year = emp.join_date.replace(year=today.year)
        except ValueError:
            # Feb 29 edge case
            anniversary_this_year = emp.join_date.replace(year=today.year, day=28)

        if anniversary_this_year > today:
            continue  # anniversary not yet reached this year

        # Check if increment already applied this anniversary year
        last_applied = emp.annual_increment_last_applied
        if last_applied and last_applied.year == today.year and last_applied >= anniversary_this_year:
            continue  # already done this year

        due.append(emp)

    return due


def apply_salary_increment(employee_id: int, approved_by_id: int, session: Session, notes: str = "") -> dict:
    """
    Applies the annual salary increment for one employee.
    Reads increment config from the employee's current Title.
    Returns result dict with before/after salary.
    """
    employee = session.query(Employee).filter_by(id=employee_id).first()
    if not employee:
        return {"success": False, "error": "Employee not found"}

    title = session.query(Title).filter_by(id=employee.title_id).first()
    if not title:
        return {"success": False, "error": "Title not found"}

    salary_before = employee.base_salary

    if title.annual_increment_type == "percentage":
        salary_after = round(salary_before * (1 + title.annual_increment_value / 100), 2)
    else:
        salary_after = round(salary_before + title.annual_increment_value, 2)

    employee.base_salary = salary_after
    employee.annual_increment_last_applied = utc_now()

    sub_race = calculate_sub_race(employee, session)
    milestone_note = f"Sub-race milestone {sub_race['current_step_label']}"
    record = SalaryIncrementHistory(
        employee_id=employee_id,
        approved_by_id=approved_by_id,
        salary_before=salary_before,
        salary_after=salary_after,
        increment_type=title.annual_increment_type,
        increment_value=title.annual_increment_value,
        notes=f"{milestone_note}. {notes}".strip(),
    )
    session.add(record)

    log_action(
        session=session,
        performed_by_id=approved_by_id,
        action="salary_increment.apply",
        target_table="employee",
        target_id=employee_id,
        description=f"Annual salary increment applied: {salary_before} to {salary_after}",
        before_value=json.dumps({"base_salary": salary_before}),
        after_value=json.dumps({"base_salary": salary_after}),
    )

    session.commit()
    return {"success": True, "salary_before": salary_before, "salary_after": salary_after}


def get_latest_performance_score(employee_id: int, session: Session):
    """Return the latest performance score for an employee, if one exists."""
    return (
        session.query(PerformanceScore)
        .filter_by(employee_id=employee_id)
        .order_by(PerformanceScore.evaluation_date.desc(), PerformanceScore.id.desc())
        .first()
    )


def performance_score_band(score: float, max_score: float = 100.0) -> str:
    """Map a performance score to a clear HR review band."""
    if not max_score:
        return "Not Rated"
    pct = (float(score) / float(max_score)) * 100
    if pct >= 90:
        return "Outstanding"
    if pct >= 80:
        return "Exceeds Expectations"
    if pct >= 70:
        return "Meets Expectations"
    if pct >= 60:
        return "Needs Improvement"
    return "Unsatisfactory"


def get_promotion_decision_evidence(employee_id: int, session: Session) -> dict:
    """
    Return review evidence for a manual promotion decision.
    Eligibility is still decided by promotion policy; this flags HR review risks.
    """
    employee = session.query(Employee).filter_by(id=employee_id).first()
    if not employee:
        return {"success": False, "error": "Employee not found"}

    race = calculate_months_remaining(employee, session)
    latest_score = get_latest_performance_score(employee_id, session)
    active_sanctions = (
        session.query(Sanction)
        .filter(
            Sanction.employee_id == employee_id,
            Sanction.is_resolved == False,
        )
        .order_by(Sanction.issued_at.desc(), Sanction.id.desc())
        .all()
    )
    commendation_count = count_commendations_in_current_role(employee, session)

    performance_pct = None
    performance_band = "Not Rated"
    latest_score_text = "No review recorded"
    if latest_score:
        performance_pct = round((latest_score.score / latest_score.max_score) * 100, 1) if latest_score.max_score else None
        performance_band = performance_score_band(latest_score.score, latest_score.max_score)
        latest_score_text = f"{latest_score.score:g}/{latest_score.max_score:g}"

    warnings = []
    strengths = []
    if not race.get("eligible"):
        warnings.append("Promotion race is not complete.")
    if latest_score is None:
        warnings.append("No performance review is recorded.")
    elif performance_pct is not None and performance_pct < 60:
        warnings.append("Latest performance review is below the acceptable band.")
    elif performance_pct is not None and performance_pct < 70:
        warnings.append("Latest performance review needs improvement.")
    elif performance_pct is not None and performance_pct >= 80:
        strengths.append("Latest performance review supports the promotion decision.")

    if active_sanctions:
        warnings.append(f"{len(active_sanctions)} active sanction(s) require HR review.")
    if commendation_count:
        strengths.append(f"{commendation_count} commendation(s) support the employee record.")

    if any("below the acceptable" in warning for warning in warnings) or active_sanctions:
        recommendation = "risk_flagged"
        recommendation_label = "Manual review required"
    elif warnings:
        recommendation = "review_recommended"
        recommendation_label = "Review recommended"
    else:
        recommendation = "clear"
        recommendation_label = "Clear to approve"

    return {
        "success": True,
        "employee_id": employee.employee_id,
        "employee_name": employee.full_name,
        "race_eligible": bool(race.get("eligible")),
        "months_remaining": race.get("months_remaining"),
        "months_elapsed": race.get("months_elapsed"),
        "base_months": race.get("base_months"),
        "commendation_reduction": race.get("commendation_reduction", 0),
        "sanction_addition": race.get("sanction_addition", 0),
        "latest_score": latest_score_text,
        "latest_score_pct": performance_pct,
        "performance_band": performance_band,
        "active_sanctions": len(active_sanctions),
        "active_sanction_delay_months": sum(s.delay_months for s in active_sanctions),
        "commendations_in_role": commendation_count,
        "recommendation": recommendation,
        "recommendation_label": recommendation_label,
        "warnings": warnings,
        "strengths": strengths,
    }


PERFORMANCE_RUBRIC_WEIGHTS = {
    "goal_score": 0.40,
    "competency_score": 0.30,
    "conduct_score": 0.20,
    "teamwork_score": 0.10,
}


def calculate_performance_rubric_score(
    goal_score=None,
    competency_score=None,
    conduct_score=None,
    teamwork_score=None,
    max_score: float = 100.0,
):
    """Return weighted performance score when all rubric dimensions are present."""
    values = {
        "goal_score": goal_score,
        "competency_score": competency_score,
        "conduct_score": conduct_score,
        "teamwork_score": teamwork_score,
    }
    if any(value is None for value in values.values()):
        return None
    max_score = float(max_score)
    weighted_pct = 0.0
    for key, value in values.items():
        weighted_pct += (float(value) / max_score) * PERFORMANCE_RUBRIC_WEIGHTS[key]
    return round(weighted_pct * max_score, 2)


def record_performance_score(
    employee_id: int,
    evaluator_id: int,
    score: float,
    session: Session,
    *,
    max_score: float = 100.0,
    evaluation_date: datetime = None,
    review_type: str = "annual",
    review_period: str = "",
    goal_score=None,
    competency_score=None,
    conduct_score=None,
    teamwork_score=None,
    notes: str = "",
) -> dict:
    """
    Add a performance review record and audit it.
    The score is evidence for review; it does not automatically approve promotions.
    """
    employee = session.query(Employee).filter_by(id=employee_id).first()
    if not employee:
        return {"success": False, "error": "Employee not found"}
    evaluator = session.query(SystemUser).filter_by(id=evaluator_id).first()
    if not evaluator:
        return {"success": False, "error": "Evaluator not found"}
    try:
        score = float(score)
        max_score = float(max_score)
    except (TypeError, ValueError):
        return {"success": False, "error": "Score must be numeric"}
    if max_score <= 0:
        return {"success": False, "error": "Maximum score must be greater than zero"}
    rubric_values = {
        "goal_score": goal_score,
        "competency_score": competency_score,
        "conduct_score": conduct_score,
        "teamwork_score": teamwork_score,
    }
    for label, value in rubric_values.items():
        if value is None:
            continue
        try:
            rubric_values[label] = float(value)
        except (TypeError, ValueError):
            return {"success": False, "error": "Rubric scores must be numeric"}
        if rubric_values[label] < 0 or rubric_values[label] > max_score:
            return {"success": False, "error": f"Rubric scores must be between 0 and {max_score:g}"}
    rubric_score = calculate_performance_rubric_score(max_score=max_score, **rubric_values)
    if rubric_score is not None:
        score = rubric_score
    if score < 0 or score > max_score:
        return {"success": False, "error": f"Score must be between 0 and {max_score:g}"}
    review_type = (review_type or "annual").strip() or "annual"
    review_period = (review_period or "").strip() or str((evaluation_date or utc_now()).year)
    existing = (
        session.query(PerformanceScore)
        .filter_by(
            employee_id=employee_id,
            review_type=review_type,
            review_period=review_period,
        )
        .first()
    )
    if existing:
        return {
            "success": False,
            "error": f"A {review_type.replace('_', ' ')} review already exists for {review_period}.",
        }

    record = PerformanceScore(
        employee_id=employee_id,
        evaluator_id=evaluator_id,
        score=score,
        max_score=max_score,
        review_type=review_type,
        review_period=review_period,
        goal_score=rubric_values["goal_score"],
        competency_score=rubric_values["competency_score"],
        conduct_score=rubric_values["conduct_score"],
        teamwork_score=rubric_values["teamwork_score"],
        evaluation_date=evaluation_date or utc_now(),
        notes=notes.strip() or None,
    )
    session.add(record)
    session.flush()

    payload = {
        "employee_id": employee.employee_id,
        "score": score,
        "max_score": max_score,
        "percentage": record.percentage,
        "band": performance_score_band(score, max_score),
        "review_type": record.review_type,
        "review_period": record.review_period,
        "rubric": rubric_values,
        "evaluation_date": record.evaluation_date.isoformat(),
        "notes": record.notes,
    }
    log_action(
        session=session,
        performed_by_id=evaluator_id,
        action="performance_review.record",
        target_table="performance_score",
        target_id=record.id,
        description=f"Performance review recorded for {employee.full_name}: {score:g}/{max_score:g}",
        after_value=json.dumps(payload),
    )
    session.commit()
    return {"success": True, "record_id": record.id, "percentage": record.percentage}


def update_performance_score(
    record_id: int,
    evaluator_id: int,
    session: Session,
    *,
    score: float,
    max_score: float = 100.0,
    evaluation_date: datetime = None,
    review_type: str = "annual",
    review_period: str = "",
    goal_score=None,
    competency_score=None,
    conduct_score=None,
    teamwork_score=None,
    notes: str = "",
) -> dict:
    """Update a performance review record and audit the correction."""
    record = session.query(PerformanceScore).filter_by(id=record_id).first()
    if not record:
        return {"success": False, "error": "Performance review not found"}
    evaluator = session.query(SystemUser).filter_by(id=evaluator_id).first()
    if not evaluator:
        return {"success": False, "error": "Evaluator not found"}
    try:
        score = float(score)
        max_score = float(max_score)
    except (TypeError, ValueError):
        return {"success": False, "error": "Score must be numeric"}
    if max_score <= 0:
        return {"success": False, "error": "Maximum score must be greater than zero"}
    rubric_values = {
        "goal_score": goal_score,
        "competency_score": competency_score,
        "conduct_score": conduct_score,
        "teamwork_score": teamwork_score,
    }
    for label, value in rubric_values.items():
        if value is None:
            continue
        try:
            rubric_values[label] = float(value)
        except (TypeError, ValueError):
            return {"success": False, "error": "Rubric scores must be numeric"}
        if rubric_values[label] < 0 or rubric_values[label] > max_score:
            return {"success": False, "error": f"Rubric scores must be between 0 and {max_score:g}"}
    rubric_score = calculate_performance_rubric_score(max_score=max_score, **rubric_values)
    if rubric_score is not None:
        score = rubric_score
    if score < 0 or score > max_score:
        return {"success": False, "error": f"Score must be between 0 and {max_score:g}"}

    review_type = (review_type or "annual").strip() or "annual"
    review_period = (review_period or "").strip() or str((evaluation_date or utc_now()).year)
    duplicate = (
        session.query(PerformanceScore)
        .filter(
            PerformanceScore.id != record.id,
            PerformanceScore.employee_id == record.employee_id,
            PerformanceScore.review_type == review_type,
            PerformanceScore.review_period == review_period,
        )
        .first()
    )
    if duplicate:
        return {
            "success": False,
            "error": f"A {review_type.replace('_', ' ')} review already exists for {review_period}.",
        }

    before_payload = {
        "score": record.score,
        "max_score": record.max_score,
        "band": performance_score_band(record.score, record.max_score),
        "review_type": record.review_type,
        "review_period": record.review_period,
        "rubric": {
            "goal_score": record.goal_score,
            "competency_score": record.competency_score,
            "conduct_score": record.conduct_score,
            "teamwork_score": record.teamwork_score,
        },
        "evaluation_date": record.evaluation_date.isoformat() if record.evaluation_date else None,
        "notes": record.notes,
    }

    record.score = score
    record.max_score = max_score
    record.review_type = review_type
    record.review_period = review_period
    record.goal_score = rubric_values["goal_score"]
    record.competency_score = rubric_values["competency_score"]
    record.conduct_score = rubric_values["conduct_score"]
    record.teamwork_score = rubric_values["teamwork_score"]
    record.evaluation_date = evaluation_date or utc_now()
    record.notes = notes.strip() or None
    session.flush()

    after_payload = {
        "score": record.score,
        "max_score": record.max_score,
        "percentage": record.percentage,
        "band": performance_score_band(record.score, record.max_score),
        "review_type": record.review_type,
        "review_period": record.review_period,
        "rubric": rubric_values,
        "evaluation_date": record.evaluation_date.isoformat() if record.evaluation_date else None,
        "notes": record.notes,
    }
    employee_name = record.employee.full_name if record.employee else f"employee #{record.employee_id}"
    log_action(
        session=session,
        performed_by_id=evaluator_id,
        action="performance_review.update",
        target_table="performance_score",
        target_id=record.id,
        description=f"Performance review updated for {employee_name}: {score:g}/{max_score:g}",
        before_value=json.dumps(before_payload),
        after_value=json.dumps(after_payload),
    )
    session.commit()
    return {"success": True, "record_id": record.id, "percentage": record.percentage}


# Audit log helper
def log_action(
    session: Session,
    action: str,
    performed_by_id: int = None,
    target_table: str = None,
    target_id: int = None,
    description: str = None,
    before_value: str = None,
    after_value: str = None,
    organization_id: int = DEFAULT_ORGANIZATION_ID,
):
    """Call this whenever any admin/HR action happens."""
    performed_by_username = None
    performed_by_name = None
    if performed_by_id:
        user = session.query(SystemUser).filter_by(id=performed_by_id).first()
        if user:
            performed_by_username = user.username
            performed_by_name = user.full_name
    entry = AuditLog(
        organization_id=organization_id,
        performed_by_id=performed_by_id,
        performed_by_username=performed_by_username,
        performed_by_name=performed_by_name,
        action=action,
        target_table=target_table,
        target_id=target_id,
        description=description,
        before_value=before_value,
        after_value=after_value,
    )
    session.add(entry)


# Utility
def _hash(password: str) -> str:
    return sha256(password.encode()).hexdigest()


def degree_to_title_name(degree: str) -> str:
    """Maps employee degree to starting title."""
    if degree == "Other":
        return OTHER_TITLE_NAME
    fallback = {"PhD": "L5", "MSc": "L6", "BSc": "L7"}.get(degree, "L7")
    session = get_session()
    try:
        title = (
            session.query(Title)
            .filter_by(degree_requirement=degree)
            .order_by(Title.id.desc())
            .first()
        )
        return title.name if title else fallback
    finally:
        session.close()


def is_other_title(title: Title) -> bool:
    return bool(title and title.name == OTHER_TITLE_NAME)


def is_other_employee(employee: Employee) -> bool:
    if not employee:
        return False
    if employee.title is not None:
        return is_other_title(employee.title)
    return employee.degree == "Other" and employee.title_id is None


def display_title_name(title: Title) -> str:
    return OTHER_TITLE_NAME if is_other_title(title) else (title.name if title else "-")


def ensure_others_org_unit(session: Session) -> OrgUnit:
    """Create or return the special OTHERS branch used by Other/Misc employees."""
    unit = session.query(OrgUnit).filter(OrgUnit.name == OTHER_ORG_UNIT_NAME).first()
    organization = session.query(OrgUnit).filter_by(unit_type="organization").first()
    if unit:
        if organization and unit.parent_id != organization.id:
            unit.parent_id = organization.id
        return unit
    unit = OrgUnit(
        name=OTHER_ORG_UNIT_NAME,
        unit_type="division",
        parent_id=organization.id if organization else None,
    )
    session.add(unit)
    session.flush()
    return unit


def valid_other_manager_ids(session: Session) -> set:
    ids = set()
    others = ensure_others_org_unit(session)
    if others.head_employee_id:
        ids.add(others.head_employee_id)
    for organization in session.query(OrgUnit).filter_by(unit_type="organization").all():
        if organization.head_employee_id:
            ids.add(organization.head_employee_id)
    for employee in session.query(Employee).filter(Employee.status == "active").all():
        position = (employee.position or "").lower()
        if "other employees head" in position or "ceo" in position:
            ids.add(employee.id)
    return ids


def validate_salary_for_title(title: Title, salary: float) -> tuple[bool, str]:
    if not title:
        return False, t("title_not_found")
    if salary < title.base_salary_min or salary > title.base_salary_max:
        return (
            False,
            t(
                "salary_range_warning",
                level=display_title_name(title),
                min_salary=f"{title.base_salary_min:,.0f}",
                max_salary=f"{title.base_salary_max:,.0f}",
                currency=title.currency or "EUR",
            )
        )
    return True, ""


def _months_between(start: datetime, end: datetime) -> int:
    if not start or not end:
        return 0
    months = (end.year - start.year) * 12 + (end.month - start.month)
    if end.day < start.day:
        months -= 1
    return max(0, months)


def _add_months(start: datetime, months: int) -> datetime:
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return start.replace(year=year, month=month, day=day)


def _increment_label(title: Title) -> str:
    if not title:
        return ""
    if title.annual_increment_type == "fixed":
        return f"+{title.annual_increment_value:,.0f} {title.currency or 'EUR'}"
    return f"+{title.annual_increment_value:.1f}%"
