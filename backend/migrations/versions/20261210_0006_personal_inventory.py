"""Separate public registrations from staff provisioned for the shared store."""
import sqlalchemy as sa
from alembic import op

revision = "20261210_0006"
down_revision = "20261209_0005"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("personal_inventory", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.execute("""
        UPDATE users SET personal_inventory = true
        WHERE private_demo = false
          AND role_id IN (SELECT id FROM roles WHERE name = 'STAFF')
          AND NOT EXISTS (
              SELECT 1 FROM audit_events a WHERE a.entity_id = users.id
                AND a.entity_type = 'user' AND a.action = 'CREATE'
          )
    """)


def downgrade():
    op.drop_column("users", "personal_inventory")
