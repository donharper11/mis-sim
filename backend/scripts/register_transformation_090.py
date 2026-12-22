"""Register or refresh the quellis_transformation 0.9.0 (competitive causal model) pack.

The 0.9.0 pack lives in its own directory so sections pinned to 0.7.0 or 0.8.0 continue to
resolve and advance unchanged. Registration adds the version to the platform registry so an
instructor can bind it to a new section.

This script prepares the rollout path only. Do not run ``--apply`` against production until
the independent audit of the candidate commit has passed and the user has explicitly
authorized registration and deployment.

While 0.9.0 is still unbound, this script may refresh its registry row to the current
validated pack digest, but only when no section is bound to
``quellis_transformation@0.9.0``. Once any instance is bound, the version is frozen and the
script refuses to change its digest.

Usage (inside the API container, or with DATABASE_URL set):

    python scripts/register_transformation_090.py           # dry run
    python scripts/register_transformation_090.py --apply   # register or refresh unbound
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from sqlalchemy import func, select  # noqa: E402

from app.casepack.registry import register_casepack  # noqa: E402
from app.database import async_session, engine as async_engine  # noqa: E402
from app.models.platform import Casepack, SimulationInstance  # noqa: E402
from app.simulation.content import load_runtime_pack  # noqa: E402

PACK_KEY = "quellis_transformation"
PACK_VERSION = "0.9.0"
PACK_DIR = BACKEND / "packs" / "quellis_transformation_090"


async def register(apply: bool) -> None:
    if not PACK_DIR.is_dir():
        raise SystemExit(f"REFUSED: pack directory is missing: {PACK_DIR}")
    runtime_pack = load_runtime_pack(PACK_DIR)
    metadata = runtime_pack.casepack.metadata
    if (metadata.pack_key, metadata.pack_version) != (PACK_KEY, PACK_VERSION):
        raise SystemExit(
            f"REFUSED: on-disk pack is {metadata.pack_key}@{metadata.pack_version}, "
            f"expected {PACK_KEY}@{PACK_VERSION}"
        )
    new_digest = runtime_pack.pack_digest
    try:
        async with async_session() as session:
            existing = await session.scalar(
                select(Casepack).where(
                    Casepack.pack_key == PACK_KEY,
                    Casepack.pack_version == PACK_VERSION,
                )
            )
            if existing is not None:
                if existing.pack_digest == new_digest:
                    print(f"already registered: {PACK_KEY}@{PACK_VERSION} digest={new_digest}")
                    return
                bound = await session.scalar(
                    select(func.count())
                    .select_from(SimulationInstance)
                    .where(
                        SimulationInstance.pack_key == PACK_KEY,
                        SimulationInstance.pack_version == PACK_VERSION,
                    )
                )
                if bound:
                    raise SystemExit(
                        f"REFUSED: {PACK_KEY}@{PACK_VERSION} is bound to {bound} section(s); "
                        "the registered digest cannot be changed"
                    )
                print(
                    f"refresh unbound {PACK_KEY}@{PACK_VERSION}: "
                    f"{existing.pack_digest[:12]} -> {new_digest[:12]}"
                    + ("" if apply else " (dry run)")
                )
                if not apply:
                    return
                await session.delete(existing)
                await session.flush()
                row = await session.run_sync(lambda sync: register_casepack(sync, PACK_DIR))
                await session.commit()
                print(f"refreshed {row.pack_key}@{row.pack_version} digest={row.pack_digest}")
                return
            print(
                f"register {PACK_KEY}@{PACK_VERSION} from {PACK_DIR} digest={new_digest[:12]}"
                + ("" if apply else " (dry run)")
            )
            if not apply:
                return
            row = await session.run_sync(lambda sync: register_casepack(sync, PACK_DIR))
            await session.commit()
            print(f"registered {row.pack_key}@{row.pack_version} digest={row.pack_digest}")
    finally:
        await async_engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write the registry row")
    args = parser.parse_args()
    asyncio.run(register(args.apply))


if __name__ == "__main__":
    main()
