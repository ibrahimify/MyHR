"""Tenant organization settings with independent RLS.

Revision ID: c7204a619e32
Revises: b6d7038f0b51
"""
from alembic import op
import sqlalchemy as sa

revision = "c7204a619e32"
down_revision = "b6d7038f0b51"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("organization_settings",
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organization.id"), primary_key=True),
        sa.Column("subtitle", sa.String(255), nullable=False),
        sa.Column("address", sa.String(1000), nullable=False),
        sa.Column("fiscal_start", sa.String(5), nullable=False),
        sa.Column("timezone", sa.String(100), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False))
    if op.get_bind().dialect.name == "postgresql":
        op.execute("REVOKE ALL ON organization_settings FROM anon, authenticated, PUBLIC")
        op.execute("GRANT SELECT, INSERT, UPDATE ON organization_settings TO myhr_api")
        op.execute("ALTER TABLE organization_settings ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE organization_settings FORCE ROW LEVEL SECURITY")
        predicate = "organization_id = NULLIF(current_setting('request.jwt.claims', true)::jsonb ->> 'organization_id', '')::integer"
        op.execute(f"CREATE POLICY myhr_tenant_access ON organization_settings FOR ALL TO myhr_api USING ({predicate}) WITH CHECK ({predicate})")


def downgrade():
    op.drop_table("organization_settings")
