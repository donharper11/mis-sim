"""Q6: process walks are pack files, served by the API, and outside the pack digest."""

from __future__ import annotations

import asyncio
import json
import shutil
from pathlib import Path

from app.api import deps
from app.casepack.registry import pack_root
from app.learning.walks import LearningContentError, load_walks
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
AUTHORED = REPO / "design" / "11-layered-flow" / "processes"


def test_quellis_walks_match_the_authored_files_and_riverside_has_none():
    loaded = load_walks(QUELLIS)
    assert [item["id"] for item in loaded["processes"]] == ["P2P", "PTP", "O2C", "I2R"]
    assert [item["name"] for item in loaded["processes"]] == ["Procure-to-pay", "Plan-to-produce", "Order-to-cash", "Issue-to-resolve"]
    for item in loaded["processes"]:
        for unit in item["walk"]["units"]:
            for key in ("in", "out", "systems", "judged"):
                values = unit[key]
                assert isinstance(values, list) and values
                assert all(isinstance(part, str) and part for part in values)
    for item, filename, scene in (
        (loaded["processes"][0], "p2p.json", "p2p-scene.svg"),
        (loaded["processes"][1], "ptp.json", "ptp-scene.svg"),
        (loaded["processes"][2], "o2c.json", "o2c-scene.svg"),
        (loaded["processes"][3], "i2r.json", "i2r-scene.svg"),
    ):
        assert item["walk"] == json.loads((AUTHORED / filename).read_text(encoding="utf-8"))
        assert item["scene"] == (AUTHORED / scene).read_text(encoding="utf-8")
    assert loaded["movers"] == json.loads((AUTHORED / "movers.json").read_text(encoding="utf-8"))
    assert load_walks(TWIN)["processes"][0]["walk"] == loaded["processes"][0]["walk"]
    assert load_walks(RIVERSIDE) == {"processes": [], "movers": {}}


def test_the_pack_builder_copies_the_four_walks(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_quellis_pack", ROOT / "scripts" / "build_quellis_pack.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module._install_learning(tmp_path)
    for name in ("p2p.json", "ptp.json", "o2c.json", "i2r.json", "ptp-scene.svg", "i2r-scene.svg"):
        assert (tmp_path / "learning" / name).read_bytes() == (AUTHORED / name).read_bytes()


def test_walks_do_not_change_the_pack_digest(tmp_path):
    full = load_runtime_pack(QUELLIS).pack_digest
    bare = tmp_path / "bare"
    shutil.copytree(QUELLIS, bare)
    shutil.rmtree(bare / "learning")
    assert load_runtime_pack(bare).pack_digest == full
    assert (QUELLIS / "learning" / "p2p.json").is_file()


def test_a_broken_learning_directory_is_refused(tmp_path):
    pack = tmp_path / "pack"
    (pack / "learning").mkdir(parents=True)
    (pack / "learning" / "movers.json").write_text('{"truck": 1}', encoding="utf-8")
    try:
        load_walks(pack)
    except LearningContentError:
        return
    raise AssertionError("movers that are not drawings must be refused")


def test_walks_endpoint_serves_the_bound_pack_and_refuses_the_wrong_section(tmp_path, monkeypatch):
    async def run():
        pack_root_dir = tmp_path / "packs"
        quellis = pack_root_dir / "quellis_energy"
        shutil.copytree(QUELLIS, quellis)
        bare = pack_root_dir / "riverside_grocery"
        bare.mkdir(parents=True)
        outside = tmp_path / "outside"
        shutil.copytree(QUELLIS, outside)
        monkeypatch.setenv("CASEPACK_ROOT", str(pack_root_dir))
        assert pack_root() == pack_root_dir.resolve()

        engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'walks.db'}")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as session:
            student = User(student_id="WA", name="A", email="wa@example.test", role="student", password_hash=hash_password("pw"), is_active=True)
            outsider = User(student_id="WB", name="B", email="wb@example.test", role="student", password_hash=hash_password("pw"), is_active=True)
            instructor = User(name="I", email="wi@example.test", role="instructor", password_hash=hash_password("pw"), is_active=True)
            session.add_all([student, outsider, instructor])
            await session.flush()
            course = Course(course_code="WLK", course_name="Walks", academic_year="2026", semester="A", instructor_id=instructor.id)
            session.add(course)
            await session.flush()
            section = Section(course_id=course.id, section_code="A", section_name="A")
            other = Section(course_id=course.id, section_code="B", section_name="B")
            session.add_all([section, other])
            await session.flush()
            # One instance per section. The same row is rebound to each pack under test.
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
                Casepack(pack_key="riverside_grocery", pack_version="1", pack_digest="b" * 64, schema_version=1, display_name="Riverside", vertical="grocery", rounds=6, path=str(bare), validation_json={}),
                Casepack(pack_key="gone", pack_version="1", pack_digest="d" * 64, schema_version=1, display_name="Gone", vertical="x", rounds=6, path=str(pack_root_dir / "gone"), validation_json={}),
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
                served = await client.get(f"/api/instances/{iid}/learning/walks", headers=own)
                assert served.status_code == 200, served.text
                body = served.json()
                assert [item["id"] for item in body["processes"]] == ["P2P", "PTP", "O2C", "I2R"]
                assert body["processes"][0]["walk"]["name"] == "Procure-to-pay"
                assert body["movers"]["forklift"]
                assert "<script" not in body["processes"][0]["scene"].lower()

                await bind("riverside_grocery", "1")
                empty = await client.get(f"/api/instances/{iid}/learning/walks", headers=own)
                assert empty.status_code == 200, empty.text
                assert empty.json() == {"processes": [], "movers": {}}

                await bind("gone", "1")
                missing = await client.get(f"/api/instances/{iid}/learning/walks", headers=own)
                assert missing.status_code == 500, missing.text

                denied = await client.get(f"/api/instances/{iid}/learning/walks", headers=headers(outsider, other.id))
                assert denied.status_code == 403

                await bind("escaped", "1")
                leaked = await client.get(f"/api/instances/{iid}/learning/walks", headers=own)
                assert leaked.status_code == 500, leaked.text
                assert str(outside) not in leaked.text
            app.dependency_overrides.clear()
        await engine.dispose()

    asyncio.run(run())
