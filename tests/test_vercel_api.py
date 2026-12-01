"""Tests for the Vercel serverless FastAPI entrypoint and fixture seeding."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.index import SAMPLE_TASK_ID, SEED_RUN_ID, create_vercel_app
from backend import database
from task_factory.config import PINNED_BASE_COMMIT, get_settings


def test_vercel_app_seeds_sample_task_and_serves_api(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runtime_root = tmp_path / "vercel-runtime"
    monkeypatch.setenv("VERCEL_URL", "innodata-coding-task-factory.vercel.app")
    try:
        app = create_vercel_app(runtime_root=runtime_root)
        with TestClient(app) as client:
            health = client.get("/api/health")
            assert health.status_code == 200
            assert health.json()["base_commit"] == PINNED_BASE_COMMIT

            tasks = client.get("/api/tasks")
            assert tasks.status_code == 200
            items = tasks.json()
            assert len(items) == 1
            assert items[0]["task_id"] == SAMPLE_TASK_ID
            assert items[0]["nop_reward"] == 0.0
            assert items[0]["oracle_reward"] == 1.0

            detail = client.get(f"/api/tasks/{SAMPLE_TASK_ID}")
            assert detail.status_code == 200
            body = detail.json()
            assert "output_lines" in body["instruction_md"]
            assert len(body["fail_to_pass"]) == 7
            assert len(body["pass_to_pass"]) == 2434
            assert len(body["validations"]) == 2

            nop_log = client.get(f"/api/tasks/{SAMPLE_TASK_ID}/logs/harbor_nop")
            assert nop_log.status_code == 200
            assert "7 failed, 2434 passed" in nop_log.text

            oracle_log = client.get(f"/api/tasks/{SAMPLE_TASK_ID}/logs/harbor_oracle")
            assert oracle_log.status_code == 200
            assert "2441 passed" in oracle_log.text

            exported = client.get(f"/api/tasks/{SAMPLE_TASK_ID}/export")
            assert exported.status_code == 200
            with zipfile.ZipFile(io.BytesIO(exported.content)) as zf:
                assert f"{SAMPLE_TASK_ID}/task.toml" in zf.namelist()
                assert f"{SAMPLE_TASK_ID}/instruction.md" in zf.namelist()
                assert not any(
                    "__pycache__" in name or name.endswith(".pyc") for name in zf.namelist()
                )

            runs = client.get("/api/runs")
            assert runs.status_code == 200
            assert runs.json()[0]["run_id"] == SEED_RUN_ID
            assert runs.json()[0]["tasks_accepted"] == 1
    finally:
        for var in ("ARTIFACTS_DIR", "CACHE_DIR", "DB_PATH", "CORS_ORIGINS", "VERCEL_URL"):
            monkeypatch.delenv(var, raising=False)
        get_settings.cache_clear()
        database.dispose_engines()
