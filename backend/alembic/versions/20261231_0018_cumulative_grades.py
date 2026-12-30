"""Default new grade settings to average. Preserve existing instructor choices."""

import sqlalchemy as sa
from alembic import op

revision = "20261231_0018"
down_revision = "20261230_0017"
branch_labels = None
depends_on = None


def _default(mode):
    with op.batch_alter_table("grade_config") as batch:
        batch.alter_column(
            "rounds_mode", existing_type=sa.String(16), existing_nullable=False,
            server_default=mode,
        )


def upgrade():
    _default("average")


def downgrade():
    _default("final")
