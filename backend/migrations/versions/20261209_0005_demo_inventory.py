"""Identify accounts with a private demonstration inventory."""
import sqlalchemy as sa
from alembic import op

revision = "20261209_0005"
down_revision = "20261209_0004"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("private_demo", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade():
    op.drop_column("users", "private_demo")
