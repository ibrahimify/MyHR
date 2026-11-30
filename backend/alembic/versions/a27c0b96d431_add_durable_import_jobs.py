"""Add durable tenant-scoped import jobs.

Revision ID: a27c0b96d431
Revises: 7d85d8f90680
"""
from alembic import op
import sqlalchemy as sa

revision = "a27c0b96d431"
down_revision = "7d85d8f90680"
branch_labels = None
depends_on = None


def upgrade():
    users = sa.Table(sa.sql.quoted_name("system_user", True), sa.MetaData(), sa.Column("id", sa.Integer(), primary_key=True))
    op.create_table("import_job",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organization.id"), nullable=False),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey(users.c.id), nullable=False),
        sa.Column("idempotency_key", sa.String(36), nullable=False),
        sa.Column("request_digest", sa.String(64), nullable=False),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column("processed", sa.Integer(), nullable=False),
        sa.Column("succeeded", sa.Integer(), nullable=False),
        sa.Column("failed", sa.Integer(), nullable=False),
        sa.Column("rows_json", sa.Text(), nullable=False),
        sa.Column("results_json", sa.Text(), nullable=False),
        sa.Column("error", sa.String(255)),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("organization_id", "idempotency_key", name="uq_import_job_org_key"))
    op.create_index("ix_import_job_organization_id", "import_job", ["organization_id"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute("REVOKE ALL ON import_job FROM anon, authenticated, PUBLIC")
        op.execute("GRANT SELECT, INSERT, UPDATE ON import_job TO myhr_api")
        op.execute("ALTER TABLE import_job ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE import_job FORCE ROW LEVEL SECURITY")
        predicate = "organization_id = NULLIF(current_setting('request.jwt.claims', true)::jsonb ->> 'organization_id', '')::integer"
        op.execute(f"CREATE POLICY myhr_tenant_access ON import_job FOR ALL TO myhr_api USING ({predicate}) WITH CHECK ({predicate})")


def downgrade():
    op.drop_table("import_job")
