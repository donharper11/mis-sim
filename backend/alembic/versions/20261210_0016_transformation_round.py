"""P2: section-wide transformation model state (design/14).

Revision ID: 20261210_0016
Revises: 20261210_0015
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261210_0016"
down_revision = "20261210_0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "transformation_round_v1",
        sa.Column("instance_id", sa.Integer(), sa.ForeignKey("simulation_instance.instance_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("round", sa.Integer(), primary_key=True),
        sa.Column("pack_digest", sa.String(64), nullable=False),
        sa.Column("state", sa.JSON(), nullable=False),
        sa.Column("results", sa.JSON(), nullable=False),
        sa.Column("state_digest", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("round >= 1", name="ck_transformation_round_v1_round"),
    )


def downgrade() -> None:
    op.drop_table("transformation_round_v1")
