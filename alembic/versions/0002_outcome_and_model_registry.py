"""Add delayed ground-truth outcome columns to prediction_records.

Revision ID: 0002_outcome_and_model_registry
Revises: 0001_initial_schema
Create Date: 2026-12-06
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "0002_outcome_and_model_registry"
down_revision: Union[str, Sequence[str], None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("prediction_records", sa.Column("actual_churn", sa.String(length=8), nullable=True))
    op.add_column(
        "prediction_records",
        sa.Column("outcome_recorded_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("prediction_records", "outcome_recorded_at")
    op.drop_column("prediction_records", "actual_churn")
