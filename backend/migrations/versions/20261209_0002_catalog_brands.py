"""Add brands without modifying existing inventory records."""
from alembic import op
import sqlalchemy as sa

revision = "20261209_0002"
down_revision = "20261113_0001"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("brands",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False))
    op.add_column("products", sa.Column("brand_id", sa.Uuid(), nullable=True))
    op.create_foreign_key("fk_products_brand", "products", "brands", ["brand_id"], ["id"], ondelete="RESTRICT")
    op.create_index("ix_products_brand_id", "products", ["brand_id"])

def downgrade():
    op.drop_index("ix_products_brand_id", table_name="products")
    op.drop_constraint("fk_products_brand", "products", type_="foreignkey")
    op.drop_column("products", "brand_id")
    op.drop_table("brands")
