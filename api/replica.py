"""Vercel Python entrypoint for the self-hosted replica API.

The replica frontend calls ``/replica-api/*`` so it cannot collide with the
Control Room API mounted at ``/api/*``. This module exposes the vendored
Coding Task Factory FastAPI app and rewrites the incoming path back to the
``/api/*`` routes the upstream application defines.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "replica" / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app as replica_app  # noqa: E402

PREFIX = "/replica-api"
TARGET = "/api"


class MapPrefix:
    """ASGI wrapper that maps ``/replica-api/x`` to the app's ``/api/x``."""

    def __init__(self, app: Any, prefix: str = PREFIX, target: str = TARGET) -> None:
        self.app = app
        self.prefix = prefix
        self.target = target

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") in {"http", "websocket"}:
            path = scope.get("path", "")
            if path == self.prefix or path.startswith(f"{self.prefix}/"):
                scope = dict(scope)
                suffix = path[len(self.prefix):] or "/"
                scope["path"] = self.target + ("" if suffix == "/" else suffix)
                raw_path = scope.get("raw_path")
                prefix_bytes = self.prefix.encode()
                if raw_path and raw_path.startswith(prefix_bytes):
                    suffix_bytes = raw_path[len(prefix_bytes):] or b"/"
                    scope["raw_path"] = self.target.encode() + (
                        b"" if suffix_bytes == b"/" else suffix_bytes
                    )
        await self.app(scope, receive, send)


app = MapPrefix(replica_app)

__all__ = ["app"]
