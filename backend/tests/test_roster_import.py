"""ROSTER-01: roster CSV preview/apply with row-level errors, ownership and idempotency."""

from __future__ import annotations

import asyncio

from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api import deps
from app.main import create_app
from app.models.base import Base
from app.models.platform import Course, Enrollment, Section, SimulationInstance, Team, User
from app.services.auth import create_access_token, hash_password


def _run(tmp_path, body):
    async def run():
        engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'roster.db'}")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as session:
            owner = User(name="Owner", email="owner@example.test", role="instructor", password_hash=hash_password("pw"), is_active=True)
            stranger = User(name="Other", email="other@example.test", role="instructor", password_hash=hash_password("pw"), is_active=True)
            existing = User(student_id="S-OLD", name="Old Student", email="old@example.test", role="student", password_hash=hash_password("pw"), is_active=True)
            session.add_all([owner, stranger, existing]); await session.flush()
            course = Course(course_code="MIS", course_name="MIS", academic_year="2027", semester="A", instructor_id=owner.id)
            session.add(course); await session.flush()
            section = Section(course_id=course.id, section_code="A", section_name="A", max_teams=3, team_size_min=1, team_size_max=2)
            session.add(section); await session.flush()
            instance = SimulationInstance(section_id=section.id, pack_key="pack", pack_version="1", current_round=0, total_rounds=6, status="setup", settings={})
            session.add(instance); await session.flush()
            await session.commit()

            async def get_session():
                yield session
            app = create_app()
            app.dependency_overrides[deps.get_session] = get_session
            token = lambda u: {"Authorization": "Bearer " + create_access_token(user_id=u.id, role=u.role)}  # noqa: E731
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                await body(client, session, token, owner, stranger, existing, section, instance)
            app.dependency_overrides.clear()
        await engine.dispose()
    asyncio.run(run())


GOOD = "student_id,name,email,team\nS-001,Ana Lim,ana@example.test,Team Red\nS-002,Ben Wu,BEN@example.test,Team Red\nS-OLD,Old Student,old@example.test,Team Blue\n"


def test_preview_lists_actions_and_row_errors_and_writes_nothing(tmp_path):
    async def body(client, session, token, owner, stranger, existing, section, instance):
        text = (GOOD + "S-001,Dup Id,dup@example.test,\nS-003,No Email,,\nS-004,Bad Email,not-an-email,\n"
                "S-005,Taken Email,ana@example.test,\nS-OLD,Old Student,changed@example.test,\nS-006,Owner Mail,owner@example.test,\n")
        url = f"/api/instructor/sections/{section.id}/roster-import/preview"
        r = await client.post(url, json={"csv": text}, headers=token(owner))
        assert r.status_code == 200, r.text
        out = r.json()
        rows = {row["line"]: row for row in out["rows"]}
        assert [rows[n]["action"] for n in (2, 3, 4)] == ["create", "create", "enroll"]
        assert rows[3]["email"] == "ben@example.test"  # emails are compared and stored lower-case
        assert "also appears on line 2" in rows[5]["errors"][0]
        assert rows[6]["errors"] == ["Email is missing."]
        assert rows[7]["errors"] == ["Email is not a valid address."]
        assert rows[8]["errors"] == ["Email ana@example.test also appears on line 2."]
        assert rows[9]["errors"] == ["Student ID S-OLD also appears on line 4."]
        assert rows[10]["errors"] == ["Email owner@example.test already belongs to an account with a different student ID."]
        assert out["teams_to_create"] == ["Team Red", "Team Blue"]
        assert out["can_apply"] is False and out["counts"]["error"] == 6
        assert await session.scalar(select(func.count(User.id))) == 3  # nothing written
        assert await session.scalar(select(func.count(Team.id))) == 0
    _run(tmp_path, body)


def test_apply_creates_accounts_teams_and_enrollments_and_is_idempotent(tmp_path):
    async def body(client, session, token, owner, stranger, existing, section, instance):
        section_id, existing_id, owner_headers = section.id, existing.id, token(owner)  # a refused apply rolls back the shared session
        token = lambda _user: owner_headers  # noqa: E731
        base = f"/api/instructor/sections/{section_id}/roster-import"
        preview = (await client.post(base + "/preview", json={"csv": GOOD}, headers=token(owner))).json()
        assert preview["can_apply"] and preview["counts"] == {"create": 2, "enroll": 1, "move": 0, "unchanged": 0, "error": 0}
        r = await client.post(base + "/apply", json={"csv": GOOD}, headers=token(owner))
        assert r.status_code == 200, r.text
        accounts = {a["student_id"]: a for a in r.json()["new_accounts"]}
        assert set(accounts) == {"S-001", "S-002"} and all(len(a["password"]) == 12 for a in accounts.values())
        # The returned password signs the student in; it is not stored readable.
        login = await client.post("/api/auth/login", json={"student_id": "S-001", "password": accounts["S-001"]["password"]})
        assert login.status_code == 200, login.text
        stored = await session.scalar(select(User).where(User.student_id == "S-001"))
        assert stored.password_hash != accounts["S-001"]["password"]
        teams = {t.name: t.id for t in (await session.scalars(select(Team))).all()}
        assert set(teams) == {"Team Red", "Team Blue"}
        enrolled = {e.user_id: e.team_id for e in (await session.scalars(select(Enrollment).where(Enrollment.section_id == section_id))).all()}
        assert enrolled[existing_id] == teams["Team Blue"] and enrolled[stored.id] == teams["Team Red"] and len(enrolled) == 3
        # The same file again: nothing to do, nothing created, no passwords.
        again = await client.post(base + "/preview", json={"csv": GOOD}, headers=token(owner))
        assert again.json()["counts"]["unchanged"] == 3 and again.json()["can_apply"] is False
        repeat = await client.post(base + "/apply", json={"csv": GOOD}, headers=token(owner))
        assert repeat.status_code == 409 and "Nothing to change" in repeat.json()["detail"]
        assert await session.scalar(select(func.count(User.id))) == 5
        # Moving a student to another team is a "move".
        moved = GOOD.replace("S-002,Ben Wu,BEN@example.test,Team Red", "S-002,Ben Wu,ben@example.test,Team Blue")
        out = (await client.post(base + "/apply", json={"csv": moved}, headers=token(owner))).json()
        assert out["counts"]["move"] == 1 and out["new_accounts"] == []
    _run(tmp_path, body)


def test_team_limits_are_checked_per_row(tmp_path):
    async def body(client, session, token, owner, stranger, existing, section, instance):
        text = "student_id,name,email,team\n" + "".join(f"S-{i},N {i},s{i}@example.test,Team {'ABCD'[i // 2]}\n" for i in range(8))
        out = (await client.post(f"/api/instructor/sections/{section.id}/roster-import/preview", json={"csv": text}, headers=token(owner))).json()
        assert any("at most 3" in p for p in out["problems"]) and out["can_apply"] is False
        full = "student_id,name,email,team\nS-1,A,a@example.test,T\nS-2,B,b@example.test,T\nS-3,C,c@example.test,T\n"
        out = (await client.post(f"/api/instructor/sections/{section.id}/roster-import/preview", json={"csv": full}, headers=token(owner))).json()
        assert out["rows"][2]["errors"] == ["Team T would have more than 2 members."]
    _run(tmp_path, body)


def test_only_the_owner_during_setup_and_readable_file_errors(tmp_path):
    async def body(client, session, token, owner, stranger, existing, section, instance):
        url = f"/api/instructor/sections/{section.id}/roster-import/preview"
        assert (await client.post(url, json={"csv": GOOD}, headers=token(stranger))).status_code == 403
        assert (await client.post(url, json={"csv": GOOD}, headers=token(existing))).status_code == 403
        missing = await client.post(url, json={"csv": "id,name\n1,x\n"}, headers=token(owner))
        assert missing.status_code == 422 and "student_id, name and email" in missing.json()["detail"]
        assert (await client.post(url, json={"csv": "student_id,name,email\n"}, headers=token(owner))).status_code == 422
        instance.status = "active"; await session.commit()
        started = (await client.post(url, json={"csv": GOOD}, headers=token(owner))).json()
        assert started["can_apply"] is False and "already started" in started["problems"][0]
        apply = await client.post(url.replace("preview", "apply"), json={"csv": GOOD}, headers=token(owner))
        assert apply.status_code == 409
        assert await session.scalar(select(func.count(User.id))) == 3
    _run(tmp_path, body)
