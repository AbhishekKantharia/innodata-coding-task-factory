"""Run the self-hosted replica API on http://127.0.0.1:8001.

The API is the upstream Coding Task Factory backend vendored under
``replica/backend``. It owns its own SQLite database, which is created and
seeded (368 challenges, assessments, videos) on first boot.

Usage:
    python replica/run.py
    REPLICA_PORT=9000 python replica/run.py
"""

from __future__ import annotations

import os
import pathlib
import sys

BACKEND_DIR = pathlib.Path(__file__).resolve().parent / "backend"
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

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import uvicorn  # noqa: E402

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=os.environ.get("REPLICA_HOST", "127.0.0.1"),
        port=int(os.environ.get("REPLICA_PORT", "8001")),
        app_dir=str(BACKEND_DIR),
        reload=False,
    )
