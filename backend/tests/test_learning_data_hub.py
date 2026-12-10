"""PORT-01: data-hub explanations are pack files, served by the API, and outside the pack digest."""

from __future__ import annotations

import asyncio
import importlib.util
import json
import shutil
from pathlib import Path

from app.api import deps
from app.casepack.registry import pack_root
from app.learning.data_hub import load_data_hub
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
AUTHORED = REPO / "design" / "11-layered-flow" / "data" / "data-hub.json"


def _builder():
    spec = importlib.util.spec_from_file_location("build_quellis_pack", ROOT / "scripts" / "build_quellis_pack.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_quellis_data_hub_matches_the_authored_file_and_riverside_has_none():
    loaded = load_data_hub(QUELLIS)
    authored = json.loads(AUTHORED.read_text(encoding="utf-8"))
    assert loaded == {key: authored[key] for key in ("lede", "entities", "stores", "unlocks", "flows", "rules")}
    assert [item["id"] for item in loaded["entities"]] == ["supplier", "item", "customer", "batch", "employee", "gl"]
    assert all("score" not in item and "owner" not in item for item in loaded["entities"])
    assert all("on" not in item for item in loaded["rules"])
    assert load_data_hub(TWIN) == loaded
    assert load_data_hub(RIVERSIDE) == {"lede": "", "entities": [], "stores": [], "unlocks": [], "flows": [], "rules": []}


def test_the_data_hub_does_not_change_the_pack_digest(tmp_path):
    full = load_runtime_pack(QUELLIS).pack_digest
    bare = tmp_path / "bare"
    shutil.copytree(QUELLIS, bare)
    (bare / "learning" / "data-hub.json").unlink()
    assert load_runtime_pack(bare).pack_digest == full


def test_a_broken_data_hub_file_is_refused(tmp_path):
    pack = tmp_path / "pack"
    (pack / "learning").mkdir(parents=True)
    (pack / "learning" / "data-hub.json").write_text('{"lede":', encoding="utf-8")
    try:
        load_data_hub(pack)
    except LearningContentError:
        return
    raise AssertionError("a truncated data-hub file must be refused")


def test_the_pack_builder_copies_the_data_hub(tmp_path):
    module = _builder()
    module._install_learning(tmp_path)
    copied = tmp_path / "learning" / "data-hub.json"
    assert copied.read_bytes() == AUTHORED.read_bytes()
    assert (tmp_path / "learning" / "lesson.json").is_file()


def test_data_hub_endpoint_serves_the_bound_pack_and_refuses_the_wrong_section(tmp_path, monkeypatch):
    async def run():
        pack_root_dir = tmp_path / "packs"
        quellis = pack_root_dir / "quellis_energy"
        (quellis / "learning").mkdir(parents=True)
        shutil.copyfile(AUTHORED, quellis / "learning" / "data-hub.json")
        empty = pack_root_dir / "no_hub"
        empty.mkdir(parents=True)
        broken = pack_root_dir / "broken"
        (broken / "learning").mkdir(parents=True)
        (broken / "learning" / "data-hub.json").write_text(
            AUTHORED.read_text(encoding="utf-8").replace("Supplier master", "<script>bad</script>"),
            encoding="utf-8",
        )
        outside = tmp_path / "outside"
        shutil.copytree(quellis, outside)
        monkeypatch.setenv("CASEPACK_ROOT", str(pack_root_dir))
        assert pack_root() == pack_root_dir.resolve()

        engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'hub.db'}")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as session:
            student = User(student_id="HA", name="A", email="ha@example.test", role="student", password_hash=hash_password("pw"), is_active=True)
            outsider = User(student_id="HB", name="B", email="hb@example.test", role="student", password_hash=hash_password("pw"), is_active=True)
            instructor = User(name="I", email="hi@example.test", role="instructor", password_hash=hash_password("pw"), is_active=True)
            session.add_all([student, outsider, instructor])
            await session.flush()
            course = Course(course_code="HUB", course_name="Hub", academic_year="2026", semester="A", instructor_id=instructor.id)
            session.add(course)
            await session.flush()
            section = Section(course_id=course.id, section_code="A", section_name="A")
            other = Section(course_id=course.id, section_code="B", section_name="B")
            session.add_all([section, other])
            await session.flush()
            instance = SimulationInstance(section_id=section.id, pack_key="quellis_energy", pack_version="0.3.0", current_round=1, total_rounds=6, status="active", settings={})
            session.add(instance)
            await session.flush()
            team = Team(section_id=section.id, instance_id=instance.instance_id, name="T")
            session.add(team)
            await session.flush()
            session.add_all([
                Enrollment(user_id=student.id, section_id=section.id, team_id=team.id, role="student", is_active=True),
                Enrollment(user_id=outsider.id, section_id=other.id, role="student", is_active=True),
                Casepack(pack_key="quellis_energy", pack_version="0.3.0", pack_digest="a" * 64, schema_version=1, display_name="Quellis", vertical="battery", rounds=6, path=str(quellis), validation_json={}),
                Casepack(pack_key="no_hub", pack_version="1", pack_digest="b" * 64, schema_version=1, display_name="Empty", vertical="x", rounds=6, path=str(empty), validation_json={}),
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
                served = await client.get(f"/api/instances/{iid}/learning/data-hub", headers=own)
                assert served.status_code == 200, served.text
                body = served.json()
                assert body["entities"][0]["name"] == "Supplier master"
                assert "score" not in body["entities"][0]
                assert "<script" not in served.text.lower()

                saved = await client.put(
                    f"/api/instances/{iid}/learning/data.hub",
                    headers=own,
                    json={"state": {"tab": "rules"}},
                )
                assert saved.status_code == 200, saved.text
                progress = await client.get(f"/api/instances/{iid}/learning", headers=own)
                assert progress.json()["items"]["data.hub"] == {"tab": "rules"}

                await bind("no_hub", "1")
                vacant = await client.get(f"/api/instances/{iid}/learning/data-hub", headers=own)
                assert vacant.status_code == 200, vacant.text
                assert vacant.json()["entities"] == []

                await bind("broken", "1")
                refused = await client.get(f"/api/instances/{iid}/learning/data-hub", headers=own)
                assert refused.status_code == 500, refused.text
                assert "data-hub.json" not in refused.text
                assert str(broken) not in refused.text

                denied = await client.get(f"/api/instances/{iid}/learning/data-hub", headers=headers(outsider, other.id))
                assert denied.status_code == 403

                await bind("escaped", "1")
                leaked = await client.get(f"/api/instances/{iid}/learning/data-hub", headers=own)
                assert leaked.status_code == 500, leaked.text
                assert str(outside) not in leaked.text
                assert "The data hub for this case could not be loaded." in leaked.text
            app.dependency_overrides.clear()
        await engine.dispose()

    asyncio.run(run())
