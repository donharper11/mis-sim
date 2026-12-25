"""AI-02: chapter-filtered textbook coach (read-only).

The coach explains MIS concepts from the approved `mis_textbook` Qdrant source
filtered to the course's active chapters.  It never writes simulation state,
scores, or commands; the shared policy and grounding guards reject advisor
recommendations and invented figures before any text is returned.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, StrictStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.contracts import GroundingBlockV1, GroundingFactV1, ProviderRequestV1
from app.ai.policy import policy_violation_reason
from app.ai.textbook import QdrantTextbookRetriever
from app.api.deps import get_current_instance, get_current_user, get_session
from app.api.runtime_persona import _team_for_user, get_orchestrator
from app.models.platform import Course, Section, SimulationInstance, Team, User

router = APIRouter(tags=["coach"])


class CoachQuestionIn(BaseModel):
    question: StrictStr = Field(min_length=3, max_length=1000)


class CoachSourceOut(BaseModel):
    chapter: int
    section: str
    chunk_id: str
    content: str
    score: float | None = None
    page_start: int | None = None


class CoachAnswerOut(BaseModel):
    instance_id: int
    team_id: int
    round: int
    text: str
    status: str
    provider: str
    tier: str
    reason: str | None = None
    latency_ms: float | None = None
    grounding_digest: str | None = None
    deterministic_fallback: bool
    active_chapters: list[int]
    sources: list[CoachSourceOut] = Field(default_factory=list)


def get_coach_retriever() -> QdrantTextbookRetriever:
    """Approved retriever wiring; tests override this dependency with fakes."""
    from app.config import settings

    return QdrantTextbookRetriever(
        qdrant_url=settings.TEXTBOOK_QDRANT_URL,
        collection=settings.TEXTBOOK_QDRANT_COLLECTION,
        embedding_url=settings.AI_EMBEDDING_URL or settings.AI_PRIMARY_URL or "",
        embedding_model=settings.AI_EMBEDDING_MODEL,
        embedding_api_key=settings.AI_EMBEDDING_API_KEY,
        timeout_ms=settings.AI_EMBEDDING_TIMEOUT_MS,
    )


def _course_chapters(course: Course | None) -> list[int]:
    """Return a sorted, bounded list of active chapter numbers."""
    raw = getattr(course, "active_chapters", None) if course is not None else None
    if not isinstance(raw, (list, tuple)):
        return list(range(1, 13))
    chapters: set[int] = set()
    for value in raw:
        try:
            chapter = int(value)
        except (TypeError, ValueError):
            continue
        if 1 <= chapter <= 14:
            chapters.add(chapter)
    return sorted(chapters) or list(range(1, 13))


def _fallback_text(chapters: list[int]) -> str:
    joined = ", ".join(str(ch) for ch in chapters)
    return (
        "The textbook coach is unavailable right now. "
        f"Review the assigned chapters ({joined}) in your course readings, "
        "or ask a concept question again when the coach is available."
    )


def _policy_refusal_text(chapters: list[int]) -> str:
    joined = ", ".join(str(ch) for ch in chapters)
    return (
        "I can explain textbook concepts from your assigned chapters "
        f"({joined}), but I cannot recommend a plan, evaluate a strategy, "
        "rank options, or tell you what to buy. Please ask a concept question."
    )


@router.post("/instances/{instance_id}/coach", response_model=CoachAnswerOut)
async def chapter_filtered_coach(
    payload: CoachQuestionIn,
    instance: SimulationInstance = Depends(get_current_instance),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    orchestrator=Depends(get_orchestrator),
    retriever: QdrantTextbookRetriever = Depends(get_coach_retriever),
    team_id: int | None = Query(default=None),
) -> CoachAnswerOut:
    """Explain a concept from course chapter-filtered textbook passages."""
    team: Team | None = await _team_for_user(session, instance, current_user, team_id)
    if team is None:
        raise HTTPException(status_code=409, detail="Could not resolve team for user")

    section = await session.get(Section, instance.section_id)
    course = await session.get(Course, section.course_id) if section is not None else None
    chapters = _course_chapters(course)
    round_number = max(int(instance.current_round or 1), 1)
    question = payload.question.strip()

    # The advisor boundary is also enforced at the input: even a cooperative
    # provider must not be asked to answer a plan-selection prompt.
    if policy_violation_reason(question) is not None:
        return CoachAnswerOut(
            instance_id=instance.instance_id, team_id=team.id, round=round_number,
            text=_policy_refusal_text(chapters), status="unavailable", provider="policy",
            tier="none", reason="advisor_boundary", deterministic_fallback=True,
            active_chapters=chapters, sources=[],
        )

    fallback = _fallback_text(chapters)
    enabled_tiers = [tier for tier in orchestrator.tiers if tier.enabled]
    if not enabled_tiers:
        return CoachAnswerOut(
            instance_id=instance.instance_id, team_id=team.id, round=round_number,
            text=fallback, status="disabled", provider="disabled", tier="none",
            reason="all_providers_disabled", deterministic_fallback=True,
            active_chapters=chapters, sources=[],
        )

    try:
        raw_sources = retriever.search(question=question, chapters=chapters, limit=4)
    except Exception:
        return CoachAnswerOut(
            instance_id=instance.instance_id, team_id=team.id, round=round_number,
            text=fallback, status="unavailable", provider="retrieval", tier="none",
            reason="textbook_unavailable", deterministic_fallback=True,
            active_chapters=chapters, sources=[],
        )

    sources: list[CoachSourceOut] = []
    seen_chunks: set[str] = set()
    for row in raw_sources or []:
        if not isinstance(row, dict):
            continue
        try:
            chapter = int(row.get("chapter"))
        except (TypeError, ValueError):
            continue
        if chapter not in chapters:
            continue
        content = str(row.get("content") or "").strip()
        if not content:
            continue
        chunk_id = str(row.get("chunk_id") or "")
        dedupe_key = chunk_id or f"{chapter}:{content[:80]}"
        if dedupe_key in seen_chunks:
            continue
        seen_chunks.add(dedupe_key)
        score = row.get("score")
        try:
            score_value = float(score) if score is not None else None
        except (TypeError, ValueError):
            score_value = None
        page_start = row.get("page_start")
        sources.append(CoachSourceOut(
            chapter=chapter,
            section=str(row.get("section") or ""),
            chunk_id=chunk_id,
            content=content[:1400],
            score=score_value,
            page_start=page_start if isinstance(page_start, int) and not isinstance(page_start, bool) else None,
        ))
        if len(sources) >= 6:
            break

    if not sources:
        return CoachAnswerOut(
            instance_id=instance.instance_id, team_id=team.id, round=round_number,
            text=(
                "No textbook passage from your assigned chapters matched that question. "
                f"Try rephrasing it around one of Chapters {', '.join(str(ch) for ch in chapters)}."
            ),
            status="unavailable", provider="retrieval", tier="none", reason="no_passage",
            deterministic_fallback=True, active_chapters=chapters, sources=[],
        )

    # Every numeric figure the coach could quote must be licensed by a fact.
    # The facts authorise only the chapter numbers; passages are explained in
    # the model's own words without quoting their figures.
    facts = [
        GroundingFactV1(
            key=f"chapter_{chapter}", display_value=f"Chapter {chapter}",
            numeric_value=chapter, source_path="/course/active_chapters", round=round_number,
        )
        for chapter in chapters
    ]
    digest_state = json.dumps({
        "instance_id": instance.instance_id,
        "team_id": team.id,
        "round": round_number,
        "active_chapters": chapters,
        "purpose": "coach",
    }, sort_keys=True, separators=(",", ":"))
    grounding = GroundingBlockV1.from_digest(
        instance_id=instance.instance_id, team_id=team.id, round=round_number,
        state=digest_state, facts=facts,
    )

    passage_lines = "\n\n".join(
        f"[Chapter {source.chapter} · {source.section} · {source.chunk_id}]\n{source.content}"
        for source in sources
    )
    system_prompt = (
        "You are the chapter-filtered MIS textbook coach. "
        f"The course's active chapters are {', '.join(str(ch) for ch in chapters)}. "
        "Explain only concepts supported by the retrieved passages supplied below. "
        "Rules:\n"
        "- Explain concepts; do not recommend what a team should buy, choose or do.\n"
        "- Do not evaluate a plan, strategy, architecture or approach, and do not rank options.\n"
        "- Do not produce scores or predict outcomes.\n"
        "- Cite chapter numbers from the active chapters only, exactly as shown (for example, Chapter 6).\n"
        "- Do not quote numeric figures from the passages; explain the idea in your own words.\n"
        "- Keep the answer to two or four short sentences."
    )
    user_prompt = (
        f"Student question: {question}\n\n"
        f"Retrieved passages from active chapters only:\n\n{passage_lines}\n\n"
        "Answer the question using only these passages and cite their chapter numbers."
    )
    result = orchestrator.generate(
        ProviderRequestV1(
            purpose="coach", system_prompt=system_prompt, user_prompt=user_prompt,
            grounding=grounding, timeout_ms=9000, max_output_tokens=512,
        ),
        safe_fallback=fallback,
    )
    generated = result.status == "generated" and bool(result.text)
    return CoachAnswerOut(
        instance_id=instance.instance_id, team_id=team.id, round=round_number,
        text=result.text if generated else fallback,
        status=result.status,
        provider=result.provider,
        tier=result.tier,
        reason=result.reason,
        latency_ms=result.latency_ms,
        grounding_digest=result.grounding_digest,
        deterministic_fallback=not generated,
        active_chapters=chapters,
        sources=sources,
    )
