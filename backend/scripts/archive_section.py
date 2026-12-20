"""Archive a named section's simulation instance (dry-run by default).

The normal lifecycle service archives completed instances. This explicit operator script
also supports an active demo section with ``--allow-active`` when the user explicitly asks
to archive it (for example the Showcase section after a pilot/demo). It preserves all data
and sets ``simulation_instance.status = 'archived'``; archived sections are excluded from
instructor setup and student login choices.

Usage:
    python scripts/archive_section.py --section S
    python scripts/archive_section.py --section S --allow-active --apply
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from sqlalchemy import select  # noqa: E402

from app.database import async_session, engine as async_engine  # noqa: E402
from app.models.platform import Section, SimulationInstance  # noqa: E402


async def run(code: str, apply: bool, allow_active: bool) -> None:
    async with async_session() as session:
        sections = list((await session.scalars(select(Section).where(Section.section_code == code).order_by(Section.id))).all())
        if len(sections) != 1:
            raise SystemExit(f"REFUSED section {code}: found {len(sections)} sections")
        section = sections[0]
        instance = await session.scalar(select(SimulationInstance).where(SimulationInstance.section_id == section.id))
        if instance is None:
            raise SystemExit(f"REFUSED section {code}: no simulation instance")
        print(
            f"section {code} (id {section.id}, instance {instance.instance_id}, '{section.section_name}'): "
            f"{instance.pack_key}@{instance.pack_version} {instance.status} round {instance.current_round}/{instance.total_rounds}"
        )
        if instance.status == "archived":
            print(f"section {code}: already archived")
            return
        if instance.status != "completed" and not allow_active:
            raise SystemExit(
                f"REFUSED section {code}: instance is {instance.status}, not completed; pass --allow-active for an explicit demo archive"
            )
        if not apply:
            print(f"dry run: would mark instance {instance.instance_id} archived (data preserved); re-run with --apply")
            return
        instance.status = "archived"
        await session.commit()
        print(f"section {code}: instance {instance.instance_id} archived (data preserved)")
    await async_engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--section", required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--allow-active", action="store_true", help="explicitly allow archiving an active demo section")
    args = parser.parse_args()
    asyncio.run(run(args.section, args.apply, args.allow_active))


if __name__ == "__main__":
    main()
