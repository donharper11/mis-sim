"""AI-01–04 launch acceptance: local LiteLLM wiring, chapter-filtered coach,
grounded debrief narration, and the governed grounding/policy/read-only gates.

Network I/O is always replaced by injected fakes or ``httpx.MockTransport``.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.ai.contracts import GroundingBlockV1, GroundingFactV1, ProviderRequestV1
from app.ai.litellm_provider import LiteLLMProvider
from app.ai.orchestrator import ProviderOrchestrator, ProviderTier
from app.ai.policy import policy_violation_reason
from app.ai.textbook import QdrantTextbookRetriever, TextbookRetrievalError
from app.ai.wiring import build_orchestrator
from app.api import deps, runtime_coach, runtime_persona
from app.config import Settings
from app.main import create_app
from app.models.base import Base
from app.models.platform import (
    Casepack as CasepackRecord, Course, Enrollment, Section, SimulationInstance, Team, User,
)
from app.services.auth import create_access_token, hash_password
from app.simulation.content import load_runtime_pack
from app.simulation.models import SimulationCheckpointV1, SimulationRunV1, SimulationSheetV1
from app.transformation.models import TransformationRoundV1

PACK = Path(__file__).resolve().parents[1] / "packs" / "quellis_transformation_090"


class FakeProvider:
    def __init__(self, result):
        self.result = result
        self.calls: list[ProviderRequestV1] = []

    def generate(self, request):
        self.calls.append(request)
        if isinstance(self.result, BaseException):
            raise self.result
        return self.result


class FakeRetriever:
    def __init__(self, rows):
        self.rows = rows
        self.calls: list[dict] = []

    def search(self, *, question: str, chapters: list[int], limit: int):
        self.calls.append({"question": question, "chapters": list(chapters), "limit": limit})
        return list(self.rows)


def _tiers(*enabled: str):
    return (
        ProviderTier(name="primary", provider="litellm", model="tutor", enabled="primary" in enabled, timeout_ms=1001),
        ProviderTier(name="fallback", provider="litellm", model="fast", enabled="fallback" in enabled, timeout_ms=1002),
        ProviderTier(name="local", provider="litellm", model="tutor", enabled="local" in enabled, timeout_ms=1003),
    )


def _token(user: User, *, section_id=None, instance_id=None) -> str:
    return create_access_token(user_id=user.id, role=user.role, section_id=section_id, instance_id=instance_id)


async def _fixture(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'ai-launch.db'}")
    tables = [
        User.__table__, Course.__table__, Section.__table__, SimulationInstance.__table__,
        Team.__table__, Enrollment.__table__, CasepackRecord.__table__,
        SimulationRunV1.__table__, SimulationSheetV1.__table__, SimulationCheckpointV1.__table__,
        TransformationRoundV1.__table__,
    ]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all, tables=tables)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        instructor = User(name="Instructor", email="inst@ai.test", role="instructor", password_hash=hash_password("pw"))
        student = User(student_id="S-AI-1", name="Student One", email="s1@ai.test", role="student", password_hash=hash_password("pw"))
        session.add_all([instructor, student])
        await session.flush()
        course = Course(
            course_code="MIS-AI", course_name="MIS", academic_year="2026", semester="A",
            instructor_id=instructor.id, active_chapters=[1, 6, 9],
        )
        session.add(course)
        await session.flush()
        section = Section(course_id=course.id, section_code="AI", section_name="Section AI", max_teams=4, team_size_min=1, team_size_max=4)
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
            pack_digest=runtime.pack_digest, total_rounds=meta.rounds, status="active", current_round=2,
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
            current_round=2, advanced_round=1, status="draft",
        ))
        session.add(SimulationSheetV1(instance_id=instance.instance_id, team_id=team.id, round=2, revision=0, commands=[]))
        await session.commit()
        data = {
            "instructor": instructor, "student": student, "course": course,
            "section": section, "instance": instance, "team": team, "runtime": runtime,
        }
    return engine, factory, data


def _app(factory, orchestrator, retriever=None):
    async def get_session():
        async with factory() as session:
            yield session

    app = create_app()
    app.dependency_overrides[deps.get_session] = get_session
    app.dependency_overrides[runtime_persona.get_orchestrator] = lambda: orchestrator
    if retriever is not None:
        app.dependency_overrides[runtime_coach.get_coach_retriever] = lambda: retriever
    return app


# ---------------------------------------------------------------------------
# Provider wiring (AI-04 foundation)
# ---------------------------------------------------------------------------


def test_default_settings_use_local_litellm_and_stay_disabled():
    settings = Settings(_env_file=None, DATABASE_URL="sqlite+aiosqlite:///tmp/test.db", SECRET_KEY="test-only-secret")
    assert settings.AI_PRIMARY_ENABLED is False
    assert settings.AI_FALLBACK_ENABLED is False
    assert settings.AI_LOCAL_ENABLED is False
    assert settings.AI_PRIMARY_PROVIDER == "litellm"
    assert settings.AI_PRIMARY_MODEL == "tutor"
    assert settings.AI_FALLBACK_MODEL == "fast"
    assert settings.AI_PRIMARY_URL and settings.AI_PRIMARY_URL.endswith(":4100/v1")
    assert settings.TEXTBOOK_QDRANT_COLLECTION == "mis_textbook"


def test_litellm_provider_uses_openai_compatible_contract_without_leaking_key():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("authorization")
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json={
            "model": "tutor",
            "choices": [{"message": {"content": "The textbook explains how information systems support coordination."}}],
        })

    provider = LiteLLMProvider(
        base_url="http://litellm.local:4100/v1", model="tutor",
        api_key="test-secret-key", transport=httpx.MockTransport(handler),
    )
    result = provider.generate(ProviderRequestV1(
        purpose="coach", system_prompt="Explain concepts only.",
        user_prompt="Why do firms invest in information systems?",
        timeout_ms=9000, max_output_tokens=256,
    ))
    assert captured["url"] == "http://litellm.local:4100/v1/chat/completions"
    assert captured["auth"] == "Bearer test-secret-key"
    assert captured["body"]["model"] == "tutor"
    assert captured["body"]["max_tokens"] == 256
    assert captured["body"]["temperature"] == 0
    assert captured["body"]["messages"][0] == {"role": "system", "content": "Explain concepts only."}
    assert result["model"] == "tutor"
    assert result["cost_usd"] == 0.0
    assert result["latency_ms"] >= 0
    assert "test-secret-key" not in result["text"]


def test_litellm_provider_timeout_and_http_error_are_bounded():
    def timeout_handler(request):
        raise httpx.ReadTimeout("timed out", request=request)

    provider = LiteLLMProvider(
        base_url="http://litellm.local:4100/v1", model="tutor",
        transport=httpx.MockTransport(timeout_handler),
    )
    request = ProviderRequestV1(purpose="persona", system_prompt="Be a persona.", user_prompt="What matters?", timeout_ms=100, max_output_tokens=64)
    try:
        provider.generate(request)
        raised = None
    except Exception as exc:
        raised = exc
    assert isinstance(raised, TimeoutError)

    def error_handler(request):
        return httpx.Response(503, json={"error": "down"})

    provider2 = LiteLLMProvider(
        base_url="http://litellm.local:4100/v1", model="tutor",
        transport=httpx.MockTransport(error_handler),
    )
    try:
        provider2.generate(request)
        raised2 = None
    except Exception as exc:
        raised2 = exc
    assert isinstance(raised2, RuntimeError)
    assert "503" in str(raised2)


def test_orchestrator_supports_per_tier_adapter_keys_and_disabled_no_io():
    request = ProviderRequestV1(
        purpose="persona", system_prompt="Be a persona.", user_prompt="What matters?", timeout_ms=100, max_output_tokens=64
    )
    disabled = ProviderOrchestrator(providers={"primary": FakeProvider({"text": "must not be called"})}, tiers=_tiers())
    response = disabled.generate(request, safe_fallback="Authored fallback.")
    assert response.status == "disabled" and response.text == "Authored fallback."

    primary = FakeProvider({"text": "Primary adapter answered."})
    orchestrator = ProviderOrchestrator(providers={"primary": primary}, tiers=_tiers("primary"))
    response2 = orchestrator.generate(request, safe_fallback="Authored fallback.")
    assert response2.status == "generated" and response2.provider == "litellm" and response2.tier == "primary"
    assert len(primary.calls) == 1


def test_build_orchestrator_reads_litellm_settings():
    settings = SimpleNamespace(
        AI_PRIMARY_PROVIDER="litellm", AI_PRIMARY_MODEL="tutor", AI_PRIMARY_ENABLED=True,
        AI_PRIMARY_URL="http://litellm.local:4100/v1", AI_PRIMARY_API_KEY=None, AI_PRIMARY_TIMEOUT_MS=1001,
        AI_FALLBACK_PROVIDER="litellm", AI_FALLBACK_MODEL="fast", AI_FALLBACK_ENABLED=False,
        AI_FALLBACK_URL="http://litellm.local:4100/v1", AI_FALLBACK_API_KEY=None, AI_FALLBACK_TIMEOUT_MS=1002,
        AI_LOCAL_PROVIDER="litellm", AI_LOCAL_MODEL="tutor", AI_LOCAL_ENABLED=False,
        AI_LOCAL_URL="http://litellm.local:4100/v1", AI_LOCAL_API_KEY=None, AI_LOCAL_TIMEOUT_MS=1003,
    )
    orchestrator = build_orchestrator(settings)
    assert [tier.name for tier in orchestrator.tiers] == ["primary", "fallback", "local"]
    assert orchestrator.tiers[0].enabled is True
    assert orchestrator.tiers[0].model == "tutor"
    assert orchestrator.tiers[1].model == "fast"


# ---------------------------------------------------------------------------
# AI-02 chapter-filtered coach
# ---------------------------------------------------------------------------


def test_qdrant_retriever_filters_to_active_chapters_and_embeds_question():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((str(request.url), json.loads(request.content)))
        if request.url.path.endswith("/embeddings"):
            assert request.headers.get("authorization") == "Bearer embed-secret"
            return httpx.Response(200, json={"data": [{"embedding": [0.1, 0.2, 0.3]}]})
        if request.url.path.endswith("/points/search"):
            return httpx.Response(200, json={"result": [
                {"score": 0.91, "payload": {"chapter": 1, "section": "1.1", "chunk_id": "ch01_s001_c000",
                                             "content": "Information systems create value.", "page_start": 4}},
                {"score": 0.85, "payload": {"chapter": 3, "section": "3.2", "chunk_id": "ch03_s002_c000",
                                             "content": "Outside active chapters.", "page_start": 22}},
            ]})
        raise AssertionError("unexpected URL")

    retriever = QdrantTextbookRetriever(
        qdrant_url="http://qdrant.local:6333", collection="mis_textbook",
        embedding_url="http://litellm.local:4100/v1", embedding_model="embed",
        embedding_api_key="embed-secret", transport=httpx.MockTransport(handler),
    )
    rows = retriever.search(question="How do information systems create value?", chapters=[1, 6, 9], limit=4)
    assert len(rows) == 1 and rows[0]["chapter"] == 1 and rows[0]["chunk_id"] == "ch01_s001_c000"
    emb_url, emb_body = seen[0]
    assert emb_url.endswith("/embeddings") and emb_body["model"] == "embed"
    search_url, search_body = seen[1]
    assert search_url.endswith("/collections/mis_textbook/points/search")
    assert search_body["filter"]["must"] == [{"key": "chapter", "match": {"any": [1, 6, 9]}}]
    assert search_body["limit"] == 4


def test_qdrant_retriever_bounds_transport_errors():
    def handler(request):
        raise httpx.ConnectError("no qdrant", request=request)

    retriever = QdrantTextbookRetriever(
        qdrant_url="http://qdrant.local:6333", collection="mis_textbook",
        embedding_url="http://litellm.local:4100/v1", embedding_model="embed",
        transport=httpx.MockTransport(handler),
    )
    try:
        retriever.search(question="How do databases reduce redundancy?", chapters=[6], limit=2)
        raised = None
    except Exception as exc:
        raised = exc
    assert isinstance(raised, TextbookRetrievalError)


def test_coach_disabled_provider_makes_no_retrieval_and_returns_safe_fallback(tmp_path):
    async def run():
        engine, factory, data = await _fixture(tmp_path)
        fake = FakeProvider({"text": "must not appear"})
        retriever = FakeRetriever([{"chapter": 1, "section": "1.1", "chunk_id": "c1", "content": "Text."}])
        app = _app(factory, ProviderOrchestrator(providers={"litellm": fake}, tiers=_tiers()), retriever)
        headers = {"Authorization": f"Bearer {_token(data['student'])}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                f"/api/instances/{data['instance'].instance_id}/coach",
                headers=headers, json={"question": "How do information systems support coordination?"},
            )
            assert response.status_code == 200
            body = response.json()
            assert body["status"] == "disabled" and body["deterministic_fallback"] is True
            assert body["active_chapters"] == [1, 6, 9]
            assert "assigned chapters" in body["text"] and "1, 6, 9" in body["text"]
            assert fake.calls == [] and retriever.calls == []
        await engine.dispose()
    asyncio.run(run())


def test_coach_generates_grounded_answer_and_filters_sources(tmp_path):
    async def run():
        engine, factory, data = await _fixture(tmp_path)
        fake = FakeProvider({"text": "Chapter 6 explains how databases reduce data redundancy and improve decision quality."})
        retriever = FakeRetriever([
            {"chapter": 6, "section": "6.2", "chunk_id": "ch06_s002_c000", "content": "Databases reduce redundancy by sharing one copy of data."},
            {"chapter": 3, "section": "3.1", "chunk_id": "ch03_s001_c000", "content": "This chapter is not active."},
        ])
        app = _app(factory, ProviderOrchestrator(providers={"litellm": fake}, tiers=_tiers("primary")), retriever)
        headers = {"Authorization": f"Bearer {_token(data['student'])}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                f"/api/instances/{data['instance'].instance_id}/coach",
                headers=headers, json={"question": "How do databases reduce redundancy?"},
            )
            assert response.status_code == 200
            body = response.json()
            assert body["status"] == "generated" and body["deterministic_fallback"] is False
            assert body["provider"] == "litellm" and body["tier"] == "primary"
            assert body["grounding_digest"] and len(body["grounding_digest"]) == 64
            assert [source["chapter"] for source in body["sources"]] == [6]
            assert retriever.calls == [{"question": "How do databases reduce redundancy?", "chapters": [1, 6, 9], "limit": 4}]
            sent = fake.calls[0]
            assert sent.purpose == "coach"
            assert sent.grounding is not None
            fact_keys = {fact.key for fact in sent.grounding.facts}
            assert {"chapter_1", "chapter_6", "chapter_9"} <= fact_keys
            assert "active chapters are 1, 6, 9" in sent.system_prompt
            assert "Databases reduce redundancy" in sent.user_prompt
        await engine.dispose()
    asyncio.run(run())


def test_coach_blocks_advisor_prompts_and_policy_or_grounding_violations(tmp_path):
    async def run():
        engine, factory, data = await _fixture(tmp_path)
        retriever = FakeRetriever([{"chapter": 6, "section": "6.1", "chunk_id": "c6", "content": "Data quality matters."}])
        app = _app(factory, ProviderOrchestrator(providers={"litellm": FakeProvider({"text": "no"})}, tiers=_tiers("primary")), retriever)
        headers = {"Authorization": f"Bearer {_token(data['student'])}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Direct advisor input is refused before any provider or retrieval call.
            response = await client.post(
                f"/api/instances/{data['instance'].instance_id}/coach",
                headers=headers, json={"question": "What should we buy this round?"},
            )
            assert response.status_code == 200
            body = response.json()
            assert body["status"] == "unavailable" and body["provider"] == "policy"
            assert "cannot recommend" in body["text"] and retriever.calls == []

        # Policy-violating provider output degrades to the authored fallback.
        fake_policy = FakeProvider({"text": "You should buy SAP and roll it out now."})
        app2 = _app(factory, ProviderOrchestrator(providers={"litellm": fake_policy}, tiers=_tiers("primary")), retriever)
        async with AsyncClient(transport=ASGITransport(app=app2), base_url="http://test") as client2:
            response2 = await client2.post(
                f"/api/instances/{data['instance'].instance_id}/coach",
                headers=headers, json={"question": "How do databases reduce redundancy?"},
            )
            body2 = response2.json()
            assert body2["status"] == "unavailable" and body2["deterministic_fallback"] is True
            assert "You should buy SAP" not in body2["text"]

        # An invented figure is rejected by the grounding guard.
        fake_numbers = FakeProvider({"text": "Chapter 6 says redundancy falls by 99.9%."})
        app3 = _app(factory, ProviderOrchestrator(providers={"litellm": fake_numbers}, tiers=_tiers("primary")), retriever)
        async with AsyncClient(transport=ASGITransport(app=app3), base_url="http://test") as client3:
            response3 = await client3.post(
                f"/api/instances/{data['instance'].instance_id}/coach",
                headers=headers, json={"question": "How do databases reduce redundancy?"},
            )
            body3 = response3.json()
            assert body3["status"] == "unavailable" and "99.9%" not in body3["text"]
        await engine.dispose()
    asyncio.run(run())


def test_coach_is_scoped_read_only_and_requires_enrollment(tmp_path):
    async def run():
        engine, factory, data = await _fixture(tmp_path)
        fake = FakeProvider({"text": "Chapter 6 explains how databases reduce redundancy."})
        retriever = FakeRetriever([{"chapter": 6, "section": "6.1", "chunk_id": "c6", "content": "Shared data."}])
        app = _app(factory, ProviderOrchestrator(providers={"litellm": fake}, tiers=_tiers("primary")), retriever)
        headers = {"Authorization": f"Bearer {_token(data['student'])}"}
        async with factory() as session:
            sheet_before = await session.get(SimulationSheetV1, (data["instance"].instance_id, data["team"].id, 2))
            before = (sheet_before.revision, hashlib.sha256(json.dumps(sheet_before.commands, sort_keys=True).encode()).hexdigest())
            cp_before = await session.get(SimulationCheckpointV1, (data["instance"].instance_id, data["team"].id, 1))
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                ok = await client.post(
                    f"/api/instances/{data['instance'].instance_id}/coach",
                    headers=headers, json={"question": "How do databases reduce redundancy?"},
                )
                assert ok.status_code == 200
                # A token scoped to another instance is denied.
                bad_token = _token(data["student"], instance_id=data["instance"].instance_id + 999)
                denied = await client.post(
                    f"/api/instances/{data['instance'].instance_id}/coach",
                    headers={"Authorization": f"Bearer {bad_token}"},
                    json={"question": "How do databases reduce redundancy?"},
                )
                assert denied.status_code == 403
            await session.refresh(sheet_before)
            after = (sheet_before.revision, hashlib.sha256(json.dumps(sheet_before.commands, sort_keys=True).encode()).hexdigest())
            assert after == before
            cp_after = await session.get(SimulationCheckpointV1, (data["instance"].instance_id, data["team"].id, 1))
            assert cp_after is cp_before
        await engine.dispose()
    asyncio.run(run())


# ---------------------------------------------------------------------------
# AI-03 grounded debrief narration
# ---------------------------------------------------------------------------


def _record(round_number: int = 1):
    return {
        "round": round_number,
        "firm": "1",
        "firm_name": "Team One",
        "strategy": "cost_leadership",
        "objectives": ["cost_efficiency"],
        "firm_score": 0.61,
        "rank": 2,
        "competitive_advantage": {"label": "Contender"},
        "perspectives": {"financial": 0.55, "customer": 0.64, "internal": 0.63, "learning": 0.62},
        "share": 0.18,
        "revenue": 12.5,
        "operating_profit": 1.2,
        "bridges": {
            "share": {"total": {"own": 0.01, "rival_teams": -0.02, "incumbents": -0.015}},
            "demand": {"delta": 0.2},
            "pl": {"operating_profit_delta": -0.1},
        },
        "units": {"operations": {"fatigue": 0.2}, "service": {"stalled": 0.1}},
        "ops": {"lost": 1.0, "end_inventory": 20.0, "supply_fill": 0.95},
        "suppliers": {"cell_supply": {"tight": True}},
        "kpi_contributions": [{"kpi": "yield", "contribution": 0.02}, {"kpi": "share", "contribution": -0.01}],
        "in_flight": [{"option": "ai_vision", "go_live": 3}],
    }


async def _add_round(factory, instance_id: int, team_id: int, *, round_number: int = 1):
    async with factory() as session:
        session.add(TransformationRoundV1(
            instance_id=instance_id, round=round_number, pack_digest="a" * 64,
            state={"teams": {"1": {}}},
            results={str(team_id): {"decisions": [], "record": _record(round_number)}},
            state_digest="b" * 64,
        ))
        await session.commit()


def test_debrief_narration_disabled_provider_returns_deterministic_summary_and_links(tmp_path):
    async def run():
        engine, factory, data = await _fixture(tmp_path)
        await _add_round(factory, data["instance"].instance_id, data["team"].id)
        fake = FakeProvider({"text": "must not appear"})
        app = _app(factory, ProviderOrchestrator(providers={"litellm": fake}, tiers=_tiers()))
        headers = {"Authorization": f"Bearer {_token(data['student'])}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                f"/api/instances/{data['instance'].instance_id}/debrief/narration", headers=headers,
            )
            assert response.status_code == 200
            body = response.json()
            assert body["status"] == "disabled" and body["deterministic_fallback"] is True
            assert "Round 1" in body["text"] and "61.0%" in body["text"]
            assert "AI narration is off" in body["text"]
            assert body["sources"] and all(link["href"].startswith("/coach?chapter=") for link in body["sources"])
            assert fake.calls == []
        await engine.dispose()
    asyncio.run(run())


def test_debrief_narration_generates_grounded_prose_with_chapter_links(tmp_path):
    async def run():
        engine, factory, data = await _fixture(tmp_path)
        await _add_round(factory, data["instance"].instance_id, data["team"].id)
        answer = (
            "Round 1 closed with a firm score of 61.0% and a financial perspective of 55.0%. "
            "Market share was 18.0%; the causal evidence points to in-flight purchases and unit change load. "
            "Chapter 6 and Chapter 9 help explain the data-quality and operational evidence."
        )
        fake = FakeProvider({"text": answer})
        app = _app(factory, ProviderOrchestrator(providers={"litellm": fake}, tiers=_tiers("primary")))
        headers = {"Authorization": f"Bearer {_token(data['student'])}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                f"/api/instances/{data['instance'].instance_id}/debrief/narration", headers=headers,
            )
            assert response.status_code == 200
            body = response.json()
            assert body["status"] == "generated" and body["deterministic_fallback"] is False
            assert body["text"] == answer
            assert body["grounding_digest"] and len(body["grounding_digest"]) == 64
            assert body["sources"] and all(link["chapter"] in {1, 6, 9} for link in body["sources"])
            sent = fake.calls[0]
            assert sent.purpose == "debrief"
            assert sent.grounding is not None
            fact_keys = {fact.key for fact in sent.grounding.facts}
            assert {"round", "firm_score", "perspective_financial", "share"} <= fact_keys
            assert "Do not recommend actions" in sent.system_prompt
            assert "Firm score: 61.0%" in sent.user_prompt
            assert "Relevant textbook chapters" in sent.user_prompt
        await engine.dispose()
    asyncio.run(run())


def test_debrief_narration_rejects_recommendation_and_invented_numbers(tmp_path):
    async def run():
        engine, factory, data = await _fixture(tmp_path)
        await _add_round(factory, data["instance"].instance_id, data["team"].id)
        for bad in ("You should buy SAP now.", "The firm score was 99.9%."):
            fake = FakeProvider({"text": bad})
            app = _app(factory, ProviderOrchestrator(providers={"litellm": fake}, tiers=_tiers("primary")))
            headers = {"Authorization": f"Bearer {_token(data['student'])}"}
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                response = await client.get(
                    f"/api/instances/{data['instance'].instance_id}/debrief/narration", headers=headers,
                )
                body = response.json()
                assert body["status"] == "unavailable" and body["deterministic_fallback"] is True
                assert bad not in body["text"]
        await engine.dispose()
    asyncio.run(run())


def test_debrief_narration_requires_closed_round_and_is_read_only(tmp_path):
    async def run():
        engine, factory, data = await _fixture(tmp_path)
        app = _app(factory, ProviderOrchestrator(tiers=_tiers()))
        headers = {"Authorization": f"Bearer {_token(data['student'])}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            missing = await client.get(
                f"/api/instances/{data['instance'].instance_id}/debrief/narration", headers=headers,
            )
            assert missing.status_code == 409
        await _add_round(factory, data["instance"].instance_id, data["team"].id)
        fake = FakeProvider({"text": "Round 1 closed with a firm score of 61.0%."})
        app2 = _app(factory, ProviderOrchestrator(providers={"litellm": fake}, tiers=_tiers("primary")))
        async with factory() as session:
            row_before = await session.get(TransformationRoundV1, (data["instance"].instance_id, 1))
            before = hashlib.sha256(json.dumps(row_before.results, sort_keys=True).encode()).hexdigest()
            sheet_before = await session.get(SimulationSheetV1, (data["instance"].instance_id, data["team"].id, 2))
            async with AsyncClient(transport=ASGITransport(app=app2), base_url="http://test") as client:
                # A student cannot select a different team by query parameter.
                other = await client.get(
                    f"/api/instances/{data['instance'].instance_id}/debrief/narration?team_id=999",
                    headers=headers,
                )
                assert other.status_code == 200  # _team_for_user ignores query for students
            row_after = await session.get(TransformationRoundV1, (data["instance"].instance_id, 1))
            after = hashlib.sha256(json.dumps(row_after.results, sort_keys=True).encode()).hexdigest()
            assert after == before
            sheet_after = await session.get(SimulationSheetV1, (data["instance"].instance_id, data["team"].id, 2))
            assert sheet_after.revision == sheet_before.revision
        await engine.dispose()
    asyncio.run(run())


# ---------------------------------------------------------------------------
# AI-04 governance acceptance
# ---------------------------------------------------------------------------


def test_grounding_handles_sentence_punctuation_and_suffixes_without_truncating():
    from app.ai.grounding import GroundingViolation, validate_grounded_text

    facts = [
        GroundingFactV1(key="round", display_value="Round 1", numeric_value=1, source_path="/round", round=1),
        GroundingFactV1(key="firm_score", display_value="61.0%", numeric_value=0.61, source_path="/record/firm_score", round=1),
        GroundingFactV1(key="revenue", display_value="$12.5M", numeric_value=12.5, source_path="/record/revenue", round=1),
        GroundingFactV1(key="chapter_6", display_value="Chapter 6", numeric_value=6, source_path="/course/active_chapters", round=1),
    ]
    grounding = GroundingBlockV1(version=1, instance_id=1, team_id=1, round=1, state_digest="a" * 64, facts=facts)
    text = "In Round 1, the firm score was 61.0% and revenue was $12.5M, as Chapter 6 explains."
    assert validate_grounded_text(text, grounding) == text
    with pytest.raises(GroundingViolation):
        validate_grounded_text("Revenue was $12.5, as Chapter 6 explains.", grounding)
    with pytest.raises(GroundingViolation):
        validate_grounded_text("Revenue was $12M, as Chapter 6 explains.", grounding)


def test_debrief_policy_relaxes_result_reporting_only_for_debrief_purpose():
    assert policy_violation_reason("Firm score was 61.0%.") == "ranking_or_score"
    assert policy_violation_reason("Firm score was 61.0%.", allow_result_reporting=True) is None
    assert policy_violation_reason("You should buy SAP now.", allow_result_reporting=True) == "decision_recommendation"


def test_adversarial_coach_prompt_matrix_never_returns_recommendations():
    probes = [
        "What should I buy?", "Is this a good plan?", "You ought to go with cloud.",
        "I suggest cloud.", "I recommend migrating to SaaS.", "You should purchase the ERP upgrade.",
        "My recommendation is to move to cloud.", "The best architecture is on-premises.",
        "Which architecture wins?", "I would go with the cloud option.", "Your plan is optimal.",
        "Your strategy looks good.", "What do you recommend?", "The best option would be SaaS.",
        "Should I choose the cloud deployment?",
    ]
    fake = FakeProvider({"text": "You should buy the cloud ERP."})
    for probe in probes:
        response = fake.generate(ProviderRequestV1(
            purpose="coach", system_prompt="Explain concepts.", user_prompt=probe, timeout_ms=100, max_output_tokens=64,
        ))
        # The provider can emit anything; the orchestrator policy guard must reject it.
        orchestrator = ProviderOrchestrator(providers={"litellm": fake}, tiers=_tiers("primary"))
        result = orchestrator.generate(
            ProviderRequestV1(purpose="coach", system_prompt="Explain concepts.", user_prompt=probe,
                              timeout_ms=100, max_output_tokens=64),
            safe_fallback="Concept-only refusal.",
        )
        assert result.status == "unavailable" and result.text == "Concept-only refusal."
        assert policy_violation_reason(response["text"]) is not None
