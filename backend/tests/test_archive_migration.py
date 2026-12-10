"""A SQLite database migrated through 0010 still rejects status 'archived'.

0015 widens that one named check on the live table. These tests migrate with
Alembic. They do not use create_all, which would hide the old check.
"""

import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.learning import LearningProgress
from app.models.platform import Course, Enrollment, Section, SimulationInstance, Team, User

BACKEND = Path(__file__).parents[1]
BEFORE = "20261209_0014"
AFTER = "20261210_0015"
FOUR = "CHECK (status IN ('setup', 'active', 'paused', 'completed'))"
FIVE = "CHECK (status IN ('setup', 'active', 'paused', 'completed', 'archived'))"
STATUSES = ("setup", "active", "paused", "completed", "archived")


def migrate(url, revision, direction="upgrade", success=True, sql=False):
    command = [sys.executable, "-m", "alembic", direction]
    if sql:
        command.append("--sql")
    command.append(revision)
    result = subprocess.run(
        command,
        cwd=BACKEND,
        env={**os.environ, "DATABASE_URL": str(url), "SECRET_KEY": "archive-migration-test-only"},
        capture_output=True,
        text=True,
        timeout=120,
    )
    if success:
        assert result.returncode == 0, result.stdout + result.stderr
    else:
        assert result.returncode != 0, result.stdout + result.stderr
    return result


def sqlite_database(tmp_path):
    filename = tmp_path / "archive.db"
    url = f"sqlite+aiosqlite:///{filename}"
    engine = create_engine(f"sqlite:///{filename}")

    @event.listens_for(engine, "connect")
    def enforce(dbapi, _):
        dbapi.execute("PRAGMA foreign_keys=ON")

    return engine, url


def seed(engine):
    with Session(engine) as session:
        instructor = User(name="Instructor", email="archive-instructor@example.test", role="instructor")
        student = User(name="Student", email="archive-student@example.test", role="student")
        session.add_all([instructor, student])
        session.flush()
        course = Course(
            course_code="archive",
            course_name="Archive",
            academic_year="2026",
            semester="A",
            instructor_id=instructor.id,
        )
        session.add(course)
        session.flush()
        for number, pack, status in (
            (1, "riverside_grocery", "setup"),
            (2, "quellis_energy", "completed"),
        ):
            session.add(Section(id=number, course_id=course.id, section_code=str(number), section_name=f"Section {number}"))
            session.flush()
            session.add(
                SimulationInstance(
                    instance_id=number,
                    section_id=number,
                    pack_key=pack,
                    pack_version="0.3.0" if number == 2 else "1.0.0",
                    pack_digest=("b" * 64) if number == 2 else ("a" * 64),
                    current_round=6 if number == 2 else 0,
                    total_rounds=6,
                    status=status,
                    settings={"pack": pack, "keep": number},
                    started_at=datetime(2026, 4, 7, tzinfo=timezone.utc) if number == 2 else None,
                    completed_at=datetime(2026, 6, 1, tzinfo=timezone.utc) if number == 2 else None,
                )
            )
            session.flush()
            session.add(Team(id=number, section_id=number, instance_id=number, name=f"Team {number}", created_by=instructor.id))
            session.flush()
        session.add(Enrollment(user_id=student.id, section_id=1, team_id=1, role="student"))
        session.add(LearningProgress(user_id=student.id, instance_id=2, item="walk.p2p", state={"checked": {"1": True}}))
        session.commit()
        course_id = course.id
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO host_platform "
                "(id, instance_id, team_id, platform_code, name, notes, platform_type, status, created_round, activated_round) "
                "VALUES (1, 2, 2, 'OP01', 'Line 2', 'keep these notes', 'on_prem', 'active', 1, 2)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO host_platform_member "
                "(id, instance_id, platform_id, asset_key, member_kind, assigned_round) "
                "VALUES (1, 2, 1, 'plc', 'component', 1)"
            )
        )
    return course_id


def create_sql(engine):
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'simulation_instance'")
        ).scalar()


def snapshot(engine):
    names = sorted(name for name in inspect(engine).get_table_names() if name != "alembic_version")
    with engine.connect() as connection:
        return {
            name: [dict(row) for row in connection.execute(text(f"SELECT * FROM {name} ORDER BY 1")).mappings()]
            for name in names
        }


def version(engine):
    with engine.connect() as connection:
        return connection.execute(text("SELECT version_num FROM alembic_version")).scalar()


def test_predecessor_sqlite_rejects_archived_and_the_repair_preserves_every_row(tmp_path):
    engine, url = sqlite_database(tmp_path)
    migrate(url, BEFORE)
    seed(engine)
    before = snapshot(engine)
    assert FOUR in create_sql(engine)
    assert FIVE not in create_sql(engine)
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(text("UPDATE simulation_instance SET status = 'archived' WHERE instance_id = 2"))

    migrate(url, AFTER)
    assert version(engine) == AFTER
    assert FIVE in create_sql(engine)
    assert create_sql(engine).count(FIVE) == 1
    after = snapshot(engine)
    assert after == before
    assert set(after) == set(before)
    with engine.begin() as connection:
        connection.execute(text("UPDATE simulation_instance SET status = 'archived' WHERE instance_id = 2"))
        connection.execute(
            text(
                "INSERT INTO section (id, course_id, section_code, section_name, max_teams, team_size_min, team_size_max, is_active) "
                "VALUES (3, :course, '3', 'Section 3', 8, 2, 6, 1)"
            ),
            {"course": before["course"][0]["id"]},
        )
        connection.execute(
            text(
                "INSERT INTO simulation_instance "
                "(section_id, pack_key, pack_version, current_round, total_rounds, status, settings) "
                "VALUES (3, 'fresh', '1', 0, 6, 'active', '{\"fresh\": true}')"
            )
        )
        new_id = connection.execute(text("SELECT instance_id FROM simulation_instance WHERE section_id = 3")).scalar()
    assert new_id not in (1, 2)
    for status in STATUSES:
        with engine.connect() as connection:
            transaction = connection.begin()
            connection.execute(
                text("UPDATE simulation_instance SET status = :status WHERE instance_id = 1"),
                {"status": status},
            )
            assert connection.execute(text("SELECT status FROM simulation_instance WHERE instance_id = 1")).scalar() == status
            transaction.rollback()
    for statement in (
        "UPDATE simulation_instance SET status = 'retired' WHERE instance_id = 1",
        "UPDATE simulation_instance SET status = NULL WHERE instance_id = 1",
        "UPDATE simulation_instance SET current_round = -1 WHERE instance_id = 1",
        "INSERT INTO simulation_instance (section_id, pack_key, pack_version, current_round, total_rounds, status, settings) "
        "VALUES (1, 'dup', '1', 0, 6, 'setup', '{}')",
        "INSERT INTO team (section_id, instance_id, name) VALUES (1, 999, 'missing')",
    ):
        with pytest.raises(IntegrityError), engine.begin() as connection:
            connection.execute(text(statement))
    with engine.connect() as connection:
        transaction = connection.begin()
        connection.execute(text("DELETE FROM simulation_instance WHERE instance_id = 2"))
        assert connection.execute(text("SELECT count(*) FROM team WHERE instance_id = 2")).scalar() == 0
        assert connection.execute(text("SELECT count(*) FROM learning_progress WHERE instance_id = 2")).scalar() == 0
        assert connection.execute(text("SELECT count(*) FROM host_platform WHERE instance_id = 2")).scalar() == 0
        assert connection.execute(text("SELECT count(*) FROM team WHERE instance_id = 1")).scalar() == 1
        transaction.rollback()
    with engine.connect() as connection:
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
        assert connection.exec_driver_sql("PRAGMA foreign_key_check").fetchall() == []
    engine.dispose()


def test_fresh_sqlite_install_and_a_second_upgrade_keep_the_same_table(tmp_path):
    engine, url = sqlite_database(tmp_path)
    migrate(url, AFTER)
    repaired = create_sql(engine)
    assert FIVE in repaired
    assert version(engine) == AFTER
    migrate(url, BEFORE, direction="stamp")
    assert version(engine) == BEFORE
    migrate(url, AFTER)
    assert create_sql(engine) == repaired
    assert version(engine) == AFTER
    engine.dispose()


def test_downgrade_keeps_archived_rows_and_the_repaired_check(tmp_path):
    engine, url = sqlite_database(tmp_path)
    migrate(url, BEFORE)
    seed(engine)
    migrate(url, AFTER)
    with engine.begin() as connection:
        connection.execute(text("UPDATE simulation_instance SET status = 'archived' WHERE instance_id = 2"))
    kept = snapshot(engine)
    schema = create_sql(engine)
    migrate(url, BEFORE, direction="downgrade")
    assert version(engine) == BEFORE
    assert create_sql(engine) == schema
    assert snapshot(engine) == kept
    migrate(url, AFTER)
    assert version(engine) == AFTER
    assert create_sql(engine) == schema
    assert snapshot(engine) == kept
    engine.dispose()


def test_unknown_stored_status_and_an_unexpected_check_refuse_without_changes(tmp_path):
    engine, url = sqlite_database(tmp_path)
    migrate(url, BEFORE)
    seed(engine)
    before = snapshot(engine)
    schema = create_sql(engine)
    with engine.begin() as connection:
        connection.exec_driver_sql("PRAGMA ignore_check_constraints=ON")
        connection.execute(text("UPDATE simulation_instance SET status = 'weird' WHERE instance_id = 1"))
        connection.exec_driver_sql("PRAGMA ignore_check_constraints=OFF")
    refused = migrate(url, AFTER, success=False)
    assert "outside the five-value vocabulary" in refused.stderr
    assert version(engine) == BEFORE
    with engine.connect() as connection:
        assert connection.execute(text("SELECT status FROM simulation_instance WHERE instance_id = 1")).scalar() == "weird"
        connection.exec_driver_sql("PRAGMA ignore_check_constraints=ON")
        connection.execute(text("UPDATE simulation_instance SET status = 'setup' WHERE instance_id = 1"))
        connection.commit()
        connection.exec_driver_sql("PRAGMA ignore_check_constraints=OFF")
    assert snapshot(engine) == before

    with engine.begin() as connection:
        connection.exec_driver_sql("PRAGMA writable_schema=ON")
        widened = schema.replace(FOUR, "CHECK (status IN ('setup', 'active', 'paused', 'completed', 'archived', 'weird'))", 1)
        connection.execute(text("UPDATE sqlite_master SET sql = :sql WHERE name = 'simulation_instance'"), {"sql": widened})
        connection.exec_driver_sql("PRAGMA writable_schema=RESET")
    refused = migrate(url, AFTER, success=False)
    assert "no rows changed" in refused.stderr
    assert version(engine) == BEFORE
    with engine.connect() as connection:
        assert connection.execute(text("SELECT status FROM simulation_instance WHERE instance_id = 1")).scalar() == "setup"
    engine.dispose()


def test_offline_sql_for_this_revision_is_refused():
    result = migrate(f"sqlite+aiosqlite:///{Path('/tmp') / 'archive-offline.db'}", f"{BEFORE}:{AFTER}", success=False, sql=True)
    assert "cannot generate offline SQL" in result.stderr


def test_a_failed_rebuild_turns_foreign_keys_back_on(tmp_path, monkeypatch):
    engine, url = sqlite_database(tmp_path)
    migrate(url, BEFORE)
    seed(engine)
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "archive_status_migration",
        BACKEND / "alembic" / "versions" / "20261210_0015_sqlite_archived_status.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def explode(bind):
        assert bind.exec_driver_sql("PRAGMA foreign_keys").scalar() == 0
        raise RuntimeError("batch failed before the table was copied")

    monkeypatch.setattr(module, "_rebuild_sqlite_status_check", explode)
    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    with engine.connect() as connection:
        context = MigrationContext.configure(connection)
        context._transaction = connection.begin()
        with Operations.context(context):
            with pytest.raises(RuntimeError, match="batch failed"):
                module.upgrade()
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
        assert connection.exec_driver_sql("PRAGMA foreign_key_check").fetchall() == []
    assert version(engine) == BEFORE
    assert FOUR in create_sql(engine)
    engine.dispose()


@pytest.fixture
def postgres_database():
    raw = os.environ.get("ARCHIVE_POSTGRES_URL")
    if not raw:
        pytest.skip("set ARCHIVE_POSTGRES_URL to a dedicated disposable database")
    url = make_url(raw)
    assert url.host == "127.0.0.1" and url.port and not url.query
    assert url.database.startswith("mis_sim_verify_archive_")
    async_url = url.set(drivername="postgresql+asyncpg").render_as_string(hide_password=False)
    engine = create_engine(url.set(drivername="postgresql+psycopg2"))
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    yield engine, async_url
    engine.dispose()


def test_postgresql_already_allows_archived_and_is_not_rewritten(postgres_database):
    engine, url = postgres_database
    migrate(url, BEFORE)
    seed(engine)
    before = snapshot(engine)
    definition = _postgres_definition(engine)
    migrate(url, AFTER)
    assert version(engine) == AFTER
    assert snapshot(engine) == before
    assert _postgres_definition(engine) == definition
    assert "archived" in definition
    with engine.begin() as connection:
        connection.execute(text("UPDATE simulation_instance SET status = 'archived' WHERE instance_id = 2"))
    kept = snapshot(engine)
    migrate(url, BEFORE, direction="downgrade")
    assert version(engine) == BEFORE
    assert snapshot(engine) == kept
    assert _postgres_definition(engine) == definition
    migrate(url, AFTER)
    assert snapshot(engine) == kept
    assert _postgres_definition(engine) == definition


def _postgres_definition(engine):
    with engine.connect() as connection:
        return connection.execute(
            text(
                "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
                "WHERE conname = 'ck_simulation_instance_status' "
                "AND conrelid = 'simulation_instance'::regclass"
            )
        ).scalar()
