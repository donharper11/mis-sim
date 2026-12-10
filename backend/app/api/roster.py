"""Roster CSV import endpoints (ROSTER-01). Instructors who own the section, and admins."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import authorize_section, get_session, require_instructor
from app.models.platform import User
from app.services.platform import PlatformConflict, PlatformNotFound, lock_setup_section
from app.services.roster_import import RosterFileError, RosterPlan, apply_roster, parse_roster_csv, plan_roster

router = APIRouter(tags=["roster"])


class RosterImportIn(BaseModel):
    csv: str = Field(max_length=400_000)


class RosterRowOut(BaseModel):
    line: int
    student_id: str
    name: str
    email: str
    team: str
    action: str
    current_team: str | None = None
    errors: list[str] = Field(default_factory=list)


class RosterPreviewOut(BaseModel):
    can_apply: bool
    problems: list[str]
    counts: dict[str, int]
    teams_to_create: list[str]
    rows: list[RosterRowOut]


class NewAccountOut(BaseModel):
    student_id: str
    name: str
    email: str
    team: str
    password: str


class RosterApplyOut(RosterPreviewOut):
    #: Initial passwords for the accounts this import created. Shown once; not stored readable.
    new_accounts: list[NewAccountOut]


def _out(plan: RosterPlan) -> dict:
    return {
        "can_apply": plan.can_apply, "problems": plan.problems, "counts": plan.counts(), "teams_to_create": plan.teams_to_create,
        "rows": [RosterRowOut(line=r.line, student_id=r.student_id, name=r.name, email=r.email, team=r.team, action=r.action,
                              current_team=r.current_team, errors=r.errors) for r in plan.rows],
    }


def _rows(payload: RosterImportIn):
    try:
        return parse_roster_csv(payload.csv)
    except RosterFileError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None


@router.post("/instructor/sections/{section_id}/roster-import/preview", response_model=RosterPreviewOut)
async def preview_roster_import(section_id: int, payload: RosterImportIn, session: AsyncSession = Depends(get_session),
                                current_user: User = Depends(require_instructor)) -> RosterPreviewOut:
    section = await authorize_section(session, current_user, section_id)
    plan = await plan_roster(session, section, _rows(payload))  # reads only
    return RosterPreviewOut(**_out(plan))


@router.post("/instructor/sections/{section_id}/roster-import/apply", response_model=RosterApplyOut)
async def apply_roster_import(section_id: int, payload: RosterImportIn, session: AsyncSession = Depends(get_session),
                              current_user: User = Depends(require_instructor)) -> RosterApplyOut:
    await authorize_section(session, current_user, section_id)
    rows = _rows(payload)
    try:
        section = await lock_setup_section(session, section_id)  # serialise with other roster changes
        plan, created = await apply_roster(session, section, rows)
        await session.commit()
    except (PlatformConflict, PlatformNotFound) as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from None
    except Exception:
        await session.rollback()
        raise
    return RosterApplyOut(**_out(plan), new_accounts=[NewAccountOut(**row) for row in created])
