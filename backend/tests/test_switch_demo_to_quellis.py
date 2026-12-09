"""Rehearse scripts/switch_demo_to_quellis.py on the cohort production was seeded with."""
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
OLD_COHORT = (
    "import runpy, sys; sys.argv = ['seed', '--database-url', sys.argv[1]]; sys.path.insert(0, '.');"
    "import app.seed.demo as d;"
    "d.DEMO_PACKS = (('riverside_grocery', 'riverside_grocery', '0.1.0'), ('m2_isolation_fixture', 'm2_isolation_fixture', '0.1.1'));"
    "runpy.run_path('scripts/seed_readiness_demo.py', run_name='__main__')"
)


def _run(args, url):
    env = {**os.environ, "DATABASE_URL": url, "SECRET_KEY": "switch-test-only"}
    return subprocess.run([sys.executable, *args], cwd=BACKEND, env=env, capture_output=True, text=True, timeout=180)


def _bindings(db):
    with sqlite3.connect(db) as c:
        instances = c.execute("SELECT instance_id, pack_key, pack_version, status, current_round FROM simulation_instance ORDER BY 1").fetchall()
        runs = c.execute("SELECT instance_id, pack_key, current_round FROM simulation_run_v1 ORDER BY 1, team_id").fetchall()
    return instances, runs


def test_switch_moves_an_unplayed_cohort_and_refuses_a_played_one():
    with tempfile.TemporaryDirectory(prefix="mis_sim_browser_", dir="/tmp") as directory:
        db = Path(directory) / "switch.db"
        url = f"sqlite+aiosqlite:///{db}"
        seeded = _run(["-c", OLD_COHORT, url], url)
        assert seeded.returncode == 0, seeded.stdout + seeded.stderr
        before = _bindings(db)
        assert [row[1] for row in before[0]] == ["riverside_grocery", "m2_isolation_fixture"]

        dry = _run(["scripts/switch_demo_to_quellis.py"], url)
        assert dry.returncode == 0, dry.stdout + dry.stderr
        assert "dry run" in dry.stdout and _bindings(db) == before

        applied = _run(["scripts/switch_demo_to_quellis.py", "--apply"], url)
        assert applied.returncode == 0, applied.stdout + applied.stderr
        instances, runs = _bindings(db)
        assert instances == [(1, "quellis_energy", "0.1.1", "active", 1), (2, "quellis_isolation_fixture", "0.1.1", "active", 1)]
        assert runs == [(1, "quellis_energy", 1)] * 2 + [(2, "quellis_isolation_fixture", 1)] * 2

        again = _run(["scripts/switch_demo_to_quellis.py", "--apply"], url)
        assert again.returncode == 0 and "already on quellis_energy" in again.stdout
        assert _bindings(db) == (instances, runs)

    with tempfile.TemporaryDirectory(prefix="mis_sim_browser_", dir="/tmp") as directory:
        db = Path(directory) / "played.db"
        url = f"sqlite+aiosqlite:///{db}"
        assert _run(["-c", OLD_COHORT, url], url).returncode == 0
        with sqlite3.connect(db) as c:
            c.execute("UPDATE simulation_sheet_v1 SET revision = 2 WHERE instance_id = 1 AND team_id = 1")
        before = _bindings(db)
        refused = _run(["scripts/switch_demo_to_quellis.py", "--apply"], url)
        assert refused.returncode != 0 and "REFUSED instance 1" in refused.stdout + refused.stderr
        assert _bindings(db) == before
