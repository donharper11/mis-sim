"""PORT-01: the sample lesson is a pack file, served by the API, and outside the pack digest."""

from __future__ import annotations

import asyncio
import importlib.util
import json
import shutil
from pathlib import Path

from app.api import deps
from app.casepack.registry import pack_root
from app.learning.lessons import load_lessons
from app.learning.walks import LearningContentError
from app.main import create_app
from app.models.base import Base
from app.models.learning import LearningProgress  # noqa: F401  -- register table
from app.models.platform import Casepack, Course, Enrollment, Section, SimulationInstance, Team, User
from app.services.auth import create_access_token, hash_password
from app.simulation.content import load_runtime_pack
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

ROOT = Path(__file__).parents[1]
REPO = ROOT.parent
QUELLIS = ROOT / "packs" / "quellis_energy"
TWIN = ROOT / "packs" / "quellis_isolation_fixture"
RIVERSIDE = ROOT / "packs" / "riverside_grocery"
AUTHORED = REPO / "design" / "11-layered-flow" / "lessons" / "lesson.json"


def _builder():
    spec = importlib.util.spec_from_file_location("build_quellis_pack", ROOT / "scripts" / "build_quellis_pack.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_quellis_lesson_matches_the_authored_file_and_riverside_has_none():
    loaded = load_lessons(QUELLIS)
    authored = json.loads(AUTHORED.read_text(encoding="utf-8"))
    assert loaded == authored
    assert loaded["lessons"][0]["id"] == "TR-01"
    assert loaded["lessons"][0]["questions"][0]["answer"] == 1
    assert len(loaded["lessons"][0]["screens"]) == 3
    assert load_lessons(TWIN) == loaded
    assert load_lessons(RIVERSIDE) == {"lessons": []}


def test_the_lesson_does_not_change_the_pack_digest(tmp_path):
    full = load_runtime_pack(QUELLIS).pack_digest
    bare = tmp_path / "bare"
    shutil.copytree(QUELLIS, bare)
    (bare / "learning" / "lesson.json").unlink()
    assert load_runtime_pack(bare).pack_digest == full
    assert (QUELLIS / "learning" / "lesson.json").is_file()


def test_a_broken_lesson_file_is_refused(tmp_path):
    pack = tmp_path / "pack"
    (pack / "learning").mkdir(parents=True)
    (pack / "learning" / "lesson.json").write_text('{"lessons": [', encoding="utf-8")
    try:
        load_lessons(pack)
    except LearningContentError:
        return
    raise AssertionError("a truncated lesson file must be refused")


def test_the_pack_builder_copies_the_lesson(tmp_path):
    module = _builder()
    module._install_learning(tmp_path)
    copied = tmp_path / "learning" / "lesson.json"
    assert copied.read_bytes() == AUTHORED.read_bytes()
    assert (tmp_path / "learning" / "vendor-demos.json").is_file()


def test_lessons_endpoint_serves_the_bound_pack_and_refuses_the_wrong_section(tmp_path, monkeypatch):
    async def run():
        pack_root_dir = tmp_path / "packs"
        quellis = pack_root_dir / "quellis_energy"
        (quellis / "learning").mkdir(parents=True)
        shutil.copyfile(AUTHORED, quellis / "learning" / "lesson.json")
        empty = pack_root_dir / "no_lesson"
        empty.mkdir(parents=True)
        broken = pack_root_dir / "broken"
        (broken / "learning").mkdir(parents=True)
        (broken / "learning" / "lesson.json").write_text(
            AUTHORED.read_text(encoding="utf-8").replace("Lithium Andes", "<script>bad</script>"),
            encoding="utf-8",
        )
        outside = tmp_path / "outside"
        shutil.copytree(quellis, outside)
        monkeypatch.setenv("CASEPACK_ROOT", str(pack_root_dir))
        assert pack_root() == pack_root_dir.resolve()

        engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'lessons.db'}")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as session:
            student = User(student_id="LA", name="A", email="la@example.test", role="student", password_hash=hash_password("pw"), is_active=True)
            outsider = User(student_id="LB", name="B", email="lb@example.test", role="student", password_hash=hash_password("pw"), is_active=True)
            instructor = User(name="I", email="li@example.test", role="instructor", password_hash=hash_password("pw"), is_active=True)
            session.add_all([student, outsider, instructor])
            await session.flush()
            course = Course(course_code="LSN", course_name="Lessons", academic_year="2026", semester="A", instructor_id=instructor.id)
            session.add(course)
            await session.flush()
            section = Section(course_id=course.id, section_code="A", section_name="A")
            other = Section(course_id=course.id, section_code="B", section_name="B")
            session.add_all([section, other])
            await session.flush()
            instance = SimulationInstance(section_id=section.id, pack_key="quellis_energy", pack_version="0.2.0", current_round=1, total_rounds=6, status="active", settings={})
            session.add(instance)
            await session.flush()
            team = Team(section_id=section.id, instance_id=instance.instance_id, name="T")
            session.add(team)
            await session.flush()
            session.add_all([
                Enrollment(user_id=student.id, section_id=section.id, team_id=team.id, role="student", is_active=True),
                Enrollment(user_id=outsider.id, section_id=other.id, role="student", is_active=True),
                Casepack(pack_key="quellis_energy", pack_version="0.2.0", pack_digest="a" * 64, schema_version=1, display_name="Quellis", vertical="battery", rounds=6, path=str(quellis), validation_json={}),
                Casepack(pack_key="no_lesson", pack_version="1", pack_digest="b" * 64, schema_version=1, display_name="Empty", vertical="x", rounds=6, path=str(empty), validation_json={}),
                Casepack(pack_key="broken", pack_version="1", pack_digest="e" * 64, schema_version=1, display_name="Broken", vertical="x", rounds=6, path=str(broken), validation_json={}),
                Casepack(pack_key="escaped", pack_version="1", pack_digest="c" * 64, schema_version=1, display_name="Escaped", vertical="x", rounds=6, path=str(outside), validation_json={}),
            ])
            await session.commit()
            iid = instance.instance_id

            def headers(user, section_id):
                return {"Authorization": "Bearer " + create_access_token(user_id=user.id, role="student", section_id=section_id, instance_id=iid)}

            async def bind(pack_key, pack_version):
                instance.pack_key = pack_key
                instance.pack_version = pack_version
                await session.flush()

            async def get_session():
                yield session

            app = create_app()
            app.dependency_overrides[deps.get_session] = get_session
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                own = headers(student, section.id)
                served = await client.get(f"/api/instances/{iid}/learning/lessons", headers=own)
                assert served.status_code == 200, served.text
                body = served.json()
                assert body["lessons"][0]["id"] == "TR-01"
                assert body["lessons"][0]["questions"][2]["answer"] == 0
                assert "<script" not in served.text.lower()

                saved = await client.put(
                    f"/api/instances/{iid}/learning/lesson.tr-01",
                    headers=own,
                    json={"state": {"page": 3, "answers": {"0": 1}}},
                )
                assert saved.status_code == 200, saved.text
                progress = await client.get(f"/api/instances/{iid}/learning", headers=own)
                assert progress.json()["items"]["lesson.tr-01"]["answers"]["0"] == 1

                await bind("no_lesson", "1")
                vacant = await client.get(f"/api/instances/{iid}/learning/lessons", headers=own)
                assert vacant.status_code == 200, vacant.text
                assert vacant.json() == {"lessons": []}

                await bind("broken", "1")
                refused = await client.get(f"/api/instances/{iid}/learning/lessons", headers=own)
                assert refused.status_code == 500, refused.text
                assert "lesson.json" not in refused.text
                assert str(broken) not in refused.text

                denied = await client.get(f"/api/instances/{iid}/learning/lessons", headers=headers(outsider, other.id))
                assert denied.status_code == 403

                await bind("escaped", "1")
                leaked = await client.get(f"/api/instances/{iid}/learning/lessons", headers=own)
                assert leaked.status_code == 500, leaked.text
                assert str(outside) not in leaked.text
                assert "The sample lesson for this case could not be loaded." in leaked.text
            app.dependency_overrides.clear()
        await engine.dispose()

    asyncio.run(run())
