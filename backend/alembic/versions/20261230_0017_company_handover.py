"""Persist the operating year before round one."""

import sqlalchemy as sa
from alembic import op

revision = "20261230_0017"
down_revision = "20261210_0016"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "company_handover",
        sa.Column(
            "instance_id",
            sa.Integer(),
            sa.ForeignKey("simulation_instance.instance_id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("pack_digest", sa.String(64), nullable=False),
        sa.Column("state", sa.JSON(), nullable=False),
        sa.Column("records", sa.JSON(), nullable=False),
    )


def downgrade():
    op.drop_table("company_handover")
