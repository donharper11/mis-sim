"""Section-wide transformation model state, one row per instance and round (P2, design/14).

The model advances all teams of a section together (shared market and suppliers), so its
state is per section, not per team. A row holds every team's model state after the round and
every team's round record. Rows are written once; a retried advance reuses the row, which
keeps the round deterministic.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class TransformationRoundV1(Base):
    __tablename__ = "transformation_round_v1"
    __table_args__ = (CheckConstraint("round >= 1", name="ck_transformation_round_v1_round"),)

    instance_id: Mapped[int] = mapped_column(ForeignKey("simulation_instance.instance_id", ondelete="CASCADE"), primary_key=True)
    round: Mapped[int] = mapped_column(Integer, primary_key=True)
    pack_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    #: {"a0": float | None, "teams": {team_id: team state}} after the round
    state: Mapped[dict] = mapped_column(JSON, nullable=False)
    #: {team_id: {"decisions": [...], "record": {...KPIs, revenue, ...}}}
    results: Mapped[dict] = mapped_column(JSON, nullable=False)
    state_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class CompanyHandover(Base):
    """One frozen pre-course year per section, separate from graded results."""
    __tablename__ = "company_handover"

    instance_id: Mapped[int] = mapped_column(
        ForeignKey("simulation_instance.instance_id", ondelete="CASCADE"), primary_key=True
    )
    pack_digest: Mapped[str] = mapped_column(String(64))
    state: Mapped[dict] = mapped_column(JSON)
    records: Mapped[dict] = mapped_column(JSON)
