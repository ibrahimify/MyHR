"""Index durable dispatch and tenant job history.

Revision ID: b6d7038f0b51
Revises: a27c0b96d431
"""
from alembic import op

revision = "b6d7038f0b51"
down_revision = "a27c0b96d431"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index("ix_import_job_dispatch", "import_job", ["state", "updated_at"])
    op.create_index("ix_import_job_tenant_created", "import_job", ["organization_id", "created_at", "id"])


def downgrade():
    op.drop_index("ix_import_job_tenant_created", table_name="import_job")
    op.drop_index("ix_import_job_dispatch", table_name="import_job")
