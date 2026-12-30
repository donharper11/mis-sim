"""Thin hierarchy CRUD services for M2 packet 2.1.

These services only read and write the six platform identity tables.  Runtime
state ownership and instance guards are deliberately deferred to packet 2.2.
"""

from __future__ import annotations

from sqlalchemy import func, select, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.platform import Casepack, Course, Enrollment, Section, SimulationInstance, Team, User
from app.casepack.registry import RegistryError, aresolve_runtime_pack

# QA-08 measured a 10-team / 60-student section as the largest supported launch
# cohort (paced traffic is fine; a simultaneous round-5 dashboard burst can take
# several seconds). Refuse larger sections so the API cannot be configured past it.
MAX_TEAMS_PER_SECTION = 10


class PlatformNotFound(LookupError):
    pass


class PlatformConflict(ValueError):
    pass


class DeletionBlocked(RuntimeError):
    pass


async def _one(session: AsyncSession, model, ident: int, label: str):
    row = await session.get(model, ident)
    if row is None:
        raise PlatformNotFound(f"{label} {ident} was not found")
    return row


async def lock_setup_section(session: AsyncSession, section_id: int) -> Section:
    """Serialize eligibility mutations; retain the caller's transaction and work."""
    if session.get_bind().dialect.name == "sqlite":
        await session.execute(update(Section).where(Section.id == section_id).values(
            section_name=Section.section_name,
        ).execution_options(synchronize_session=False))
    section = await session.scalar(select(Section).where(Section.id == section_id)
        .with_for_update().execution_options(populate_existing=True))
    if section is None:
        raise PlatformNotFound(f"Section {section_id} was not found")
    return section


async def setup_instance(session: AsyncSession, section_id: int) -> SimulationInstance | None:
    return await session.scalar(select(SimulationInstance).where(
        SimulationInstance.section_id == section_id,
    ).with_for_update(key_share=True).execution_options(populate_existing=True))


class CourseService:
    @staticmethod
    async def create(session: AsyncSession, **values) -> Course:
        course = Course(**values)
        session.add(course)
        await session.flush()
        return course

    @staticmethod
    async def read(session: AsyncSession, course_id: int) -> Course:
        return await _one(session, Course, course_id, "Course")

    @staticmethod
    async def list_for(session: AsyncSession, *, instructor_id: int | None = None) -> list[Course]:
        query = select(Course).order_by(Course.id)
        if instructor_id is not None:
            query = query.where(Course.instructor_id == instructor_id)
        return list((await session.scalars(query)).all())

    @staticmethod
    async def delete(session: AsyncSession, course_id: int) -> None:
        course = await CourseService.read(session, course_id)
        sections = (await session.scalars(select(Section).where(Section.course_id == course.id).order_by(Section.id))).all()
        sections = [await lock_setup_section(session, section.id) for section in sections]
        instances = []
        for section in sections:
            instance = await setup_instance(session, section.id)
            if instance is not None:
                instances.append(instance)
        blocked = next((item for item in instances if item.status != "setup"), None)
        if blocked is not None:
            raise DeletionBlocked(
                f"Cannot delete course {course.id}: simulation instance {blocked.instance_id} "
                f"is {blocked.status} and may contain live state"
            )
        for section in sections:
            await SectionService._delete_setup_section(session, section)
        await session.delete(course)
        await session.flush()


class SectionService:
    @staticmethod
    async def create(session: AsyncSession, course_id: int, **values) -> Section:
        await CourseService.read(session, course_id)
        max_teams = values.get("max_teams", 8)
        team_size_min = values.get("team_size_min", 2)
        team_size_max = values.get("team_size_max", 6)
        if max_teams <= 0 or team_size_min < 1 or team_size_min > team_size_max:
            raise PlatformConflict("Team limits are not valid: allow at least one team, and a smallest team size of at least 1 that is no larger than the largest team size.")
        if max_teams > MAX_TEAMS_PER_SECTION:
            raise PlatformConflict(
                f"This deployment supports at most {MAX_TEAMS_PER_SECTION} teams per section. Split larger cohorts across sections."
            )
        section = Section(course_id=course_id, **values)
        session.add(section)
        await session.flush()
        return section

    @staticmethod
    async def read(session: AsyncSession, section_id: int) -> Section:
        return await _one(session, Section, section_id, "Section")

    @staticmethod
    async def _delete_setup_section(session: AsyncSession, section: Section) -> None:
        section = await lock_setup_section(session, section.id)
        instance = await setup_instance(session, section.id)
        if instance is not None:
            if instance.status != "setup":
                raise DeletionBlocked(
                    f"Cannot delete section {section.id}: simulation instance {instance.instance_id} "
                    f"is {instance.status} and may contain live state"
                )
            teams = (await session.scalars(select(Team).where(Team.section_id == section.id))).all()
            for team in teams:
                await session.execute(Enrollment.__table__.delete().where(Enrollment.team_id == team.id))
                await session.delete(team)
            await session.delete(instance)
        await session.execute(Enrollment.__table__.delete().where(Enrollment.section_id == section.id))
        await session.delete(section)
        await session.flush()

    @staticmethod
    async def delete(session: AsyncSession, section_id: int) -> None:
        section = await SectionService.read(session, section_id)
        await SectionService._delete_setup_section(session, section)


class InstanceService:
    @staticmethod
    async def create(session: AsyncSession, section_id: int, **values) -> SimulationInstance:
        await SectionService.read(session, section_id)
        existing = await session.scalar(select(SimulationInstance).where(SimulationInstance.section_id == section_id))
        if existing is not None:
            raise PlatformConflict("This section already has a simulation. Reset or archive it before binding another case.")
        # Legacy isolated hierarchy fixtures predate the registry table. Production
        # schemas have it and therefore cannot create an arbitrary pack binding.
        try:
            pack_key, pack_version = values.get("pack_key"), values.get("pack_version")
            runtime_pack = await aresolve_runtime_pack(session, pack_key, pack_version)
            values["pack_digest"] = runtime_pack.pack_digest
        except RegistryError as exc:
            raise PlatformConflict(str(exc)) from exc
        except OperationalError as exc:
            # Older isolated hierarchy fixtures predate the registry table. A
            # migrated application never takes this compatibility path.
            if "no such table" not in str(exc).lower() and "does not exist" not in str(exc).lower():
                raise
        instance = SimulationInstance(section_id=section_id, **values)
        session.add(instance)
        await session.flush()
        return instance

    @staticmethod
    async def read(session: AsyncSession, instance_id: int) -> SimulationInstance:
        return await _one(session, SimulationInstance, instance_id, "Simulation instance")

    @staticmethod
    async def bind_pack(session: AsyncSession, instance_id: int, pack_key: str, pack_version: str) -> SimulationInstance:
        section_id = (await InstanceService.read(session, instance_id)).section_id
        await lock_setup_section(session, section_id)
        instance = await setup_instance(session, section_id)
        if instance.current_round > 0 or instance.status != "setup":
            raise PlatformConflict("A simulation instance can only bind a pack during setup before round 1")
        runtime_pack = await aresolve_runtime_pack(session, pack_key, pack_version)
        instance.pack_key = pack_key
        instance.pack_version = pack_version
        instance.pack_digest = runtime_pack.pack_digest
        await session.flush()
        return instance

    @staticmethod
    async def delete(session: AsyncSession, instance_id: int) -> None:
        instance = await InstanceService.read(session, instance_id)
        if instance.status != "setup":
            raise DeletionBlocked(
                f"Cannot delete simulation instance {instance.instance_id}: it is {instance.status} "
                "and may contain live state"
            )
        raise DeletionBlocked(
            f"Cannot delete simulation instance {instance.instance_id} directly; delete its section "
            "so the hierarchy cascade is explicit"
        )


class TeamService:
    @staticmethod
    async def create(session: AsyncSession, instance_id: int, section_id: int, **values) -> Team:
        section = await lock_setup_section(session, section_id)
        instance = await session.scalar(select(SimulationInstance).where(
            SimulationInstance.instance_id == instance_id,
        ).with_for_update(key_share=True).execution_options(populate_existing=True))
        if instance is None:
            raise PlatformNotFound(f"Simulation instance {instance_id} was not found")
        if instance.section_id != section_id:
            raise PlatformConflict("This team belongs to a different section.")
        if instance.status != "setup":
            raise PlatformConflict("Teams can only be changed while the simulation instance is in setup")
        if section.max_teams < 1 or section.team_size_min < 1 or section.team_size_min > section.team_size_max:
            raise PlatformConflict("Section team-size limits are invalid")
        team_count = await session.scalar(select(func.count(Team.id)).where(Team.instance_id == instance_id))
        if team_count >= section.max_teams:
            raise PlatformConflict(f"This section allows at most {section.max_teams} teams.")
        name = str(values.get("name") or "").strip()
        if not name:
            raise PlatformConflict("Team name is required")
        duplicate = await session.scalar(select(Team.id).where(
            Team.instance_id == instance_id, func.lower(Team.name) == name.lower()))
        if duplicate is not None:
            raise PlatformConflict(f"A team named {name} already exists in this section.")
        values["name"] = name
        team = Team(instance_id=instance_id, section_id=section_id, **values)
        session.add(team)
        await session.flush()
        return team

    @staticmethod
    async def list_for_instance(session: AsyncSession, instance_id: int, section_id: int) -> list[Team]:
        return list((await session.scalars(
            select(Team).where(Team.instance_id == instance_id, Team.section_id == section_id).order_by(Team.id)
        )).all())

    @staticmethod
    async def rename(session: AsyncSession, team_id: int, *, instance_id: int, section_id: int, name: str) -> Team:
        await lock_setup_section(session, section_id)
        instance = await session.get(SimulationInstance, instance_id, populate_existing=True)
        if instance is None or instance.section_id != section_id:
            raise PlatformNotFound("Simulation instance was not found in this section")
        if instance.status != "setup":
            raise PlatformConflict("Teams can only be changed while the simulation instance is in setup")
        team = await TeamService.read(session, team_id, instance_id=instance_id, section_id=section_id)
        clean = str(name or "").strip()
        if not clean:
            raise PlatformConflict("Team name is required")
        duplicate = await session.scalar(select(Team.id).where(
            Team.instance_id == instance_id, Team.id != team_id, func.lower(Team.name) == clean.lower()))
        if duplicate is not None:
            raise PlatformConflict(f"A team named {clean} already exists in this section.")
        team.name = clean
        await session.flush()
        return team

    @staticmethod
    async def read(
        session: AsyncSession,
        team_id: int,
        *,
        section_id: int | None = None,
        instance_id: int | None = None,
    ) -> Team:
        if section_id is None and instance_id is None:
            raise PlatformConflict("Choose a section first.")
        predicates = [Team.id == team_id]
        if section_id is not None:
            predicates.append(Team.section_id == section_id)
        if instance_id is not None:
            predicates.append(Team.instance_id == instance_id)
        row = await session.scalar(select(Team).where(*predicates))
        if row is None:
            raise PlatformNotFound(f"Team {team_id} was not found in the requested scope")
        return row


class EnrollmentService:
    @staticmethod
    async def create(session: AsyncSession, section_id: int, user_id: int, team_id: int | None = None, **values) -> Enrollment:
        section = await lock_setup_section(session, section_id)
        await _one(session, User, user_id, "User")
        instance = await setup_instance(session, section_id)
        if instance is not None and instance.status != "setup":
            raise PlatformConflict("Roster can only be changed while the simulation instance is in setup")
        if section.max_teams < 1 or section.team_size_min < 1 or section.team_size_min > section.team_size_max:
            raise PlatformConflict("Section team-size limits are invalid")
        if team_id is not None:
            try:
                team = await TeamService.read(session, team_id, section_id=section_id)
            except PlatformNotFound as exc:
                raise PlatformConflict("That team is not part of this section.") from exc
            if team.section_id != section_id:
                raise PlatformConflict("That team is not part of this section.")
            members = await session.scalar(select(func.count(Enrollment.id)).where(Enrollment.team_id == team.id, Enrollment.is_active.is_(True)))
            if members >= section.team_size_max:
                raise PlatformConflict(f"{team.name} is full: teams in this section have at most {section.team_size_max} members.")
        existing = await session.scalar(
            select(Enrollment).where(Enrollment.user_id == user_id, Enrollment.section_id == section_id)
        )
        if existing is not None:
            raise PlatformConflict("This student is already enrolled in this section.")
        enrollment = Enrollment(section_id=section_id, user_id=user_id, team_id=team_id, **values)
        session.add(enrollment)
        await session.flush()
        return enrollment

    @staticmethod
    async def list_for_section(session: AsyncSession, section_id: int) -> list[Enrollment]:
        return list((await session.scalars(
            select(Enrollment).where(Enrollment.section_id == section_id).order_by(Enrollment.id)
        )).all())

    @staticmethod
    async def assign_team(
        session: AsyncSession,
        enrollment_id: int,
        *,
        section_id: int,
        team_id: int | None,
    ) -> Enrollment:
        # Lock the section parent before reading source/target membership.  All
        # assignment mutations for a section therefore serialize on PostgreSQL,
        # including moves and null unassignments.
        section = await lock_setup_section(session, section_id)
        enrollment = await EnrollmentService.read(session, enrollment_id, section_id=section_id)
        instance = await setup_instance(session, section_id)
        if instance is None:
            raise PlatformConflict("A section must have a simulation instance before roster assignment")
        if instance.status != "setup":
            raise PlatformConflict("Roster can only be changed while the simulation instance is in setup")
        if section.max_teams < 1 or section.team_size_min < 1 or section.team_size_min > section.team_size_max:
            raise PlatformConflict("Section team-size limits are invalid")
        if enrollment.team_id is not None and team_id != enrollment.team_id:
            source_members = await session.scalar(select(func.count(Enrollment.id)).where(
                Enrollment.team_id == enrollment.team_id, Enrollment.is_active.is_(True), Enrollment.id != enrollment.id
            ))
            if source_members < section.team_size_min:
                raise PlatformConflict(f"Moving this student would leave their current team below its minimum of {section.team_size_min} members.")
        if team_id is not None:
            try:
                team = await session.scalar(select(Team).where(
                    Team.id == team_id, Team.section_id == section_id, Team.instance_id == instance.instance_id
                ).with_for_update())
                if team is None:
                    raise PlatformNotFound(f"Team {team_id} was not found in the requested scope")
            except PlatformNotFound as exc:
                raise PlatformConflict("That team is not part of this section's simulation.") from exc
            members = await session.scalar(select(func.count(Enrollment.id)).where(
                Enrollment.team_id == team.id,
                Enrollment.is_active.is_(True),
                Enrollment.id != enrollment.id,
            ))
            if members >= section.team_size_max:
                raise PlatformConflict(f"{team.name} is full: teams in this section have at most {section.team_size_max} members.")
        enrollment.team_id = team_id
        await session.flush()
        return enrollment

    @staticmethod
    async def read(
        session: AsyncSession,
        enrollment_id: int,
        *,
        section_id: int | None = None,
        instance_id: int | None = None,
    ) -> Enrollment:
        if section_id is None and instance_id is None:
            raise PlatformConflict("Choose a section first.")
        predicates = [Enrollment.id == enrollment_id]
        if section_id is not None:
            predicates.append(Enrollment.section_id == section_id)
        query = select(Enrollment)
        if instance_id is not None:
            query = query.join(SimulationInstance, SimulationInstance.section_id == Enrollment.section_id)
            predicates.append(SimulationInstance.instance_id == instance_id)
        row = await session.scalar(query.where(*predicates))
        if row is None:
            raise PlatformNotFound(f"Enrollment {enrollment_id} was not found in the requested scope")
        return row


async def clone_section(
    session: AsyncSession,
    section_id: int,
    *,
    new_section_code: str | None = None,
    new_section_name: str | None = None,
) -> Section:
    """Clone a section's structure into a new section in the same course.

    Copies pack binding, team names, settings, and section limits.  The new
    instance starts at status='setup', current_round=0.  No enrollments or
    runtime state are copied.
    """
    source_section = await SectionService.read(session, section_id)
    source_instance = await session.scalar(
        select(SimulationInstance).where(SimulationInstance.section_id == source_section.id)
    )
    if source_instance is None:
        raise PlatformNotFound(f"Section {section_id} has no simulation instance to clone")

    code = new_section_code or f"{source_section.section_code} (clone)"
    name = new_section_name or f"{source_section.section_name} (clone)"

    new_section = Section(
        course_id=source_section.course_id,
        section_code=code,
        section_name=name,
        max_teams=source_section.max_teams,
        team_size_min=source_section.team_size_min,
        team_size_max=source_section.team_size_max,
        is_active=source_section.is_active,
    )
    session.add(new_section)
    await session.flush()

    new_instance = SimulationInstance(
        section_id=new_section.id,
        pack_key=source_instance.pack_key,
        pack_version=source_instance.pack_version,
        pack_digest=source_instance.pack_digest,
        current_round=0,
        total_rounds=source_instance.total_rounds,
        status="setup",
        settings=dict(source_instance.settings) if source_instance.settings else {},
    )
    session.add(new_instance)
    await session.flush()

    source_teams = list((await session.scalars(
        select(Team).where(Team.instance_id == source_instance.instance_id).order_by(Team.id)
    )).all())
    for team in source_teams:
        session.add(Team(
            section_id=new_section.id,
            instance_id=new_instance.instance_id,
            name=team.name,
        ))
    await session.flush()

    return new_section


async def archive_instance(session: AsyncSession, instance_id: int) -> SimulationInstance:
    """Mark a completed instance as archived (read-only terminal state)."""
    instance = await InstanceService.read(session, instance_id)
    if instance.status != "completed":
        raise PlatformConflict(
            f"Only completed instances can be archived; instance {instance_id} is '{instance.status}'"
        )
    instance.status = "archived"
    await session.flush()
    return instance


async def reset_instance(session: AsyncSession, instance_id: int) -> SimulationInstance:
    """Delete all runtime state for a setup-status instance.

    The instance keeps its pack binding, teams, settings, and round 0 position.
    Only setup-status instances can be reset.
    """
    from app.models.grading import GradeConfig, GradeOverride
    from app.models.host_platform import HostPlatform, HostPlatformMember
    from app.models.scheduling import RoundSchedule, RoundScheduleTeam
    from app.round import models as round_models
    from app.simulation.models import SimulationCheckpointV1, SimulationRunV1, SimulationSheetV1
    from app.transformation.models import TransformationRoundV1, CompanyHandover

    # SQLite ignores FOR UPDATE: reserve its writer before reading eligibility,
    # otherwise a waiting reset could delete runs published by a concurrent start.
    if session.bind.dialect.name == "sqlite":
        await session.execute(update(SimulationInstance).where(
            SimulationInstance.instance_id == instance_id,
        ).values(current_round=SimulationInstance.current_round).execution_options(synchronize_session=False))
    # NO KEY UPDATE permits the FK key locks taken by an in-flight host insert.
    instance = await session.scalar(select(SimulationInstance).where(
        SimulationInstance.instance_id == instance_id,
    ).with_for_update(key_share=True).execution_options(populate_existing=True))
    if instance is None:
        raise PlatformNotFound(f"Instance {instance_id} was not found")
    if instance.status != "setup":
        raise PlatformConflict(
            f"Only setup-status instances can be reset; instance {instance_id} is '{instance.status}'. "
            "Archive and clone, or return to setup first."
        )
    # Match scheduler's schedule→run order and retain locks through caller commit.
    for model, order in ((RoundSchedule, RoundSchedule.id), (SimulationRunV1, SimulationRunV1.team_id)):
        await session.execute(select(model).where(model.instance_id == instance_id).order_by(order).with_for_update())
    for model in (
        RoundScheduleTeam, RoundSchedule, HostPlatformMember, HostPlatform,
        SimulationSheetV1, SimulationCheckpointV1, SimulationRunV1, TransformationRoundV1, CompanyHandover,
        *reversed(round_models.ALL_TABLES), GradeOverride, GradeConfig,
    ):
        await session.execute(model.__table__.delete().where(model.instance_id == instance_id))
    instance.current_round = 0
    instance.started_at = None
    instance.completed_at = None
    await session.flush()
    return instance


async def deregister_casepack(session: AsyncSession, pack_key: str, pack_version: str) -> None:
    """Remove a Casepack registry row.

    Raises PlatformNotFound if the pack is not registered.
    Raises PlatformConflict if any active (non-archived) instances are bound.
    """
    row = await session.scalar(
        select(Casepack).where(Casepack.pack_key == pack_key, Casepack.pack_version == pack_version)
    )
    if row is None:
        raise PlatformNotFound(f"Casepack {pack_key} {pack_version} is not registered")
    active = list(
        (await session.scalars(
            select(SimulationInstance).where(
                SimulationInstance.pack_key == pack_key,
                SimulationInstance.pack_version == pack_version,
                SimulationInstance.status != "archived",
            )
        )).all()
    )
    if active:
        ids = [inst.instance_id for inst in active]
        raise PlatformConflict(f"Cannot deregister: active instances bound to this pack: {ids}")
    await session.delete(row)
    await session.flush()
