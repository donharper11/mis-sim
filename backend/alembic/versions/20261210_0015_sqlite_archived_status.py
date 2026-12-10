"""Let a migrated SQLite database store simulation_instance status 'archived'.

Revision ID: 20261210_0015
Revises: 20261209_0014

Revision 0010 widened ck_simulation_instance_status on PostgreSQL only, so a
SQLite database upgraded through that revision still rejects 'archived'.
This revision reads the live table and replaces that one named check. It does
not rebuild the table from the current ORM model. PostgreSQL already has the
five-value check: this revision verifies that and does not rewrite it.

Downgrade is a no-op on both engines. The repaired check matches the ORM and
the PostgreSQL schema that 0013 already had. It does not restore the old
four-value check. Rows with status 'archived' stay archived. Downgrading
0010 on PostgreSQL is a separate, narrower change and is not made safe here.
"""

from __future__ import annotations

from contextlib import contextmanager

import sqlalchemy as sa
from alembic import op

revision = "20261210_0015"
down_revision = "20261209_0014"
branch_labels = None
depends_on = None

_NAME = "ck_simulation_instance_status"
_FOUR = (
    "CONSTRAINT ck_simulation_instance_status CHECK "
    "(status IN ('setup', 'active', 'paused', 'completed'))"
)
_FIVE = (
    "CONSTRAINT ck_simulation_instance_status CHECK "
    "(status IN ('setup', 'active', 'paused', 'completed', 'archived'))"
)
_ALLOWED = ("setup", "active", "paused", "completed", "archived")


def upgrade() -> None:
    if op.get_context().as_sql:
        raise RuntimeError(
            "The archived-status repair inspects the live check and the stored "
            "statuses, so it cannot generate offline SQL"
        )
    bind = op.get_bind()
    kind = _constraint_kind(bind)
    if kind == "five":
        return
    if kind != "four" or bind.dialect.name != "sqlite":
        raise RuntimeError(
            "Archive check preflight failed: ck_simulation_instance_status is "
            f"{kind}; no rows changed"
        )
    _require_known_statuses(bind)
    with _sqlite_fk_off(bind):
        _rebuild_sqlite_status_check(bind)


def downgrade() -> None:
    """Keep the five-value check. See the module note."""


def _constraint_kind(bind) -> str:
    if bind.dialect.name == "sqlite":
        sql = bind.execute(
            sa.text("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'simulation_instance'")
        ).scalar()
        if not sql or _NAME not in sql:
            return "missing"
        has_five = _FIVE in sql
        has_four = _FOUR in sql
        if has_five and not has_four and sql.count(_FIVE) == 1:
            return "five"
        if has_four and not has_five and sql.count(_FOUR) == 1:
            return "four"
        return "unexpected"
    if bind.dialect.name == "postgresql":
        definition = bind.execute(
            sa.text(
                "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
                "WHERE conname = :name AND conrelid = 'simulation_instance'::regclass"
            ),
            {"name": _NAME},
        ).scalar()
        if definition is None:
            return "missing"
        values = _quoted(definition)
        if values == _ALLOWED and "status" in definition.lower():
            return "five"
        return "unexpected"
    return "unsupported"


def _quoted(definition: str) -> tuple[str, ...]:
    values = []
    reading = False
    current = []
    for character in definition:
        if character == "'":
            if reading:
                values.append("".join(current))
                current = []
            reading = not reading
            continue
        if reading:
            current.append(character)
    return tuple(values)


def _require_known_statuses(bind) -> None:
    found = set(bind.execute(sa.text("SELECT DISTINCT status FROM simulation_instance")).scalars())
    unknown = sorted(str(status) for status in found if status not in _ALLOWED)
    if unknown:
        raise RuntimeError(
            "Archive check preflight failed: stored statuses "
            f"{unknown} are outside the five-value vocabulary; no rows changed"
        )


@contextmanager
def _sqlite_fk_off(bind):
    """Turn SQLite foreign keys off outside a transaction, then restore them."""
    with op.get_context().autocommit_block():
        bind.exec_driver_sql("PRAGMA foreign_keys=OFF")
        if bind.exec_driver_sql("PRAGMA foreign_keys").scalar() != 0:
            raise RuntimeError("Archive check repair could not turn SQLite foreign keys off; no table was rebuilt")
    try:
        yield
    finally:
        with op.get_context().autocommit_block():
            bind.exec_driver_sql("PRAGMA foreign_keys=ON")
            if bind.exec_driver_sql("PRAGMA foreign_keys").scalar() != 1:
                raise RuntimeError("Archive check repair could not turn SQLite foreign keys back on")
            violations = bind.exec_driver_sql("PRAGMA foreign_key_check").fetchmany(5)
            if violations:
                raise RuntimeError(f"Archive check repair left foreign-key violations: {violations}")


def _rebuild_sqlite_status_check(bind) -> None:
    """Copy the live table under a new name, then swap it into place.

    Renaming the original first would make SQLite retarget every child foreign
    key at that temporary name. The copy is created beside it, the original is
    dropped while foreign keys are off, and the copy takes the original name.
    """
    sql = bind.execute(
        sa.text("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'simulation_instance'")
    ).scalar()
    if sql.count(_FOUR) != 1 or not sql.startswith("CREATE TABLE simulation_instance "):
        raise RuntimeError("Archive check preflight failed: the four-value check was not found once; no rows changed")
    temporary = "simulation_instance_status_check_new"
    new_sql = sql.replace("CREATE TABLE simulation_instance ", f"CREATE TABLE {temporary} ", 1).replace(_FOUR, _FIVE, 1)
    indexes = list(
        bind.execute(
            sa.text(
                "SELECT sql FROM sqlite_master WHERE type = 'index' "
                "AND tbl_name = 'simulation_instance' AND sql IS NOT NULL"
            )
        ).scalars()
    )
    bind.exec_driver_sql(new_sql)
    try:
        bind.exec_driver_sql(f"INSERT INTO {temporary} SELECT * FROM simulation_instance")
    except Exception:
        bind.exec_driver_sql(f"DROP TABLE {temporary}")
        raise
    bind.exec_driver_sql("DROP TABLE simulation_instance")
    bind.exec_driver_sql(f"ALTER TABLE {temporary} RENAME TO simulation_instance")
    for index_sql in indexes:
        bind.exec_driver_sql(index_sql)
