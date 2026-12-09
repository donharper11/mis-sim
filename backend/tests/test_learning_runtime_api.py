"""Learning progress is saved per student and instance, and never leaks between students."""

from __future__ import annotations

import asyncio

from app.api import deps
from app.main import create_app
from app.models.base import Base
from app.models.learning import LearningProgress  # noqa: F401  -- register table
from app.models.platform import Course, Enrollment, Section, SimulationInstance, Team, User
from app.services.auth import create_access_token, hash_password
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


def test_learning_progress_round_trip_and_isolation(tmp_path):
    async def run():
        engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'learning.db'}")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as session:
            a = User(student_id="LA", name="A", email="la@example.test", role="student", password_hash=hash_password("pw"), is_active=True)
            b = User(student_id="LB", name="B", email="lb@example.test", role="student", password_hash=hash_password("pw"), is_active=True)
            outsider = User(student_id="LC", name="C", email="lc@example.test", role="student", password_hash=hash_password("pw"), is_active=True)
            instructor = User(name="I", email="li@example.test", role="instructor", password_hash=hash_password("pw"), is_active=True)
            session.add_all([a, b, outsider, instructor]); await session.flush()
            course = Course(course_code="LRN", course_name="Learning", academic_year="2026", semester="A", instructor_id=instructor.id)
            session.add(course); await session.flush()
            section = Section(course_id=course.id, section_code="A", section_name="A")
            other = Section(course_id=course.id, section_code="B", section_name="B")
            session.add_all([section, other]); await session.flush()
            instance = SimulationInstance(section_id=section.id, pack_key="pack", pack_version="1", current_round=1, total_rounds=6, status="active", settings={})
            session.add(instance); await session.flush()
            team = Team(section_id=section.id, instance_id=instance.instance_id, name="T")
            session.add(team); await session.flush()
            session.add_all([
                Enrollment(user_id=a.id, section_id=section.id, team_id=team.id, role="student", is_active=True),
                Enrollment(user_id=b.id, section_id=section.id, team_id=team.id, role="student", is_active=True),
                Enrollment(user_id=outsider.id, section_id=other.id, role="student", is_active=True),
            ])
            await session.commit()
            iid = instance.instance_id
            tok = lambda u, s: {"Authorization": "Bearer " + create_access_token(user_id=u.id, role="student", section_id=s, instance_id=iid)}

            async def get_session():
                yield session
            app = create_app()
            app.dependency_overrides[deps.get_session] = get_session
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                url = f"/api/instances/{iid}/learning"
                empty = await client.get(url, headers=tok(a, section.id))
                assert empty.status_code == 200, empty.text
                assert empty.json()["items"] == {}
                state = {"flags": {"s1b": True}, "checked": {"1": True}}
                saved = await client.put(url + "/walk.o2c", json={"state": state}, headers=tok(a, section.id))
                assert saved.status_code == 200, saved.text
                again = await client.put(url + "/walk.o2c", json={"state": {**state, "stop": 3}}, headers=tok(a, section.id))
                assert again.status_code == 200
                read = (await client.get(url, headers=tok(a, section.id))).json()["items"]
                assert read == {"walk.o2c": {**state, "stop": 3}}
                assert (await client.get(url, headers=tok(b, section.id))).json()["items"] == {}
                denied = await client.get(url, headers=tok(outsider, other.id))
                assert denied.status_code == 403
                bad = await client.put(url + "/..%2Fx", json={"state": {}}, headers=tok(a, section.id))
                assert bad.status_code in (404, 422)
                big = await client.put(url + "/walk.p2p", json={"state": {"x": "y" * 40_000}}, headers=tok(a, section.id))
                assert big.status_code == 413
            app.dependency_overrides.clear()
        await engine.dispose()

    asyncio.run(run())
