"""Replicate the public demo account's live state in the local database.

The hosted site at https://coding-task-factory.vercel.app/ keeps a mutable demo
account (``developer@codingtaskfactory.io``). Its profile counters, submissions,
certificates, and course progress are part of what visitors see after signing
in, so a fresh seed of the upstream backend (2,450 points / 28 solved / empty
submission history) does not reproduce the live experience.

``demo_state.json`` is a snapshot of those live records. This module applies it
once, only to the demo account and only while that account is still pristine, so
normal local usage is never overwritten on restart.
"""

from __future__ import annotations

import datetime
import json
import pathlib
from typing import Any

from sqlalchemy.orm import Session

from app.models import (
    Certificate,
    CourseLMSProgress,
    MLCourseProgress,
    Submission,
    User,
)

SNAPSHOT_PATH = pathlib.Path(__file__).resolve().parent / "seed_data" / "demo_state.json"
DEMO_USER_ID = "user-demo-alex"


def _parse_dt(value: str | None) -> datetime.datetime | None:
    if not value:
        return None
    try:
        return datetime.datetime.fromisoformat(value.replace("Z", "+00:00")).replace(
            tzinfo=None
        )
    except ValueError:
        return None


def _filtered(model: Any, payload: dict[str, Any]) -> dict[str, Any]:
    columns = {column.name for column in model.__table__.columns}
    return {key: value for key, value in payload.items() if key in columns}


def apply_demo_state(db: Session, snapshot_path: pathlib.Path | None = None) -> bool:
    """Apply the captured live demo state if the demo account is still pristine.

    Returns ``True`` when the snapshot was applied, ``False`` when it was skipped
    (missing file, missing demo user, or the account already has submissions).
    """

    path = snapshot_path or SNAPSHOT_PATH
    if not path.is_file():
        return False

    demo = db.query(User).filter(User.id == DEMO_USER_ID).first()
    if demo is None:
        demo = db.query(User).filter(User.email == "developer@codingtaskfactory.io").first()
    if demo is None:
        return False

    already_used = (
        db.query(Submission).filter(Submission.user_id == demo.id).count() > 0
    )
    if already_used:
        return False

    snapshot = json.loads(path.read_text(encoding="utf-8"))
    user = snapshot.get("user", {})
    for field in (
        "full_name",
        "role",
        "experience",
        "preferred_languages",
        "goals",
        "avatar_url",
        "points",
        "streak",
        "solved_count",
        "has_completed_onboarding",
    ):
        if field in user:
            setattr(demo, field, user[field])
    created_at = _parse_dt(user.get("created_at"))
    if created_at is not None:
        demo.created_at = created_at

    for payload in snapshot.get("submissions", []):
        record = _filtered(Submission, payload)
        record["created_at"] = _parse_dt(payload.get("created_at"))
        record["user_id"] = demo.id
        if db.get(Submission, record["id"]) is None:
            db.add(Submission(**record))

    for payload in snapshot.get("certificates", []):
        record = _filtered(Certificate, payload)
        record["issue_date"] = _parse_dt(payload.get("issue_date"))
        record["user_id"] = demo.id
        if db.get(Certificate, record["id"]) is None:
            db.add(Certificate(**record))

    ml_progress = snapshot.get("courses", {}).get("ml")
    if ml_progress:
        progress = (
            db.query(MLCourseProgress)
            .filter(MLCourseProgress.user_id == demo.id)
            .first()
        )
        if progress is None:
            progress = MLCourseProgress(id=f"progress-{demo.id}", user_id=demo.id)
            db.add(progress)
        for field in (
            "completed_lessons",
            "lesson_notes",
            "quiz_results",
            "practice_quiz_best_score",
            "final_exam_score",
            "final_exam_passed",
            "final_exam_violations",
            "final_exam_log",
        ):
            if field in ml_progress:
                setattr(progress, field, ml_progress[field])

    for course_id in ("dl", "ds", "biz", "agentic"):
        course_progress = snapshot.get("courses", {}).get(course_id)
        if not course_progress:
            continue
        track_course_id = f"{course_id}-course"
        progress = (
            db.query(CourseLMSProgress)
            .filter(
                CourseLMSProgress.user_id == demo.id,
                CourseLMSProgress.course_id == track_course_id,
            )
            .first()
        )
        if progress is None:
            progress = CourseLMSProgress(
                id=f"progress-{demo.id}-{track_course_id}",
                user_id=demo.id,
                course_id=track_course_id,
            )
            db.add(progress)
        for field in (
            "completed_lessons",
            "lesson_notes",
            "quiz_results",
            "practice_quiz_best_score",
            "final_exam_score",
            "final_exam_passed",
            "final_exam_violations",
            "final_exam_log",
        ):
            if field in course_progress:
                setattr(progress, field, course_progress[field])

    db.commit()
    return True
