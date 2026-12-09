"""Learning views: per-student progress (process walks). Read and save only; no score effect."""

from __future__ import annotations

import json
import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_instance, get_current_user, get_session
from app.models.learning import LearningProgress
from app.models.platform import SimulationInstance, User

router = APIRouter(tags=["learning-runtime"])

ITEM = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
MAX_STATE_BYTES = 32_000


class ProgressIn(BaseModel):
    state: dict[str, Any] = Field(default_factory=dict)


class ProgressOut(BaseModel):
    instance_id: int
    items: dict[str, dict[str, Any]] = Field(default_factory=dict)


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
    body: ProgressIn,
    instance: SimulationInstance = Depends(get_current_instance),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ProgressOut:
    if not ITEM.match(item):
        raise HTTPException(status_code=422, detail="Unknown learning item")
    if len(json.dumps(body.state)) > MAX_STATE_BYTES:
        raise HTTPException(status_code=413, detail="Progress is too large to save")
    row = await session.scalar(select(LearningProgress).where(
        LearningProgress.user_id == current_user.id,
        LearningProgress.instance_id == instance.instance_id,
        LearningProgress.item == item,
    ))
    if row is None:
        row = LearningProgress(user_id=current_user.id, instance_id=instance.instance_id, item=item, state=body.state)
        session.add(row)
    else:
        row.state = body.state
    await session.commit()
    return ProgressOut(instance_id=instance.instance_id, items={item: body.state})
