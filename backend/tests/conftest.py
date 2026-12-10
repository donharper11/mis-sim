"""Explicit non-production auth secret for isolated test processes."""

from __future__ import annotations

import os

os.environ.setdefault("SECRET_KEY", "mis-sim-test-only-secret")
# The app has no built-in database URL (no default credentials in code); tests that need a
# database open their own SQLite file, so this only satisfies settings at import time.
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://mis_sim:mis_sim@db:5432/mis_sim")
