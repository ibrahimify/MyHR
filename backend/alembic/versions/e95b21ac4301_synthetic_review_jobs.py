"""Tenant-scoped synthetic demonstration jobs.

Revision ID: e95b21ac4301
Revises: d8a4c26a95f7
"""
from alembic import op
import sqlalchemy as sa

revision = "e95b21ac4301"
down_revision = "d8a4c26a95f7"
branch_labels = None
depends_on = None


def upgrade():
    users = sa.Table(sa.sql.quoted_name("system_user", True), sa.MetaData(), sa.Column("id", sa.Integer(), primary_key=True))
    op.create_table("synthetic_review_job",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organization.id"), nullable=False),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey(users.c.id), nullable=False),
        sa.Column("scenario_index", sa.Integer(), nullable=False),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("progress", sa.Integer(), nullable=False),
        sa.Column("stage", sa.String(32), nullable=False),
        sa.Column("lease_token", sa.String(36)),
        sa.Column("result_json", sa.Text()), sa.Column("error", sa.String(255)),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False))
    op.create_index("ix_synthetic_review_tenant_created", "synthetic_review_job", ["organization_id", "created_at", "id"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute("REVOKE ALL ON synthetic_review_job FROM anon, authenticated, PUBLIC")
        op.execute("GRANT SELECT, INSERT, UPDATE ON synthetic_review_job TO myhr_api")
        op.execute("ALTER TABLE synthetic_review_job ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE synthetic_review_job FORCE ROW LEVEL SECURITY")
        predicate = "organization_id = NULLIF(current_setting('request.jwt.claims', true)::jsonb ->> 'organization_id', '')::integer"
        op.execute(f"CREATE POLICY myhr_tenant_access ON synthetic_review_job FOR ALL TO myhr_api USING ({predicate}) WITH CHECK ({predicate})")


def downgrade():
    op.drop_table("synthetic_review_job")
