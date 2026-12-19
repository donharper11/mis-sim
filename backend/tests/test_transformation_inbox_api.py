"""Pack 0.8.0 C16-5: grounded Inbox persona turn endpoint (optional AI, authored fallback)."""

from __future__ import annotations

import asyncio
from pathlib import Path

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.ai.orchestrator import ProviderOrchestrator, ProviderTier
from app.api import deps, runtime_persona
from app.main import create_app
from app.models.base import Base
from app.models.platform import (
    Casepack as CasepackRecord, Course, Enrollment, Section, SimulationInstance, Team, User,
)
from app.simulation.content import load_runtime_pack
from app.simulation.models import SimulationCheckpointV1, SimulationRunV1, SimulationSheetV1
from app.services.auth import create_access_token, hash_password
from app.transformation.models import TransformationRoundV1

PACK = Path(__file__).resolve().parents[1] / "packs" / "quellis_transformation_080"


class FakeProvider:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def generate(self, request):
        self.calls.append(request)
        if isinstance(self.result, BaseException):
            raise self.result
        return self.result


def _tiers(*enabled: str):
    return (
        ProviderTier(name="primary", provider="dashscope", model="qwen_max", enabled="primary" in enabled, timeout_ms=101),
        ProviderTier(name="fallback", provider="together", model="qwen_72b", enabled="fallback" in enabled, timeout_ms=202),
        ProviderTier(name="local", provider="vllm", model="qwen_14b_awq", enabled="local" in enabled, timeout_ms=303),
    )


def _token(user: User) -> str:
    return create_access_token(user_id=user.id, role=user.role)


async def _fixture(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'transformation-inbox.db'}")
    tables = [
        User.__table__, Course.__table__, Section.__table__, SimulationInstance.__table__,
        Team.__table__, Enrollment.__table__, CasepackRecord.__table__,
        SimulationRunV1.__table__, SimulationSheetV1.__table__, SimulationCheckpointV1.__table__, TransformationRoundV1.__table__,
    ]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all, tables=tables)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        instructor = User(name="Instructor", email="inst@test", role="instructor", password_hash=hash_password("pw"))
        student = User(student_id="S1", name="Student One", email="s1@test", role="student", password_hash=hash_password("pw"))
        session.add_all([instructor, student])
        await session.flush()
        course = Course(course_code="MIS", course_name="MIS", academic_year="2026", semester="A", instructor_id=instructor.id)
        session.add(course)
        await session.flush()
        section = Section(course_id=course.id, section_code="O", section_name="Section O", max_teams=4, team_size_min=1, team_size_max=4)
        session.add(section)
        await session.flush()
        runtime = load_runtime_pack(PACK)
        meta = runtime.casepack.metadata
        session.add(CasepackRecord(
            pack_key=meta.pack_key, pack_version=meta.pack_version, pack_digest=runtime.pack_digest,
            schema_version=meta.schema_version, display_name=meta.display_name, vertical=meta.vertical,
            rounds=meta.rounds, path=str(PACK), validation_json={"errors": [], "warnings": [], "exit_code": 0},
        ))
        instance = SimulationInstance(
            section_id=section.id, pack_key=meta.pack_key, pack_version=meta.pack_version,
            pack_digest=runtime.pack_digest, total_rounds=meta.rounds, status="active",
        )
        session.add(instance)
        await session.flush()
        team = Team(section_id=section.id, instance_id=instance.instance_id, name="Team One")
        session.add(team)
        await session.flush()
        session.add(Enrollment(user_id=student.id, section_id=section.id, team_id=team.id, role="student", is_active=True))
        session.add(SimulationRunV1(
            instance_id=instance.instance_id, team_id=team.id, pack_key=meta.pack_key,
            pack_version=meta.pack_version, pack_digest=runtime.pack_digest,
            current_round=1, advanced_round=0, status="draft",
        ))
        session.add(SimulationSheetV1(instance_id=instance.instance_id, team_id=team.id, round=1, revision=0, commands=[]))
        await session.commit()
        values = {"student": student, "instance": instance, "team": team, "runtime": runtime}
    return engine, factory, values


def _app(factory, orchestrator: ProviderOrchestrator):
    async def get_session():
        async with factory() as session:
            yield session
    app = create_app()
    app.dependency_overrides[deps.get_session] = get_session
    app.dependency_overrides[runtime_persona.get_orchestrator] = lambda: orchestrator
    return app


def test_transformation_persona_turn_disabled_provider_returns_authored_grounded_fallback(tmp_path):
    async def run():
        engine, factory, data = await _fixture(tmp_path)
        fake = FakeProvider({"text": "should never appear"})
        orchestrator = ProviderOrchestrator(providers={"dashscope": fake}, tiers=_tiers())
        app = _app(factory, orchestrator)
        headers = {"Authorization": f"Bearer {_token(data['student'])}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            url = f"/api/instances/{data['instance'].instance_id}/transformation/persona/tom_becker"
            first = await client.get(url, headers=headers)
            assert first.status_code == 200
            body = first.json()
            assert body["status"] == "disabled" and body["deterministic_fallback"] is True
            assert body["persona_name"] == "Tom Becker" and body["persona_role"] == "Outbound Logistics Manager"
            assert body["management_level"] == "operational" and body["level_label"] == "Operational"
            assert body["system_role"] == "TPS" and body["unit"] == "Outbound logistics"
            assert "Pick lists must match the pallet" in body["text"]
            assert "round 1" in body["text"].lower() and "open Inbox request" in body["text"]
            assert "does not change the score" in body["text"]
            assert fake.calls == []
            second = await client.get(url, headers=headers)
            assert second.json()["text"] == body["text"]
            unknown = await client.get(
                f"/api/instances/{data['instance'].instance_id}/transformation/persona/nobody",
                headers=headers,
            )
            assert unknown.status_code == 404
        await engine.dispose()
    asyncio.run(run())


def test_transformation_persona_turn_optional_provider_is_narration_and_grounded(tmp_path):
    async def run():
        engine, factory, data = await _fixture(tmp_path)
        fake = FakeProvider({"text": "Tom Becker here. The dock is busy today and the pick list is the main focus."})
        orchestrator = ProviderOrchestrator(providers={"dashscope": fake}, tiers=_tiers("primary"))
        app = _app(factory, orchestrator)
        headers = {"Authorization": f"Bearer {_token(data['student'])}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get(
                f"/api/instances/{data['instance'].instance_id}/transformation/persona/tom_becker",
                headers=headers,
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body["status"] == "generated" and body["deterministic_fallback"] is False
            assert body["text"].startswith("Tom Becker here.")
            assert body["provider"] == "dashscope" and body["tier"] == "primary"
            assert len(fake.calls) == 1
            sent = fake.calls[0]
            assert sent.purpose == "persona"
            assert sent.grounding is not None
            fact_keys = {fact.key for fact in sent.grounding.facts}
            assert {"round", "capital_available", "open_inbox_requests"} <= fact_keys
            assert "Do not recommend what the team should do" in sent.system_prompt
            assert "Operational" in sent.system_prompt and "TPS" in sent.system_prompt
            assert "Grounding facts" in sent.user_prompt
            assert "Stock count mismatch on the dock" in sent.user_prompt
            # A provider that violates the no-recommendation policy degrades to the authored reply.
        fake2 = FakeProvider({"text": "You should buy SAP and roll it out now."})
        orchestrator2 = ProviderOrchestrator(providers={"dashscope": fake2}, tiers=_tiers("primary"))
        app2 = _app(factory, orchestrator2)
        async with AsyncClient(transport=ASGITransport(app=app2), base_url="http://test") as client2:
            resp2 = await client2.get(
                f"/api/instances/{data['instance'].instance_id}/transformation/persona/tom_becker",
                headers=headers,
            )
            body2 = resp2.json()
            assert body2["deterministic_fallback"] is True
            assert "Pick lists must match the pallet" in body2["text"]
            assert "You should buy SAP" not in body2["text"]
        await engine.dispose()
    asyncio.run(run())
