"""Persist owner-scoped certification and replay jobs."""
from alembic import op
import sqlalchemy as sa


revision = "20261210_0034"
down_revision = "20261210_0033"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "personal_research_jobs_v1",
        sa.Column("job_id", sa.String(36), primary_key=True),
        sa.Column("job_type", sa.String(48), nullable=False),
        sa.Column("owner_id", sa.String(128), nullable=False),
        sa.Column("dedupe_key", sa.String(128), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("progress", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("stage", sa.String(128), nullable=False, server_default="queued"),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column("result_json", sa.Text(), nullable=True),
        sa.Column("result_id", sa.String(128), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True,
    )
    op.create_index("ix_personal_research_jobs_owner", "personal_research_jobs_v1", ["owner_id", "created_at"], if_not_exists=True)
    op.create_index("ix_personal_research_jobs_result", "personal_research_jobs_v1", ["result_id"], if_not_exists=True)


def downgrade():
    op.drop_index("ix_personal_research_jobs_result", table_name="personal_research_jobs_v1")
    op.drop_index("ix_personal_research_jobs_owner", table_name="personal_research_jobs_v1")
    op.drop_table("personal_research_jobs_v1")

