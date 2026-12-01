"""
MyHR Database Models
All 9 tables + junction table for commendation-employee relationship.

Key design decisions:
- Promotion months remaining is CALCULATED LIVE, never stored
- Annual salary increment is separate from promotion entirely
- Language is per-session only, not stored per user
- Org hierarchy is self-referencing (unlimited depth)
- Employees are data subjects only; they do not log in
- Only Admin and HR Officer can log in
"""

from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean,
    DateTime, ForeignKey, Text, Enum, UniqueConstraint, Uuid, Index
)
from sqlalchemy.orm import DeclarativeBase, relationship
from sqlalchemy.sql import quoted_name
import enum

from src.core.time import utc_now


class Base(DeclarativeBase):
    pass


class ImportJob(Base):
    """Durable web import state. Each row result commits with its employee/audit."""
    __tablename__ = "import_job"
    __table_args__ = (UniqueConstraint("organization_id", "idempotency_key", name="uq_import_job_org_key"),
                     Index("ix_import_job_dispatch", "state", "updated_at"),
                     Index("ix_import_job_tenant_created", "organization_id", "created_at", "id"))
    id = Column(String(36), primary_key=True)
    organization_id = Column(Integer, ForeignKey("organization.id"), nullable=False, index=True)
    actor_id = Column(Integer, ForeignKey("system_user.id"), nullable=False)
    idempotency_key = Column(String(36), nullable=False)
    request_digest = Column(String(64), nullable=False)
    state = Column(String(24), nullable=False, default="queued")
    total = Column(Integer, nullable=False)
    processed = Column(Integer, nullable=False, default=0)
    succeeded = Column(Integer, nullable=False, default=0)
    failed = Column(Integer, nullable=False, default=0)
    rows_json = Column(Text, nullable=False)
    results_json = Column(Text, nullable=False, default="[]")
    error = Column(String(255), nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)


class SyntheticReviewJob(Base):
    """Durable state for an isolated, synthetic-only development demonstration."""
    __tablename__ = "synthetic_review_job"
    __table_args__ = (Index("ix_synthetic_review_tenant_created", "organization_id", "created_at", "id"),)
    id = Column(String(36), primary_key=True)
    organization_id = Column(Integer, ForeignKey("organization.id"), nullable=False)
    actor_id = Column(Integer, ForeignKey("system_user.id"), nullable=False)
    scenario_index = Column(Integer, nullable=False)
    state = Column(String(24), nullable=False, default="queued")
    progress = Column(Integer, nullable=False, default=0)
    stage = Column(String(32), nullable=False, default="queued")
    lease_token = Column(String(36), nullable=True)
    result_json = Column(Text, nullable=True)
    error = Column(String(255), nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)


# Tenant root. Desktop installations use the seeded default organization.
class Organization(Base):
    __tablename__ = "organization"

    id         = Column(Integer, primary_key=True, autoincrement=True)
    name       = Column(String(255), nullable=False)
    slug       = Column(String(100), nullable=False, unique=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    def __repr__(self):
        return f"<Organization {self.slug}>"


class PlatformOrganizationStatus(Base):
    """Optional cloud lifecycle override; absent means active for desktop compatibility."""
    __tablename__ = "platform_organization_status"
    organization_id = Column(Integer, ForeignKey("organization.id"), primary_key=True)
    is_active = Column(Boolean, nullable=False, default=True)
    revision = Column(Integer, nullable=False, default=1)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)


class PlatformInvitation(Base):
    """Consent-based first-administrator invitation issued by a platform operator."""
    __tablename__ = "platform_invitation"
    id = Column(String(36), primary_key=True)
    organization_id = Column(Integer, ForeignKey("organization.id"), nullable=False, index=True)
    token_digest = Column(String(64), nullable=False, unique=True)
    email = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    issued_by = Column(String(36), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    accepted_at = Column(DateTime, nullable=True)
    revoked_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)


class PlatformAudit(Base):
    """Operator actions are separate from tenant audit logs."""
    __tablename__ = "platform_audit"
    id = Column(Integer, primary_key=True, autoincrement=True)
    actor_subject = Column(String(36), nullable=False)
    organization_id = Column(Integer, ForeignKey("organization.id"), nullable=False, index=True)
    action = Column(String(64), nullable=False)
    detail = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=utc_now)


class OrganizationSettings(Base):
    """Cloud tenant settings; desktop QSettings retains its existing behavior."""
    __tablename__ = "organization_settings"
    organization_id = Column(Integer, ForeignKey("organization.id"), primary_key=True)
    subtitle = Column(String(255), nullable=False, default="Employee Management")
    address = Column(String(1000), nullable=False, default="")
    fiscal_start = Column(String(5), nullable=False, default="01-01")
    timezone = Column(String(100), nullable=False, default="Europe/Budapest")
    revision = Column(Integer, nullable=False, default=1)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)


class OrganizationInvitation(Base):
    """One-use invitation; the bearer secret is stored only as a SHA-256 digest."""
    __tablename__ = "organization_invitation"
    id = Column(String(36), primary_key=True)
    organization_id = Column(Integer, ForeignKey("organization.id"), nullable=False, index=True)
    token_digest = Column(String(64), nullable=False, unique=True)
    email = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(Enum("admin", "hr_officer", name="invitation_role_enum"), nullable=False)
    created_by_id = Column(Integer, ForeignKey("system_user.id"), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    accepted_at = Column(DateTime, nullable=True)
    revoked_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)


class ReferenceCounter(Base):
    """Transaction-safe counters for human-readable references."""
    __tablename__ = "reference_counter"

    organization_id = Column(Integer, ForeignKey("organization.id"), primary_key=True)
    namespace       = Column(String(100), primary_key=True)
    value           = Column(Integer, nullable=False, default=0)


# 1. OrgUnit: self-referencing hierarchy
class OrgUnit(Base):
    """
    Unlimited depth hierarchy: Organization to Division to Department to Unit to Team.
    Self-referencing via parent_id.
    head_employee_id points to whoever leads this node (CEO, HOD, Unit In-Charge, etc.)
    """
    __tablename__ = "org_unit"

    id               = Column(Integer, primary_key=True, autoincrement=True)
    organization_id  = Column(Integer, ForeignKey("organization.id"), nullable=False, default=1, server_default="1", index=True)
    name             = Column(String(255), nullable=False)
    unit_type        = Column(
        Enum("organization", "division", "department", "unit", "team", "position", name="unit_type_enum"),
        nullable=False
    )
    parent_id        = Column(Integer, ForeignKey("org_unit.id"), nullable=True)
    head_employee_id = Column(
        Integer,
        ForeignKey(
            "employee.id",
            name="fk_org_unit_head_employee",
            use_alter=True,
        ),
        nullable=True,
    )
    created_at       = Column(DateTime, default=utc_now)
    updated_at       = Column(DateTime, default=utc_now, onupdate=utc_now)

    parent    = relationship("OrgUnit", remote_side=[id], back_populates="children")
    children  = relationship("OrgUnit", back_populates="parent")
    employees = relationship("Employee", foreign_keys="Employee.org_unit_id", back_populates="org_unit")
    head      = relationship("Employee", foreign_keys=[head_employee_id])

    def __repr__(self):
        return f"<OrgUnit {self.name} ({self.unit_type})>"


# 2. Title: salary levels
class Title(Base):
    """
    Salary levels. BSc starts at L7, MSc starts at L6, PhD starts at L5.
    Admin configures salary ranges and annual increment rate per level.
    annual_increment_type: 'percentage' or 'fixed'
    annual_increment_value: % or EUR amount
    promotion_salary_increase_pct: salary bump % when promoted to this level
    """
    __tablename__ = "title"
    __table_args__ = (
        UniqueConstraint("organization_id", "name", name="uq_title_org_name"),
    )

    id                           = Column(Integer, primary_key=True, autoincrement=True)
    organization_id              = Column(Integer, ForeignKey("organization.id"), nullable=False, default=1, server_default="1", index=True)
    name                         = Column(String(50), nullable=False)                # "L7", "L6"...
    label                        = Column(String(100), nullable=False)               # "Entry Level"
    degree_requirement           = Column(
        Enum("BSc", "MSc", "PhD", "any", name="degree_enum"),
        nullable=False, default="any"
    )
    base_salary_min              = Column(Float, nullable=False, default=2000.0)
    base_salary_max              = Column(Float, nullable=False, default=3000.0)
    currency                     = Column(String(10), nullable=False, default="EUR")
    annual_increment_type        = Column(
        Enum("percentage", "fixed", name="increment_type_enum"),
        nullable=False, default="percentage"
    )
    annual_increment_value       = Column(Float, nullable=False, default=3.0)  # 3% or 150 EUR
    promotion_salary_increase_pct = Column(Float, nullable=False, default=15.0)  # % on promotion
    created_at                   = Column(DateTime, default=utc_now)
    updated_at                   = Column(DateTime, default=utc_now, onupdate=utc_now)

    employees              = relationship("Employee", back_populates="title")
    promotion_rules_from   = relationship("PromotionRule", foreign_keys="PromotionRule.from_title_id", back_populates="from_title")
    promotion_rules_to     = relationship("PromotionRule", foreign_keys="PromotionRule.to_title_id", back_populates="to_title")

    def __repr__(self):
        return f"<Title {self.name}>"


# 3. Employee: core record
class Employee(Base):
    """
    Core employee record. Employees are data subjects only; they do not log in.
    Two layers of visibility:
      - Admin sees everything
      - HR Officer sees work-facing fields only
    Employee can only edit: profile_picture, linkedin_url, status
    Everything else requires admin action.
    
    annual_increment_last_applied: date of last approved salary increment
    salary_increment_approved: whether current year's increment has been applied
    """
    __tablename__ = "employee"
    __table_args__ = (
        UniqueConstraint("organization_id", "employee_id", name="uq_employee_org_employee_id"),
    )

    id              = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(Integer, ForeignKey("organization.id"), nullable=False, default=1, server_default="1", index=True)
    employee_id     = Column(String(20), nullable=False)  # "EMP-1001"

    # Personal data: admin only
    first_name      = Column(String(100), nullable=False)
    last_name       = Column(String(100), nullable=False)
    date_of_birth   = Column(DateTime, nullable=True)
    phone           = Column(String(50), nullable=True)
    personal_email  = Column(String(255), nullable=True)
    address         = Column(Text, nullable=True)
    degree          = Column(
        Enum("BSc", "MSc", "PhD", "Other", name="emp_degree_enum"),
        nullable=False
    )

    # Work-facing data: HR Officer can see
    work_email      = Column(String(255), nullable=True)
    work_phone      = Column(String(50), nullable=True)
    position        = Column(String(255), nullable=False)
    join_date       = Column(DateTime, nullable=False)
    base_salary     = Column(Float, nullable=False)
    status          = Column(
        Enum("active", "inactive", "on_leave", "terminated", name="emp_status_enum"),
        nullable=False, default="active"
    )

    # Annual increment tracking
    annual_increment_last_applied = Column(DateTime, nullable=True)

    # Employee-editable
    profile_picture = Column(String(500), nullable=True)
    linkedin_url    = Column(String(500), nullable=True)

    # FK relationships
    org_unit_id     = Column(Integer, ForeignKey("org_unit.id"), nullable=True)
    title_id        = Column(Integer, ForeignKey("title.id"), nullable=False)
    reports_to_id   = Column(Integer, ForeignKey("employee.id"), nullable=True)

    created_at      = Column(DateTime, default=utc_now)
    updated_at      = Column(DateTime, default=utc_now, onupdate=utc_now)

    org_unit     = relationship("OrgUnit", foreign_keys=[org_unit_id], back_populates="employees")
    title        = relationship("Title", back_populates="employees")
    reports_to   = relationship("Employee", remote_side=[id])
    promotions   = relationship("PromotionHistory", back_populates="employee", order_by="PromotionHistory.promoted_at")
    commendations = relationship("Commendation", secondary="commendation_employee", back_populates="employees")
    sanctions    = relationship("Sanction", back_populates="employee")
    salary_increments = relationship("SalaryIncrementHistory", back_populates="employee")
    performance_scores = relationship("PerformanceScore", back_populates="employee", order_by="PerformanceScore.evaluation_date.desc()")

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def __repr__(self):
        return f"<Employee {self.employee_id} - {self.full_name}>"


# 4. PromotionRule: configurable race track
class PromotionRule(Base):
    """
    One row per level transition (for example, L7 to L6).
    base_months: starting point for the promotion race
    Commendations and sanctions are OPTIONAL modifiers applied on top.
    After promotion, the clock resets; there is no carryover.
    """
    __tablename__ = "promotion_rule"
    __table_args__ = (
        UniqueConstraint(
            "organization_id", "from_title_id", "to_title_id",
            name="uq_promotion_rule_org_transition",
        ),
    )

    id             = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(Integer, ForeignKey("organization.id"), nullable=False, default=1, server_default="1", index=True)
    from_title_id  = Column(Integer, ForeignKey("title.id"), nullable=False)
    to_title_id    = Column(Integer, ForeignKey("title.id"), nullable=False)
    base_months    = Column(Integer, nullable=False, default=36)  # base race duration
    is_active      = Column(Boolean, default=True)
    created_at     = Column(DateTime, default=utc_now)
    updated_at     = Column(DateTime, default=utc_now, onupdate=utc_now)

    from_title = relationship("Title", foreign_keys=[from_title_id], back_populates="promotion_rules_from")
    to_title   = relationship("Title", foreign_keys=[to_title_id], back_populates="promotion_rules_to")

    def __repr__(self):
        return f"<PromotionRule {self.from_title_id}->{self.to_title_id} base={self.base_months}mo>"


# 5. PromotionHistory: every promotion ever
class PromotionHistory(Base):
    """
    Every promotion applied. Immutable after creation.
    basis: time_based (hit base_months), accelerated (commendations reduced timeline), 
           or admin_override.
    months_at_promotion: actual months taken (for audit/analytics)
    """
    __tablename__ = "promotion_history"

    id              = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(Integer, ForeignKey("organization.id"), nullable=False, default=1, server_default="1", index=True)
    employee_id     = Column(Integer, ForeignKey("employee.id"), nullable=False)
    from_title_id   = Column(Integer, ForeignKey("title.id"), nullable=False)
    to_title_id     = Column(Integer, ForeignKey("title.id"), nullable=False)
    approved_by_id  = Column(Integer, ForeignKey("system_user.id"), nullable=False)
    basis           = Column(
        Enum("time_based", "accelerated", "admin_override", name="promo_basis_enum"),
        nullable=False
    )
    months_taken    = Column(Integer, nullable=True)  # actual months in role before promotion
    notes           = Column(Text, nullable=True)
    promoted_at     = Column(DateTime, default=utc_now)

    employee    = relationship("Employee", back_populates="promotions")
    from_title  = relationship("Title", foreign_keys=[from_title_id])
    to_title    = relationship("Title", foreign_keys=[to_title_id])
    approved_by = relationship("SystemUser")

    def __repr__(self):
        return f"<PromotionHistory emp={self.employee_id} {self.from_title_id}->{self.to_title_id}>"


# 6. Commendation: team or individual award
class Commendation(Base):
    """
    One commendation can apply to multiple employees (bulk team award).
    category: 1, 2, or 3 maps to -1, -3, or -6 months off the promotion race.
    Max 3 commendations per employee per role, enforced in business logic.
    commendation_ref: unique human-readable ID e.g. "COM-2026-0418-001"
    """
    __tablename__ = "commendation"
    __table_args__ = (
        UniqueConstraint(
            "organization_id", "commendation_ref",
            name="uq_commendation_org_ref",
        ),
    )

    id              = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(Integer, ForeignKey("organization.id"), nullable=False, default=1, server_default="1", index=True)
    commendation_ref = Column(String(30), nullable=False)  # "COM-2026-0418-001"
    title           = Column(String(255), nullable=False)
    description     = Column(Text, nullable=True)
    category        = Column(Integer, nullable=False)  # 1, 2, or 3
    months_impact   = Column(Integer, nullable=False)  # -1, -3, or -6
    is_team_award   = Column(Boolean, default=False)
    issued_by_id    = Column(Integer, ForeignKey("system_user.id"), nullable=False)
    issued_at       = Column(DateTime, default=utc_now)

    issued_by = relationship("SystemUser")
    employees = relationship("Employee", secondary="commendation_employee", back_populates="commendations")

    def __repr__(self):
        return f"<Commendation {self.commendation_ref} Cat{self.category}>"


# Junction: commendation and employee
class CommendationEmployee(Base):
    """One commendation can apply to many employees."""
    __tablename__ = "commendation_employee"

    commendation_id = Column(Integer, ForeignKey("commendation.id"), primary_key=True)
    employee_id     = Column(Integer, ForeignKey("employee.id"), primary_key=True)


# 7. Sanction: disciplinary action
class Sanction(Base):
    """
    Disciplinary sanction. Duration is in MONTHS (1-12), not days.
    sanction_ref: unique human-readable ID e.g. "SAN-2026-0418-001"
    delay_months: how many months this adds to the employee's promotion race.
    is_resolved: when marked resolved by admin.
    """
    __tablename__ = "sanction"
    __table_args__ = (
        UniqueConstraint("organization_id", "sanction_ref", name="uq_sanction_org_ref"),
    )

    id           = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(Integer, ForeignKey("organization.id"), nullable=False, default=1, server_default="1", index=True)
    sanction_ref = Column(String(30), nullable=False)  # "SAN-2026-0418-001"
    employee_id  = Column(Integer, ForeignKey("employee.id"), nullable=False)
    sanction_type = Column(
        Enum("verbal_warning", "written_warning", "suspension", "final_warning", name="sanction_type_enum"),
        nullable=False
    )
    reason        = Column(Text, nullable=False)
    delay_months  = Column(Integer, nullable=False)  # 1-12 months added to promotion race
    issued_by_id  = Column(Integer, ForeignKey("system_user.id"), nullable=False)
    issued_at     = Column(DateTime, default=utc_now)
    resolved_at   = Column(DateTime, nullable=True)
    is_resolved   = Column(Boolean, default=False)

    employee  = relationship("Employee", back_populates="sanctions")
    issued_by = relationship("SystemUser")

    def __repr__(self):
        return f"<Sanction {self.sanction_ref} +{self.delay_months}mo>"


# 8. SalaryIncrementHistory: annual increments
class SalaryIncrementHistory(Base):
    """
    Records every manual annual salary increment approved by admin.
    Separate from promotion entirely.
    salary_before / salary_after: for audit trail.
    increment_type: 'percentage' or 'fixed', copied from Title config at approval time.
    increment_value: the actual % or amount applied.
    """
    __tablename__ = "salary_increment_history"

    id              = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(Integer, ForeignKey("organization.id"), nullable=False, default=1, server_default="1", index=True)
    employee_id     = Column(Integer, ForeignKey("employee.id"), nullable=False)
    approved_by_id  = Column(Integer, ForeignKey("system_user.id"), nullable=False)
    salary_before   = Column(Float, nullable=False)
    salary_after    = Column(Float, nullable=False)
    increment_type  = Column(
        Enum("percentage", "fixed", name="salary_inc_type_enum"),
        nullable=False
    )
    increment_value = Column(Float, nullable=False)
    applied_at      = Column(DateTime, default=utc_now)
    notes           = Column(Text, nullable=True)

    employee    = relationship("Employee", back_populates="salary_increments")
    approved_by = relationship("SystemUser")

    def __repr__(self):
        return f"<SalaryIncrement emp={self.employee_id} {self.salary_before}->{self.salary_after}>"


# 9. PerformanceScore: performance review history
class PerformanceScore(Base):
    """
    Performance review record.
    Stores a compact review history that can support promotion eligibility,
    HR review, and later anomaly detection.
    """
    __tablename__ = "performance_score"

    id              = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(Integer, ForeignKey("organization.id"), nullable=False, default=1, server_default="1", index=True)
    employee_id     = Column(Integer, ForeignKey("employee.id"), nullable=False)
    evaluator_id    = Column(Integer, ForeignKey("system_user.id"), nullable=False)
    score           = Column(Float, nullable=False)
    max_score       = Column(Float, nullable=False, default=100.0)
    review_type     = Column(String(50), nullable=False, default="annual")
    review_period   = Column(String(100), nullable=True)
    goal_score      = Column(Float, nullable=True)
    competency_score = Column(Float, nullable=True)
    conduct_score   = Column(Float, nullable=True)
    teamwork_score  = Column(Float, nullable=True)
    evaluation_date = Column(DateTime, nullable=False, default=utc_now)
    notes           = Column(Text, nullable=True)
    created_at      = Column(DateTime, default=utc_now)
    updated_at      = Column(DateTime, default=utc_now, onupdate=utc_now)

    employee  = relationship("Employee", back_populates="performance_scores")
    evaluator = relationship("SystemUser")

    @property
    def percentage(self):
        return round((self.score / self.max_score) * 100, 2) if self.max_score else 0.0

    def __repr__(self):
        return f"<PerformanceScore emp={self.employee_id} {self.score}/{self.max_score}>"


# 10. AuditLog: immutable activity trail
class AuditLog(Base):
    """
    Every admin/HR action is logged automatically.
    Covers: who, what, when, before/after values (JSON snapshots).
    Logs cannot be deleted or modified.
    action examples: "employee.create", "promotion.approve", "sanction.issue"
    """
    __tablename__ = "audit_log"
    __table_args__ = (Index("ix_audit_log_tenant_time", "organization_id", "performed_at", "id"),)

    id              = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(Integer, ForeignKey("organization.id"), nullable=False, default=1, server_default="1", index=True)
    performed_by_id = Column(Integer, ForeignKey("system_user.id"), nullable=True)
    performed_by_username = Column(String(100), nullable=True)
    performed_by_name = Column(String(255), nullable=True)
    action          = Column(String(100), nullable=False)
    target_table    = Column(String(100), nullable=True)
    target_id       = Column(Integer, nullable=True)
    description     = Column(Text, nullable=True)
    before_value    = Column(Text, nullable=True)  # JSON
    after_value     = Column(Text, nullable=True)  # JSON
    performed_at    = Column(DateTime, default=utc_now)

    performed_by = relationship("SystemUser")

    def __repr__(self):
        return f"<AuditLog {self.action} at {self.performed_at}>"


# 11. SystemUser: Admin and HR Officer only
class SystemUser(Base):
    """
    Only two roles: admin and hr_officer.
    Employees do not have system accounts; they are data subjects only.
    language preference is per-session, not stored here.
    """
    __tablename__ = quoted_name("system_user", True)
    __table_args__ = (
        UniqueConstraint("organization_id", "username", name="uq_system_user_org_username"),
    )

    id            = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(Integer, ForeignKey("organization.id"), nullable=False, default=1, server_default="1", index=True)
    auth_user_id  = Column(Uuid(as_uuid=False), nullable=True, unique=True, index=True)
    username      = Column(String(100), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role          = Column(
        Enum("admin", "hr_officer", "superadmin", name="role_enum"),
        nullable=False
    )
    full_name     = Column(String(255), nullable=False)
    is_active     = Column(Boolean, default=True)
    created_at    = Column(DateTime, default=utc_now)
    last_login    = Column(DateTime, nullable=True)

    def __repr__(self):
        return f"<SystemUser {self.username} ({self.role})>"
