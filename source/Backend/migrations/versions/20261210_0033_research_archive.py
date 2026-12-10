"""Add the durable, read-only V38.10 research candle archive."""
from alembic import op
import sqlalchemy as sa


revision = "20261210_0033"
down_revision = "20261210_0032"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "research_archive_candles_v389",
        sa.Column("symbol", sa.String(16), nullable=False),
        sa.Column("timeframe", sa.String(8), nullable=False),
        sa.Column("candle_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open_price", sa.Float(), nullable=False),
        sa.Column("high_price", sa.Float(), nullable=False),
        sa.Column("low_price", sa.Float(), nullable=False),
        sa.Column("close_price", sa.Float(), nullable=False),
        sa.Column("volume", sa.Float(), nullable=True),
        sa.Column("source", sa.String(32), nullable=False, server_default="ctrader_v38_9"),
        sa.PrimaryKeyConstraint("symbol", "timeframe", "candle_timestamp", name="pk_research_archive_candles_v389"),
        if_not_exists=True,
    )
    op.create_table(
        "research_archive_manifest_v389",
        sa.Column("artifact", sa.String(64), primary_key=True),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("row_count", sa.BigInteger(), nullable=False),
        sa.Column("first_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("compressed_bytes", sa.BigInteger(), nullable=False),
        sa.Column("uncompressed_bytes", sa.BigInteger(), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        if_not_exists=True,
    )


def downgrade():
    op.drop_table("research_archive_manifest_v389")
    op.drop_table("research_archive_candles_v389")
