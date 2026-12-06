"""add candidate cross functional declarations

Revision ID: 8ba2f83be565
Revises: e2f3a4b5c6d7
Create Date: 2026-12-05 21:54:54.430286

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8ba2f83be565'
down_revision: Union[str, Sequence[str], None] = 'e2f3a4b5c6d7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the candidate cross-functional declarations table."""
    op.create_table(
        "candidate_cross_functional_declarations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("candidate_id", sa.Integer(), nullable=False),
        sa.Column("situation_response", sa.Text(), nullable=False),
        sa.Column("collaboration_response", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["candidate_profiles.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "candidate_id",
            name="uq_candidate_cross_functional_declarations_candidate_id",
        ),
    )


def downgrade() -> None:
    """Drop the candidate cross-functional declarations table."""
    op.drop_table("candidate_cross_functional_declarations")
