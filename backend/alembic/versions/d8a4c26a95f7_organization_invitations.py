"""One-use tenant invitations; only backend privileged session can redeem.

Revision ID: d8a4c26a95f7
Revises: c7204a619e32
"""
from alembic import op
import sqlalchemy as sa
revision = "d8a4c26a95f7"
down_revision = "c7204a619e32"
branch_labels = None
depends_on = None


def upgrade():
    users = sa.Table(sa.sql.quoted_name("system_user", True), sa.MetaData(), sa.Column("id", sa.Integer(), primary_key=True))
    op.create_table("organization_invitation",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organization.id"), nullable=False),
        sa.Column("token_digest", sa.String(64), nullable=False, unique=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("role", sa.Enum("admin", "hr_officer", name="invitation_role_enum"), nullable=False),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey(users.c.id), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("accepted_at", sa.DateTime()), sa.Column("revoked_at", sa.DateTime()),
        sa.Column("created_at", sa.DateTime(), nullable=False))
    op.create_index("ix_organization_invitation_organization_id", "organization_invitation", ["organization_id"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute("REVOKE ALL ON organization_invitation FROM anon, authenticated, PUBLIC")
        op.execute("GRANT SELECT, INSERT, UPDATE ON organization_invitation TO myhr_api")
        op.execute("ALTER TABLE organization_invitation ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE organization_invitation FORCE ROW LEVEL SECURITY")
        predicate = "organization_id = NULLIF(current_setting('request.jwt.claims', true)::jsonb ->> 'organization_id', '')::integer"
        op.execute(f"CREATE POLICY myhr_tenant_access ON organization_invitation FOR ALL TO myhr_api USING ({predicate}) WITH CHECK ({predicate})")


def downgrade():
    op.drop_table("organization_invitation")
    if op.get_bind().dialect.name == "postgresql": sa.Enum(name="invitation_role_enum").drop(op.get_bind(), checkfirst=True)
