"""Authenticated M2 hierarchy CRUD routes."""

from __future__ import annotations

import logging

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session
from app.casepack.registry import RegistryError, aresolve_runtime_pack
from app.models.platform import Course, Enrollment, Section, SimulationInstance, Team, User
from app.models.scheduling import RoundSchedule
from app.api.deps import authorize_course, authorize_section, get_current_instance, get_current_user, require_instructor, require_instructor_or_ta
from app.services.platform import (
    CourseService,
    DeletionBlocked,
    EnrollmentService,
    InstanceService,
    MAX_TEAMS_PER_SECTION,
    PlatformConflict,
    PlatformNotFound,
    SectionService,
    TeamService,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["platform"])


async def get_session():
    async with async_session() as session:
        yield session


class CourseIn(BaseModel):
    course_code: str
    course_name: str
    academic_year: str
    semester: str
    instructor_id: int | None = None
    active_chapters: list[int] = Field(default_factory=lambda: list(range(1, 13)))
    is_active: bool = True


class SectionIn(BaseModel):
    section_code: str
    section_name: str
    max_teams: int = Field(default=8, gt=0, le=MAX_TEAMS_PER_SECTION)
    team_size_min: int = Field(default=2, ge=1)
    team_size_max: int = Field(default=6, ge=1)
    is_active: bool = True

    @model_validator(mode="after")
    def validate_team_bounds(self):
        if self.team_size_min > self.team_size_max:
            raise ValueError("The smallest team size cannot be larger than the largest team size.")
        return self


class InstanceIn(BaseModel):
    pack_key: str
    pack_version: str
    current_round: int = Field(default=0, ge=0)
    total_rounds: int = Field(default=6, gt=0)
    status: str = "setup"
    settings: dict = Field(default_factory=dict)
    started_at: datetime | None = None
    completed_at: datetime | None = None


class TeamIn(BaseModel):
    section_id: int | None = None
    name: str


class EnrollmentIn(BaseModel):
    user_id: int
    team_id: int | None = None
    role: str = "student"
    is_active: bool = True


class RowOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class CourseOut(RowOut):
    id: int
    course_code: str
    course_name: str
    academic_year: str
    semester: str
    instructor_id: int
    active_chapters: list[int]
    is_active: bool


class SectionOut(RowOut):
    id: int
    course_id: int
    section_code: str
    section_name: str
    max_teams: int
    team_size_min: int
    team_size_max: int
    is_active: bool


class InstanceOut(RowOut):
    instance_id: int
    section_id: int
    pack_key: str
    pack_version: str
    pack_digest: str | None
    current_round: int
    total_rounds: int
    status: str
    settings: dict
    started_at: datetime | None
    completed_at: datetime | None


class ScheduleOut(RowOut):
    id: int
    instance_id: int
    round_number: int
    start_at: datetime
    deadline: datetime
    auto_advance: bool
    grace_period_minutes: int
    decisions_locked: bool
    lock_reason: str | None
    locked_at: datetime | None
    advanced_at: datetime | None


class TeamOut(RowOut):
    id: int
    section_id: int
    instance_id: int
    name: str
    created_by: int | None


class EnrollmentOut(RowOut):
    id: int
    user_id: int
    section_id: int
    team_id: int | None
    role: str
    enrolled_at: datetime
    is_active: bool


def _error(exc: Exception) -> HTTPException:
    if isinstance(exc, HTTPException):
        return exc
    if isinstance(exc, PlatformNotFound):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, (PlatformConflict, DeletionBlocked)):
        return HTTPException(status_code=409, detail=str(exc))
    # Anything else is unexpected: log it with its details, and give the user a plain
    # sentence. Exception text (for example SQL from the database driver) never reaches the UI.
    logger.exception("Unexpected error in %s", __name__)
    return HTTPException(status_code=500, detail="This change could not be saved, and nothing was changed. Please try again.")


@router.post("/courses", response_model=CourseOut, status_code=201)
async def create_course(payload: CourseIn, session: AsyncSession = Depends(get_session), current_user: User = Depends(require_instructor)):
    try:
        values = payload.model_dump()
        values["instructor_id"] = current_user.id if current_user.role == "instructor" else values["instructor_id"]
        if values["instructor_id"] is None:
            raise PlatformConflict("Choose the instructor who will own this course.")
        row = await CourseService.create(session, **values)
        await session.commit()
        return row
    except Exception as exc:
        await session.rollback()
        raise _error(exc) from exc


@router.get("/courses/{course_id}", response_model=CourseOut)
async def read_course(course_id: int, session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    try:
        await authorize_course(session, current_user, course_id)
        return await CourseService.read(session, course_id)
    except Exception as exc:
        raise _error(exc) from exc


@router.post("/courses/{course_id}/sections", response_model=SectionOut, status_code=201)
async def create_section(course_id: int, payload: SectionIn, session: AsyncSession = Depends(get_session), current_user: User = Depends(require_instructor)):
    try:
        course = await authorize_course(session, current_user, course_id)
        row = await SectionService.create(session, course_id, **payload.model_dump())
        await session.commit()
        return row
    except Exception as exc:
        await session.rollback()
        raise _error(exc) from exc


@router.get("/sections/{section_id}", response_model=SectionOut)
async def read_section(section_id: int, session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    try:
        await authorize_section(session, current_user, section_id)
        return await SectionService.read(session, section_id)
    except Exception as exc:
        raise _error(exc) from exc


@router.post("/sections/{section_id}/instance", response_model=InstanceOut, status_code=201)
async def create_instance(section_id: int, payload: InstanceIn, session: AsyncSession = Depends(get_session), current_user: User = Depends(require_instructor)):
    try:
        await authorize_section(session, current_user, section_id)
        if payload.current_round != 0 or payload.status != "setup":
            raise PlatformConflict("A new simulation instance must start in setup at round 0")
        try:
            runtime_pack = await aresolve_runtime_pack(session, payload.pack_key, payload.pack_version)
        except RegistryError as exc:
            raise PlatformConflict(str(exc)) from exc
        authored_rounds = runtime_pack.casepack.metadata.rounds
        if payload.total_rounds > authored_rounds:
            raise PlatformConflict(f"This case has {authored_rounds} rounds, so a simulation cannot run longer than that.")
        row = await InstanceService.create(session, section_id, **payload.model_dump())
        await session.commit()
        return row
    except Exception as exc:
        await session.rollback()
        raise _error(exc) from exc


@router.get("/instances/{instance_id}", response_model=InstanceOut)
async def read_instance(instance: SimulationInstance = Depends(get_current_instance)):
    try:
        return instance
    except Exception as exc:
        raise _error(exc) from exc


@router.get("/instances/{instance_id}/schedule", response_model=ScheduleOut | None)
async def read_current_schedule(
    instance: SimulationInstance = Depends(get_current_instance),
    session: AsyncSession = Depends(get_session),
):
    round_number = max(instance.current_round, 1)
    return await session.scalar(select(RoundSchedule).where(
        RoundSchedule.instance_id == instance.instance_id,
        RoundSchedule.round_number == round_number,
    ))


@router.post("/instances/{instance_id}/teams", response_model=TeamOut, status_code=201)
async def create_team(instance_id: int, payload: TeamIn, session: AsyncSession = Depends(get_session), instance: SimulationInstance = Depends(get_current_instance), current_user: User = Depends(require_instructor_or_ta)):
    try:
        values = payload.model_dump()
        values.pop("section_id", None)
        row = await TeamService.create(session, instance_id, instance.section_id, created_by=current_user.id, **values)
        await session.commit()
        return row
    except Exception as exc:
        await session.rollback()
        raise _error(exc) from exc


@router.post("/sections/{section_id}/enrollments", response_model=EnrollmentOut, status_code=201)
async def create_enrollment(section_id: int, payload: EnrollmentIn, session: AsyncSession = Depends(get_session), current_user: User = Depends(require_instructor)):
    try:
        await authorize_section(session, current_user, section_id)
        row = await EnrollmentService.create(session, section_id, **payload.model_dump())
        await session.commit()
        return row
    except Exception as exc:
        await session.rollback()
        raise _error(exc) from exc
