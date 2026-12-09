"""Per-student progress in learning views (process walks).

Revision ID: 20261209_0014
Revises: 20261006_0013
"""
from alembic import op
import sqlalchemy as sa

revision = "20261209_0014"
down_revision = "20261006_0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "learning_progress",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False),
        sa.Column("instance_id", sa.Integer(), sa.ForeignKey("simulation_instance.instance_id", ondelete="CASCADE"), nullable=False),
        sa.Column("item", sa.String(64), nullable=False),
        sa.Column("state", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "instance_id", "item", name="uq_learning_progress_item"),
    )
    op.create_index("ix_learning_progress_user_id", "learning_progress", ["user_id"])
    op.create_index("ix_learning_progress_instance_id", "learning_progress", ["instance_id"])


def downgrade() -> None:
    op.drop_index("ix_learning_progress_instance_id", table_name="learning_progress")
    op.drop_index("ix_learning_progress_user_id", table_name="learning_progress")
    op.drop_table("learning_progress")
