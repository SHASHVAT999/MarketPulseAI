"""Add index on reasoning_runs.status for stats queries.

Revision ID: a3b2c1d0e9f8
Revises: 401492bd4371
Create Date: 2026-07-04 01:30:00.000000
"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "a3b2c1d0e9f8"
down_revision = "401492bd4371"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_reasoning_runs_status", "reasoning_runs", ["status"])


def downgrade() -> None:
    op.drop_index("ix_reasoning_runs_status", table_name="reasoning_runs")
