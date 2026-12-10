"""Roster CSV import (ROSTER-01): preview, then apply, for one section during setup.

The CSV has a header row with ``student_id``, ``name`` and ``email`` and an optional
``team`` column. Preview checks every row and changes nothing. Apply runs the same checks
again, refuses if any row has a problem, and otherwise creates accounts, creates teams named
in the file, enrolls students and sets their teams in one transaction, through the same
services the single-student screens use (so every setup rule is enforced in one place).

New accounts get a random initial password. It is returned once, in the apply response,
and is never stored readable or logged. Applying the same file again changes nothing.
"""

from __future__ import annotations

import csv
import io
import re
import secrets
from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.platform import Enrollment, Section, SimulationInstance, Team, User
from app.services.auth import hash_password
from app.services.platform import EnrollmentService, PlatformConflict, TeamService

MAX_BYTES = 200_000
MAX_ROWS = 1000
REQUIRED = ("student_id", "name", "email")
STUDENT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
EMAIL_RE = re.compile(r"^[^@\s,;]+@[^@\s,;]+\.[^@\s,;]+$")
PASSWORD_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789"  # no 0/O, 1/l/I


class RosterFileError(ValueError):
    """The file as a whole cannot be read (not a row problem)."""


@dataclass
class RosterRow:
    line: int
    student_id: str
    name: str
    email: str
    team: str
    action: str = "create"  # create | enroll | move | unchanged | error
    errors: list[str] = field(default_factory=list)
    user_id: int | None = None
    enrollment_id: int | None = None
    current_team: str | None = None


@dataclass
class RosterPlan:
    rows: list[RosterRow]
    problems: list[str]  # problems with the section or file as a whole
    teams_to_create: list[str]

    @property
    def can_apply(self) -> bool:
        return not self.problems and not any(r.errors for r in self.rows) and any(r.action != "unchanged" for r in self.rows)

    def counts(self) -> dict[str, int]:
        out = {"create": 0, "enroll": 0, "move": 0, "unchanged": 0, "error": 0}
        for row in self.rows:
            out["error" if row.errors else row.action] += 1
        return out


def parse_roster_csv(text: str) -> list[RosterRow]:
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise RosterFileError(f"The file is larger than {MAX_BYTES // 1000} KB. Split it into smaller files.")
    text = text.lstrip("﻿")
    if not text.strip():
        raise RosterFileError("The file is empty.")
    reader = csv.reader(io.StringIO(text))
    try:
        header = next(reader)
    except (StopIteration, csv.Error) as exc:
        raise RosterFileError("The file could not be read as CSV.") from exc
    columns = [h.strip().lower().replace(" ", "_") for h in header]
    missing = [c for c in REQUIRED if c not in columns]
    if missing:
        raise RosterFileError("The first row must name the columns student_id, name and email (team is optional). "
                              f"Missing: {', '.join(missing)}.")
    index = {c: columns.index(c) for c in (*REQUIRED, "team") if c in columns}
    rows: list[RosterRow] = []
    try:
        for line, values in enumerate(reader, start=2):
            if not any(v.strip() for v in values):
                continue
            get = lambda c: values[index[c]].strip() if c in index and index[c] < len(values) else ""  # noqa: E731
            rows.append(RosterRow(line=line, student_id=get("student_id"), name=get("name"), email=get("email").lower(), team=get("team")))
            if len(rows) > MAX_ROWS:
                raise RosterFileError(f"The file has more than {MAX_ROWS} students. Split it into smaller files.")
    except csv.Error as exc:
        raise RosterFileError("The file could not be read as CSV.") from exc
    if not rows:
        raise RosterFileError("The file has a header row but no students.")
    return rows


async def plan_roster(session: AsyncSession, section: Section, rows: list[RosterRow]) -> RosterPlan:
    problems: list[str] = []
    instance = await session.scalar(select(SimulationInstance).where(SimulationInstance.section_id == section.id))
    if instance is not None and instance.status != "setup":
        problems.append("This section's simulation has already started, so its roster can no longer change.")
    if instance is None and any(r.team for r in rows):
        problems.append("Choose this section's case pack first. Teams belong to the simulation, so they can only be set after that.")

    # Row-level checks on the file itself.
    seen_ids: dict[str, int] = {}
    seen_emails: dict[str, int] = {}
    for row in rows:
        if not row.student_id:
            row.errors.append("Student ID is missing.")
        elif not STUDENT_ID_RE.match(row.student_id):
            row.errors.append("Student ID may use only letters, digits, dot, dash and underscore (up to 64 characters).")
        if not row.name:
            row.errors.append("Name is missing.")
        elif len(row.name) > 160:
            row.errors.append("Name is longer than 160 characters.")
        if not row.email:
            row.errors.append("Email is missing.")
        elif len(row.email) > 320 or not EMAIL_RE.match(row.email):
            row.errors.append("Email is not a valid address.")
        if len(row.team) > 160:
            row.errors.append("Team name is longer than 160 characters.")
        key = row.student_id.lower()
        if key and key in seen_ids:
            row.errors.append(f"Student ID {row.student_id} also appears on line {seen_ids[key]}.")
        elif key:
            seen_ids[key] = row.line
        if row.email and row.email in seen_emails:
            row.errors.append(f"Email {row.email} also appears on line {seen_emails[row.email]}.")
        elif row.email:
            seen_emails[row.email] = row.line

    # Existing accounts and enrollments.
    ids = [r.student_id for r in rows if r.student_id]
    emails = [r.email for r in rows if r.email]
    by_id = {u.student_id.lower(): u for u in (await session.scalars(select(User).where(func.lower(User.student_id).in_([i.lower() for i in ids])))).all()} if ids else {}
    by_email = {u.email.lower(): u for u in (await session.scalars(select(User).where(func.lower(User.email).in_(emails)))).all()} if emails else {}
    enrollments = {e.user_id: e for e in (await session.scalars(select(Enrollment).where(Enrollment.section_id == section.id))).all()}
    teams = list((await session.scalars(select(Team).where(Team.instance_id == instance.instance_id).order_by(Team.id))).all()) if instance else []
    team_by_name = {t.name.strip().lower(): t for t in teams}
    team_name = {t.id: t.name for t in teams}

    for row in rows:
        if row.errors:
            continue
        user = by_id.get(row.student_id.lower())
        other = by_email.get(row.email)
        if user is not None:
            if user.email.lower() != row.email:
                row.errors.append(f"Student ID {row.student_id} already has an account with a different email address.")
            elif user.role != "student":
                row.errors.append("This email belongs to a staff account, not a student.")
            elif not user.is_active:
                row.errors.append("This student's account is switched off. An administrator must turn it back on first.")
        elif other is not None:
            row.errors.append(f"Email {row.email} already belongs to an account with a different student ID.")
        if row.errors:
            continue
        if user is None:
            row.action = "create"
            continue
        row.user_id = user.id
        enrollment = enrollments.get(user.id)
        if enrollment is None:
            row.action = "enroll"
            continue
        row.enrollment_id = enrollment.id
        if not enrollment.is_active:
            row.errors.append("This student was removed from this section earlier. An administrator must restore that enrollment first.")
            continue
        row.current_team = team_name.get(enrollment.team_id) if enrollment.team_id else None
        if not row.team or (row.current_team or "").strip().lower() == row.team.strip().lower():
            row.action = "unchanged"
        else:
            row.action = "move"

    # Team capacity and count, with every row's end state taken into account.
    new_teams: list[str] = []
    for row in rows:
        if row.team and not row.errors and row.team.strip().lower() not in team_by_name and row.team.strip().lower() not in [n.lower() for n in new_teams]:
            new_teams.append(row.team.strip())
    if instance is not None and len(teams) + len(new_teams) > section.max_teams:
        problems.append(f"The file would make {len(teams) + len(new_teams)} teams; this section allows at most {section.max_teams}.")
    # Same order as apply, which goes through the services one row at a time: each step must
    # respect the team limits as they stand at that point.
    members: dict[str, int] = {}
    for enrollment in enrollments.values():
        if enrollment.is_active and enrollment.team_id in team_name:
            key = team_name[enrollment.team_id].strip().lower()
            members[key] = members.get(key, 0) + 1
    for row in rows:
        if row.errors or not row.team or row.action == "unchanged":
            continue
        key = row.team.strip().lower()
        if members.get(key, 0) + 1 > section.team_size_max:
            row.errors.append(f"Team {row.team} would have more than {section.team_size_max} members.")
            continue
        if row.action == "move" and row.current_team:
            source = row.current_team.strip().lower()
            if members.get(source, 0) - 1 < section.team_size_min:
                row.errors.append(f"Moving this student would leave {row.current_team} below its minimum of {section.team_size_min} members.")
                continue
            members[source] -= 1
        members[key] = members.get(key, 0) + 1
    for row in rows:
        if row.errors:
            row.action = "error"
    return RosterPlan(rows=rows, problems=problems, teams_to_create=new_teams)


def _password() -> str:
    return "".join(secrets.choice(PASSWORD_ALPHABET) for _ in range(12))


async def apply_roster(session: AsyncSession, section: Section, rows: list[RosterRow]) -> tuple[RosterPlan, list[dict[str, str]]]:
    """Apply a clean plan. Raises PlatformConflict (nothing written) if any row has a problem."""
    plan = await plan_roster(session, section, rows)
    if not plan.can_apply:
        raise PlatformConflict("The roster has problems. Preview it, fix the listed rows, and try again." if plan.problems or any(r.errors for r in plan.rows)
                               else "Every student in the file is already enrolled as listed. Nothing to change.")
    instance = await session.scalar(select(SimulationInstance).where(SimulationInstance.section_id == section.id))
    teams: dict[str, int] = {}
    if instance is not None:
        for team in (await session.scalars(select(Team).where(Team.instance_id == instance.instance_id))).all():
            teams[team.name.strip().lower()] = team.id
        for name in plan.teams_to_create:
            team = await TeamService.create(session, instance.instance_id, section.id, name=name)
            teams[name.lower()] = team.id
    created: list[dict[str, str]] = []
    for row in plan.rows:
        team_id = teams[row.team.strip().lower()] if row.team else None
        if row.action == "create":
            password = _password()
            user = User(student_id=row.student_id, name=row.name, email=row.email, role="student",
                        password_hash=hash_password(password), is_active=True)
            session.add(user)
            await session.flush()
            await EnrollmentService.create(session, section.id, user.id, team_id=team_id, role="student", is_active=True)
            created.append({"student_id": row.student_id, "name": row.name, "email": row.email, "team": row.team, "password": password})
        elif row.action == "enroll":
            await EnrollmentService.create(session, section.id, row.user_id, team_id=team_id, role="student", is_active=True)
        elif row.action == "move":
            await EnrollmentService.assign_team(session, row.enrollment_id, section_id=section.id, team_id=team_id)
    return plan, created
