"""Register the quellis_transformation 0.8.0 (IS objectives) pack without touching sections.

The 0.8.0 pack lives in its own directory so sections already pinned to 0.7.0 continue
to resolve and advance unchanged. Registration only adds the version to the platform
registry so an instructor can bind it to a new section.

Usage (inside the API container, or with DATABASE_URL set):

    python scripts/register_transformation_080.py           # dry run
    python scripts/register_transformation_080.py --apply   # register
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from sqlalchemy import select  # noqa: E402

from app.casepack.registry import register_casepack  # noqa: E402
from app.database import async_session, engine as async_engine  # noqa: E402
from app.models.platform import Casepack  # noqa: E402

PACK_KEY = "quellis_transformation"
PACK_VERSION = "0.8.0"
PACK_DIR = BACKEND / "packs" / "quellis_transformation_080"


async def register(apply: bool) -> None:
    if not PACK_DIR.is_dir():
        raise SystemExit(f"REFUSED: pack directory is missing: {PACK_DIR}")
    async with async_session() as session:
        existing = await session.scalar(select(Casepack).where(
            Casepack.pack_key == PACK_KEY, Casepack.pack_version == PACK_VERSION))
        if existing is not None:
            print(f"already registered: {PACK_KEY}@{PACK_VERSION} digest={existing.pack_digest}")
            return
        print(f"register {PACK_KEY}@{PACK_VERSION} from {PACK_DIR}" + ("" if apply else " (dry run)"))
        if not apply:
            return

        def do_register(sync):
            return register_casepack(sync, PACK_DIR)

        row = await session.run_sync(do_register)
        await session.commit()
        print(f"registered {row.pack_key}@{row.pack_version} digest={row.pack_digest}")
    await async_engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write the registry row")
    args = parser.parse_args()
    asyncio.run(register(args.apply))


if __name__ == "__main__":
    main()
