"""Platform organization lifecycle and consent-based bootstrap invitations.

Revision ID: f437a1d9e286
Revises: e95b21ac4301
"""
from alembic import op
import sqlalchemy as sa

revision = "f437a1d9e286"
down_revision = "e95b21ac4301"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("platform_organization_status",
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organization.id"), primary_key=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False))
    op.create_table("platform_invitation",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organization.id"), nullable=False),
        sa.Column("token_digest", sa.String(64), nullable=False, unique=True),
        sa.Column("email", sa.String(255), nullable=False), sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("issued_by", sa.String(36), nullable=False), sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("accepted_at", sa.DateTime()), sa.Column("revoked_at", sa.DateTime()),
        sa.Column("created_at", sa.DateTime(), nullable=False))
    op.create_index("ix_platform_invitation_organization_id", "platform_invitation", ["organization_id"])
    op.create_table("platform_audit",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("actor_subject", sa.String(36), nullable=False),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organization.id"), nullable=False),
        sa.Column("action", sa.String(64), nullable=False), sa.Column("detail", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False))
    op.create_index("ix_platform_audit_organization_id", "platform_audit", ["organization_id"])
    if op.get_bind().dialect.name == "postgresql":
        for table in ("platform_organization_status", "platform_invitation", "platform_audit"):
            op.execute(f"REVOKE ALL ON {table} FROM anon, authenticated, PUBLIC")
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute("GRANT SELECT ON platform_organization_status TO myhr_api")
        predicate = "organization_id = NULLIF(current_setting('request.jwt.claims', true)::jsonb ->> 'organization_id', '')::integer"
        op.execute(f"CREATE POLICY myhr_tenant_access ON platform_organization_status FOR SELECT TO myhr_api USING ({predicate})")


def downgrade():
    op.drop_table("platform_audit")
    op.drop_table("platform_invitation")
    op.drop_table("platform_organization_status")
