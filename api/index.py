"""Vercel Python ASGI entrypoint for the Coding Task Factory Control Room API."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend import database  # noqa: E402
from backend.main import create_app  # noqa: E402
from task_factory.config import PINNED_BASE_COMMIT, get_settings  # noqa: E402
from task_factory.harbor_writer import write_text_lf  # noqa: E402
from task_factory.schemas import (  # noqa: E402
    TaskRecord,
    TaskStatus,
    ValidationMode,
    ValidationOutcome,
    VerifierSummary,
)

SAMPLE_TASK_ID = "click-00-manual-sample"
SEED_RUN_ID = "run_20261128_224232"
SEED_MODES: tuple[tuple[ValidationMode, str], ...] = (
    ("harbor_nop", "nop/2026-11-28__22-42-32/click-00-manual-sample__jsLiMEu"),
    ("harbor_oracle", "oracle/2026-11-28__22-43-25/click-00-manual-sample__JaPnjbA"),
)


def _has_packaged_tasks(tasks_dir: Path) -> bool:
    if not tasks_dir.is_dir():
        return False
    return any((child / "task.toml").is_file() for child in tasks_dir.iterdir() if child.is_dir())


def _duration_from_result(result_path: Path) -> float:
    if not result_path.is_file():
        return 0.0
    try:
        payload = json.loads(result_path.read_text(encoding="utf-8"))
        started = datetime.fromisoformat(str(payload["started_at"]))
        finished = datetime.fromisoformat(str(payload["finished_at"]))
        return max(0.0, round((finished - started).total_seconds(), 2))
    except (OSError, ValueError, KeyError, TypeError):
        return 0.0


def _seed_outcome(
    mode: ValidationMode,
    trial_dir: Path,
    evidence_dir: Path,
) -> ValidationOutcome:
    evidence_dir.mkdir(parents=True, exist_ok=True)
    src_log = trial_dir / "verifier" / "pytest.log"
    dest_log = evidence_dir / "pytest.log"
    if src_log.is_file():
        shutil.copy2(src_log, dest_log)

    summary_path = trial_dir / "verifier" / "verifier_summary.json"
    summary = VerifierSummary.model_validate_json(summary_path.read_text(encoding="utf-8"))
    accepted = (
        summary.reward == 0.0
        if mode == "harbor_nop"
        else summary.reward == 1.0 and summary.f2p_passed == summary.f2p_total
    )
    return ValidationOutcome(
        task_id=SAMPLE_TASK_ID,
        mode=mode,
        reward=summary.reward,
        passed_feature=summary.f2p_passed,
        total_feature=summary.f2p_total,
        passed_regression=summary.p2p_passed,
        total_regression=summary.p2p_total,
        duration_sec=_duration_from_result(trial_dir / "result.json"),
        log_path=str(dest_log if dest_log.is_file() else evidence_dir),
        accepted=accepted,
        status=summary.status,
    )


def _seed_sample_fixture(artifacts_dir: Path, repo_root: Path) -> None:
    sample_src = repo_root / "tests" / "fixtures" / "sample_task" / SAMPLE_TASK_ID
    harbor_src = repo_root / "tests" / "fixtures" / "harbor_output"
    if not sample_src.is_dir():
        return

    task_dest = artifacts_dir / "tasks" / SAMPLE_TASK_ID
    if not task_dest.exists():
        shutil.copytree(
            sample_src,
            task_dest,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )

    outcomes: list[ValidationOutcome] = []
    for mode, rel_trial in SEED_MODES:
        trial_dir = harbor_src / rel_trial
        if trial_dir.is_dir():
            evidence_dir = artifacts_dir / "validation_evidence" / SAMPLE_TASK_ID / mode
            outcomes.append(_seed_outcome(mode, trial_dir, evidence_dir))

    run_dir = artifacts_dir / "runs" / SEED_RUN_ID
    run_meta = {
        "run_id": SEED_RUN_ID,
        "status": "completed",
        "config": {
            "repo": "pallets/click",
            "base_commit": PINNED_BASE_COMMIT,
            "count": 1,
            "axes": ["testing-completion"],
            "run_harbor": True,
            "run_mutations": False,
            "llm_mode": "replay",
        },
        "started_at": "2026-11-28T17:12:32+00:00",
        "finished_at": "2026-11-28T17:14:01+00:00",
    }
    write_text_lf(run_dir / "run.json", json.dumps(run_meta, indent=2, sort_keys=True))

    record = TaskRecord(
        task_id=SAMPLE_TASK_ID,
        run_id=SEED_RUN_ID,
        axis="testing-completion",
        title="Line-oriented access to captured CLI output in click.testing.Result",
        difficulty="easy",
        target_files=["src/click/testing.py"],
        status=TaskStatus.HARBOR_PASSED,
        repair_attempts=0,
        package_path=str(task_dest),
        validations=outcomes,
    )
    state_payload: dict[str, Any] = record.model_dump(mode="json")
    state_payload["last_error"] = None
    state_payload["updated_at"] = "2026-11-28T17:14:01+00:00"
    write_text_lf(
        run_dir / "tasks" / SAMPLE_TASK_ID / "state.json",
        json.dumps(state_payload, indent=2, sort_keys=True),
    )

    events = [
        {
            "seq": 1,
            "run_id": SEED_RUN_ID,
            "stage": "run",
            "task_id": None,
            "level": "info",
            "message": "started",
            "timestamp": "2026-11-28T17:12:32+00:00",
            "data": {},
        },
        {
            "seq": 2,
            "run_id": SEED_RUN_ID,
            "stage": "harbor_nop",
            "task_id": SAMPLE_TASK_ID,
            "level": "info",
            "message": "reward=0.0 (accepted)",
            "timestamp": "2026-11-28T17:13:03+00:00",
            "data": {"reward": 0.0},
        },
        {
            "seq": 3,
            "run_id": SEED_RUN_ID,
            "stage": "harbor_oracle",
            "task_id": SAMPLE_TASK_ID,
            "level": "info",
            "message": "reward=1.0 (accepted)",
            "timestamp": "2026-11-28T17:14:00+00:00",
            "data": {"reward": 1.0},
        },
        {
            "seq": 4,
            "run_id": SEED_RUN_ID,
            "stage": "run",
            "task_id": None,
            "level": "info",
            "message": "completed",
            "timestamp": "2026-11-28T17:14:01+00:00",
            "data": {"seeded_fixture": True},
        },
    ]
    write_text_lf(run_dir / "events.jsonl", "\n".join(json.dumps(e) for e in events))


def prepare_vercel_runtime(
    *,
    runtime_root: Path | None = None,
    repo_root: Path = REPO_ROOT,
) -> Path:
    """Copy read-only repo artifacts to ``/tmp`` and seed ``click-00-manual-sample`` if empty."""
    root = Path(runtime_root or (Path(tempfile.gettempdir()) / "innodata-task-factory-vercel"))
    artifacts = root / "artifacts"
    if not artifacts.exists():
        src_artifacts = repo_root / "artifacts"
        if src_artifacts.is_dir():
            shutil.copytree(
                src_artifacts,
                artifacts,
                ignore=shutil.ignore_patterns(
                    "runs", "harbor_runs", "*.db*", "__pycache__", "*.pyc"
                ),
            )
        else:
            artifacts.mkdir(parents=True, exist_ok=True)
    (root / "cache").mkdir(parents=True, exist_ok=True)
    if not _has_packaged_tasks(artifacts / "tasks"):
        _seed_sample_fixture(artifacts, repo_root)
    return root


def create_vercel_app(*, runtime_root: Path | None = None, repo_root: Path = REPO_ROOT) -> FastAPI:
    """Configure writable serverless paths and build the FastAPI Control Room app."""
    root = prepare_vercel_runtime(runtime_root=runtime_root, repo_root=repo_root)
    os.environ["ARTIFACTS_DIR"] = str(root / "artifacts")
    os.environ["CACHE_DIR"] = str(root / "cache")
    os.environ["DB_PATH"] = str(root / "factory.db")
    vercel_url = os.environ.get("VERCEL_URL", "").strip()
    if vercel_url and "CORS_ORIGINS" not in os.environ:
        os.environ["CORS_ORIGINS"] = f"http://localhost:5173,https://{vercel_url}"
    get_settings.cache_clear()
    database.dispose_engines()
    engine = database.get_engine()
    database.init_db(engine)
    database.reindex_from_artifacts()
    return create_app()


def _build_entrypoint_app() -> FastAPI:
    if os.environ.get("VERCEL"):
        return create_vercel_app()
    return create_app()


app = _build_entrypoint_app()

__all__ = ["app", "create_vercel_app", "prepare_vercel_runtime"]
