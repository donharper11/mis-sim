"""Dry-run/apply verification for scripts/register_transformation_090.py on disposable SQLite."""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
SCRIPT = "scripts/register_transformation_090.py"
EXPECTED_DIGEST = "ae8ba6c4f7e0cb70b55f10af80fe17a5eac7c7c2e41efd276337bf20f20ec66f"


def _run(args: list[str], url: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "DATABASE_URL": url, "SECRET_KEY": "register-090-test-only"}
    return subprocess.run(
        [sys.executable, SCRIPT, *args],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )


def _create_schema(db: Path) -> None:
    code = (
        "from sqlalchemy import create_engine;"
        "from app.models.base import Base;"
        "from app.models.platform import Casepack, SimulationInstance, User;"
        f"e=create_engine('sqlite:///{db}');"
        "Base.metadata.create_all(e, tables=[User.__table__, SimulationInstance.__table__, Casepack.__table__])"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=BACKEND,
        env={**os.environ, "SECRET_KEY": "register-090-test-only"},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def _rows(db: Path) -> list[tuple[str, str, str, int]]:
    with sqlite3.connect(db) as con:
        return [
            (str(key), str(version), str(digest), int(rounds))
            for key, version, digest, rounds in con.execute(
                "SELECT pack_key, pack_version, pack_digest, rounds FROM casepack ORDER BY pack_version"
            )
        ]


def test_dry_run_apply_refresh_and_bound_refusal(tmp_path):
    db = tmp_path / "registry-090.db"
    _create_schema(db)
    url = f"sqlite+aiosqlite:///{db}"

    dry = _run([], url)
    assert dry.returncode == 0, dry.stdout + dry.stderr
    assert "register quellis_transformation@0.9.0" in dry.stdout
    assert "(dry run)" in dry.stdout
    assert _rows(db) == []

    applied = _run(["--apply"], url)
    assert applied.returncode == 0, applied.stdout + applied.stderr
    assert "registered quellis_transformation@0.9.0" in applied.stdout
    assert _rows(db) == [("quellis_transformation", "0.9.0", EXPECTED_DIGEST, 10)]

    again = _run(["--apply"], url)
    assert again.returncode == 0, again.stdout + again.stderr
    assert "already registered: quellis_transformation@0.9.0" in again.stdout

    with sqlite3.connect(db) as con:
        con.execute("UPDATE casepack SET pack_digest = ? WHERE pack_version = '0.9.0'", ("0" * 64,))
    stale = _rows(db)
    assert stale == [("quellis_transformation", "0.9.0", "0" * 64, 10)]

    refresh_dry = _run([], url)
    assert refresh_dry.returncode == 0, refresh_dry.stdout + refresh_dry.stderr
    assert "refresh unbound quellis_transformation@0.9.0" in refresh_dry.stdout
    assert "(dry run)" in refresh_dry.stdout
    assert _rows(db) == stale

    refreshed = _run(["--apply"], url)
    assert refreshed.returncode == 0, refreshed.stdout + refreshed.stderr
    assert "refreshed quellis_transformation@0.9.0" in refreshed.stdout
    assert _rows(db) == [("quellis_transformation", "0.9.0", EXPECTED_DIGEST, 10)]

    with sqlite3.connect(db) as con:
        con.execute("UPDATE casepack SET pack_digest = ? WHERE pack_version = '0.9.0'", ("0" * 64,))
        con.execute(
            "INSERT INTO simulation_instance "
            "(section_id, pack_key, pack_version, current_round, total_rounds, status, settings) "
            "VALUES (1, 'quellis_transformation', '0.9.0', 0, 10, 'setup', '{}')"
        )
    bound = _rows(db)
    refused = _run(["--apply"], url)
    assert refused.returncode != 0
    assert "REFUSED: quellis_transformation@0.9.0 is bound to 1 section(s)" in refused.stdout + refused.stderr
    assert _rows(db) == bound
