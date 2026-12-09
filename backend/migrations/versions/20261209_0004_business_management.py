"""Per-user stock alert read state and indexes for business reporting."""
from alembic import op
import sqlalchemy as sa

revision = "20261209_0004"
down_revision = "20261209_0003"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("stock_alert_reads",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("variant_id", sa.Uuid(), sa.ForeignKey("product_variants.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("seen_quantity", sa.Integer(),nullable=False),
        sa.Column("seen_minimum", sa.Integer(),nullable=False),
        sa.Column("seen_balance_updated_at", sa.DateTime(timezone=True),nullable=False))
    op.create_index("ix_movements_supplier_created", "inventory_movements", ["supplier_id","created_at"])
    op.create_index("ix_audit_events_created", "audit_events", ["created_at"])
    op.create_index("ix_audit_events_actor_created", "audit_events", ["user_id","created_at"])

def downgrade():
    op.drop_index("ix_audit_events_actor_created",table_name="audit_events")
    op.drop_index("ix_audit_events_created",table_name="audit_events")
    op.drop_index("ix_movements_supplier_created",table_name="inventory_movements")
    op.drop_table("stock_alert_reads")
