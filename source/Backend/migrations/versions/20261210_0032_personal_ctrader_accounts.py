"""Add durable single-owner cTrader account registry."""
from alembic import op
import sqlalchemy as sa

revision = "20261210_0032"
down_revision = "20261010_0031"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "personal_ctrader_accounts",
        sa.Column("account_id", sa.String(length=100), nullable=False),
        sa.Column("environment", sa.String(length=10), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("forgotten", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_by", sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint("account_id", "environment"),
    )


def downgrade():
    op.drop_table("personal_ctrader_accounts")
