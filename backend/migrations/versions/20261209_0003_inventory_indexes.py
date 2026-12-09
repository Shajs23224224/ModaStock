"""Indexes for filtered movement history and reconciliation."""
from alembic import op

revision = "20261209_0003"
down_revision = "20261209_0002"
branch_labels = None
depends_on = None

def upgrade():
    op.create_index("ix_movements_created_at", "inventory_movements", ["created_at"])
    op.create_index("ix_movements_variant_created", "inventory_movements", ["variant_id", "created_at"])
    op.create_index("ix_movements_user_created", "inventory_movements", ["user_id", "created_at"])

def downgrade():
    op.drop_index("ix_movements_user_created", table_name="inventory_movements")
    op.drop_index("ix_movements_variant_created", table_name="inventory_movements")
    op.drop_index("ix_movements_created_at", table_name="inventory_movements")
