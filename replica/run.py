"""Run the self-hosted replica API on http://127.0.0.1:8001.

The API is the upstream Coding Task Factory backend vendored under
``replica/backend``. It owns its own SQLite database, which is created and
seeded (368 challenges, assessments, videos) on first boot. The public demo
account's live state (profile counters, submissions, certificates, course
progress) is applied from ``replica/seed_data/demo_state.json`` while that
account is still pristine.

Usage:
    python replica/run.py
    REPLICA_PORT=9000 python replica/run.py
"""

from __future__ import annotations

import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
BACKEND_DIR = HERE / "backend"
DB_PATH = BACKEND_DIR / "coding_task_factory.db"

# Keep the SQLite file next to the vendored backend regardless of the caller's
# working directory. ``DATABASE_URL`` still wins when supplied by the operator.
os.environ.setdefault("DATABASE_URL", f"sqlite:///{DB_PATH.as_posix()}")
os.environ.setdefault(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,"
    "http://localhost:4173,http://127.0.0.1:4173,"
    "http://localhost:5174,http://127.0.0.1:5174",
)

for path in (str(HERE), str(BACKEND_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

import uvicorn  # noqa: E402

from app.database import SessionLocal  # noqa: E402
from app.main import app, ensure_initial_seed  # noqa: E402
from demo_state import apply_demo_state  # noqa: E402


def bootstrap() -> None:
    db = SessionLocal()
    try:
        ensure_initial_seed(db)
        apply_demo_state(db)
    finally:
        db.close()


if __name__ == "__main__":
    bootstrap()
    uvicorn.run(
        app,
        host=os.environ.get("REPLICA_HOST", "127.0.0.1"),
        port=int(os.environ.get("REPLICA_PORT", "8001")),
        reload=False,
    )
