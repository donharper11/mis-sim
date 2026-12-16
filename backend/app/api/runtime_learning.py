"""Learning views: process walks and vendor demos from the case pack, and per-student progress.

Content is read from the pack bound to the instance. Progress is stored
per student. Neither changes the score (design/12 D2, design/13 Q6).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_instance, get_current_user, get_session
from app.casepack.registry import pack_root
from app.learning.data_hub import load_data_hub
from app.learning.unit_briefs import load_unit_briefs
from app.learning.demos import load_demos
from app.learning.lessons import load_lessons
from app.learning.walks import LearningContentError, load_walks
from app.models.learning import LearningProgress
from app.models.platform import Casepack, SimulationInstance, User

router = APIRouter(tags=["learning-runtime"])

ITEM = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
MAX_STATE_BYTES = 32_000


class ProgressIn(BaseModel):
    state: dict[str, Any] = Field(default_factory=dict)


class ProgressOut(BaseModel):
    instance_id: int
    items: dict[str, dict[str, Any]] = Field(default_factory=dict)


class WalkProcessOut(BaseModel):
    id: str
    name: str
    scene: str
    walk: dict[str, Any]


class WalksOut(BaseModel):
    processes: list[WalkProcessOut] = Field(default_factory=list)
    movers: dict[str, str] = Field(default_factory=dict)


def _pack_directory(row: Casepack, unavailable: str = "Process walks for this case could not be loaded.") -> Path:
    """The registered pack directory, and only if it still sits under the pack root."""
    candidate = Path(row.path).expanduser().resolve()
    base = pack_root().resolve()
    try:
        candidate.relative_to(base)
    except ValueError:
        raise HTTPException(status_code=500, detail=unavailable) from None
    if not candidate.is_dir():
        raise HTTPException(status_code=500, detail=unavailable)
    return candidate


@router.get("/instances/{instance_id}/learning/walks", response_model=WalksOut)
async def read_walks(
    instance: SimulationInstance = Depends(get_current_instance),
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> WalksOut:
    row = await session.scalar(select(Casepack).where(
        Casepack.pack_key == instance.pack_key,
        Casepack.pack_version == instance.pack_version,
    ))
    if row is None:
        raise HTTPException(status_code=404, detail="This section's case content is not registered.")
    try:
        payload = load_walks(_pack_directory(row))
    except LearningContentError:
        raise HTTPException(status_code=500, detail="Process walks for this case could not be loaded.") from None
    return WalksOut.model_validate(payload)


class DemosOut(BaseModel):
    options: list[dict[str, Any]] = Field(default_factory=list)
    demos: list[dict[str, Any]] = Field(default_factory=list)


@router.get("/instances/{instance_id}/learning/demos", response_model=DemosOut)
async def read_demos(
    instance: SimulationInstance = Depends(get_current_instance),
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> DemosOut:
    unavailable = "Vendor demos for this case could not be loaded."
    row = await session.scalar(select(Casepack).where(
        Casepack.pack_key == instance.pack_key,
        Casepack.pack_version == instance.pack_version,
    ))
    if row is None:
        raise HTTPException(status_code=404, detail="This section's case content is not registered.")
    try:
        payload = load_demos(_pack_directory(row, unavailable))
    except LearningContentError:
        raise HTTPException(status_code=500, detail=unavailable) from None
    return DemosOut.model_validate(payload)


class LessonsOut(BaseModel):
    lessons: list[dict[str, Any]] = Field(default_factory=list)


@router.get("/instances/{instance_id}/learning/lessons", response_model=LessonsOut)
async def read_lessons(
    instance: SimulationInstance = Depends(get_current_instance),
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> LessonsOut:
    unavailable = "The sample lesson for this case could not be loaded."
    row = await session.scalar(select(Casepack).where(
        Casepack.pack_key == instance.pack_key,
        Casepack.pack_version == instance.pack_version,
    ))
    if row is None:
        raise HTTPException(status_code=404, detail="This section's case content is not registered.")
    try:
        payload = load_lessons(_pack_directory(row, unavailable))
    except LearningContentError:
        raise HTTPException(status_code=500, detail=unavailable) from None
    return LessonsOut.model_validate(payload)


class DataHubOut(BaseModel):
    lede: str = ""
    entities: list[dict[str, Any]] = Field(default_factory=list)
    stores: list[dict[str, Any]] = Field(default_factory=list)
    unlocks: list[dict[str, Any]] = Field(default_factory=list)
    flows: list[dict[str, Any]] = Field(default_factory=list)
    rules: list[dict[str, Any]] = Field(default_factory=list)


@router.get("/instances/{instance_id}/learning/data-hub", response_model=DataHubOut)
async def read_data_hub(
    instance: SimulationInstance = Depends(get_current_instance),
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> DataHubOut:
    unavailable = "The data hub for this case could not be loaded."
    row = await session.scalar(select(Casepack).where(
        Casepack.pack_key == instance.pack_key,
        Casepack.pack_version == instance.pack_version,
    ))
    if row is None:
        raise HTTPException(status_code=404, detail="This section's case content is not registered.")
    try:
        payload = load_data_hub(_pack_directory(row, unavailable))
    except LearningContentError:
        raise HTTPException(status_code=500, detail=unavailable) from None
    return DataHubOut.model_validate(payload)


class UnitBriefsOut(BaseModel):
    lede: str = ""
    source: str = ""
    units: list[dict[str, Any]] = Field(default_factory=list)


@router.get("/instances/{instance_id}/learning/unit-briefs", response_model=UnitBriefsOut)
async def read_unit_briefs(
    instance: SimulationInstance = Depends(get_current_instance),
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> UnitBriefsOut:
    unavailable = "The unit briefs for this case could not be loaded."
    row = await session.scalar(select(Casepack).where(
        Casepack.pack_key == instance.pack_key,
        Casepack.pack_version == instance.pack_version,
    ))
    if row is None:
        raise HTTPException(status_code=404, detail="This section's case content is not registered.")
    try:
        payload = load_unit_briefs(_pack_directory(row, unavailable))
    except LearningContentError:
        raise HTTPException(status_code=500, detail=unavailable) from None
    return UnitBriefsOut.model_validate(payload)


@router.get("/instances/{instance_id}/learning", response_model=ProgressOut)
async def read_progress(
    instance: SimulationInstance = Depends(get_current_instance),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ProgressOut:
    rows = (await session.scalars(select(LearningProgress).where(
        LearningProgress.user_id == current_user.id,
        LearningProgress.instance_id == instance.instance_id,
    ))).all()
    return ProgressOut(instance_id=instance.instance_id, items={row.item: row.state or {} for row in rows})


@router.put("/instances/{instance_id}/learning/{item}", response_model=ProgressOut)
async def save_progress(
    item: str,
    payload: ProgressIn,
    instance: SimulationInstance = Depends(get_current_instance),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ProgressOut:
    if not ITEM.match(item):
        raise HTTPException(status_code=422, detail="Unknown learning item")
    if len(json.dumps(payload.state)) > MAX_STATE_BYTES:
        raise HTTPException(status_code=413, detail="Progress is too large to save")
    row = await session.scalar(select(LearningProgress).where(
        LearningProgress.user_id == current_user.id,
        LearningProgress.instance_id == instance.instance_id,
        LearningProgress.item == item,
    ))
    if row is None:
        row = LearningProgress(user_id=current_user.id, instance_id=instance.instance_id, item=item, state=payload.state)
        session.add(row)
    else:
        row.state = payload.state
    await session.commit()
    return ProgressOut(instance_id=instance.instance_id, items={item: payload.state})
