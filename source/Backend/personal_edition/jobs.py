"""Durable, owner-scoped research job registry for Personal Edition.

Jobs are read-only research work.  The registry is deliberately small and
stores status plus the completed JSON result in Neon so a Render restart does
not turn a completed certification into an in-memory-only artifact.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table, Text, and_, select, update
from sqlalchemy.exc import IntegrityError

from db import engine as default_engine


metadata = MetaData()
jobs = Table(
    "personal_research_jobs_v1", metadata,
    Column("job_id", String(36), primary_key=True),
    Column("job_type", String(48), nullable=False),
    Column("owner_id", String(128), nullable=False),
    Column("dedupe_key", String(128), nullable=False),
    Column("status", String(16), nullable=False),
    Column("progress", Integer, nullable=False, default=0),
    Column("stage", String(128), nullable=False, default="queued"),
    Column("payload_json", Text, nullable=False),
    Column("result_json", Text),
    Column("result_id", String(128)),
    Column("error", Text),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("started_at", DateTime(timezone=True)),
    Column("finished_at", DateTime(timezone=True)),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)

_LOCAL_LOCK = threading.Lock()


def _engine(engine=None):
    if engine is not None:
        return engine
    # The owner-auth store and research registry must always share the
    # application's configured database.  Looking up its engine lazily also
    # keeps isolated authentication fixtures on their temporary database.
    try:
        from personal_edition import auth_store
        return auth_store.default_engine
    except Exception:
        return default_engine


def _now():
    return datetime.now(timezone.utc)


def _payload_hash(payload: dict) -> str:
    material = json.dumps(payload or {}, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:48]


def ensure_table(*, engine=None):
    """Test/development helper; production schema is installed by Alembic."""
    metadata.create_all(_engine(engine), tables=[jobs], checkfirst=True)


def _row_payload(row, *, include_result: bool = True):
    if not row:
        return None
    data = dict(row)
    for key in ("created_at", "started_at", "finished_at", "updated_at"):
        if data.get(key) is not None and hasattr(data[key], "isoformat"):
            data[key] = data[key].isoformat()
    try:
        data["payload"] = json.loads(data.pop("payload_json") or "{}")
    except (TypeError, ValueError):
        data["payload"] = {}
    if include_result:
        try:
            data["result"] = json.loads(data.pop("result_json")) if data.get("result_json") else None
        except (TypeError, ValueError):
            data["result"] = None
    else:
        data["result"] = None
        data.pop("result_json", None)
    data.pop("result_json", None)
    return data


def _find(owner_id, job_type, dedupe_key, *, engine=None):
    with _engine(engine).begin() as connection:
        row = connection.execute(
            select(jobs).where(and_(
                jobs.c.owner_id == str(owner_id),
                jobs.c.job_type == str(job_type),
                jobs.c.dedupe_key == str(dedupe_key),
                jobs.c.status.in_(["queued", "running", "completed"]),
            )).order_by(jobs.c.created_at.desc()).limit(1)
        ).mappings().first()
    return _row_payload(row)


def create(owner_id: str, job_type: str, payload: dict, *, engine=None):
    """Return ``(job, created)`` and deduplicate queued/running/completed work."""
    payload = payload or {}
    dedupe_key = f"{job_type}:{_payload_hash(payload)}"
    with _LOCAL_LOCK:
        existing = _find(owner_id, job_type, dedupe_key, engine=engine)
        if existing:
            return existing, False
        job_id = str(uuid.uuid4())
        now = _now()
        values = {
            "job_id": job_id, "job_type": str(job_type), "owner_id": str(owner_id),
            "dedupe_key": dedupe_key, "status": "queued", "progress": 0,
            "stage": "queued", "payload_json": json.dumps(payload, sort_keys=True),
            "created_at": now, "updated_at": now,
        }
        try:
            with _engine(engine).begin() as connection:
                connection.execute(jobs.insert().values(**values))
        except IntegrityError:
            existing = _find(owner_id, job_type, dedupe_key, engine=engine)
            if existing:
                return existing, False
            raise
    return _row_payload(values), True


def get(job_id: str, owner_id: str | None = None, *, engine=None, include_result: bool = True):
    with _engine(engine).begin() as connection:
        query = select(jobs).where(jobs.c.job_id == str(job_id))
        if owner_id is not None:
            query = query.where(jobs.c.owner_id == str(owner_id))
        row = connection.execute(query).mappings().first()
    return _row_payload(row, include_result=include_result)


def list_for_owner(owner_id: str, job_type: str | None = None, *, limit: int = 8, engine=None, include_result: bool = True):
    """Return recent owner-scoped jobs for refresh/recovery UI."""
    limit = max(1, min(int(limit), 32))
    with _engine(engine).begin() as connection:
        query = select(jobs).where(jobs.c.owner_id == str(owner_id))
        if job_type:
            query = query.where(jobs.c.job_type == str(job_type))
        rows = connection.execute(
            query.order_by(jobs.c.created_at.desc()).limit(limit)
        ).mappings().all()
    return [_row_payload(row, include_result=include_result) for row in rows]


def latest_job(job_type: str, *, engine=None):
    """Return compact metadata without parsing a potentially large result."""
    with _engine(engine).begin() as connection:
        row = connection.execute(
            select(jobs).where(jobs.c.job_type == str(job_type))
            .order_by(jobs.c.created_at.desc()).limit(1)
        ).mappings().first()
    return _row_payload(row, include_result=False)


def claim(job_id: str, *, engine=None) -> bool:
    now = _now()
    with _engine(engine).begin() as connection:
        result = connection.execute(
            update(jobs).where(and_(jobs.c.job_id == str(job_id), jobs.c.status == "queued"))
            .values(status="running", started_at=now, updated_at=now, stage="starting", progress=1)
        )
    return bool(result.rowcount)


def resume_stopped_local(job_id: str, *, engine=None) -> bool:
    """Reopen only the Render-OOM stop marker for the approved Mac runner.

    This is intentionally narrower than a general retry: a local runner may
    resume the exact owner job that was stopped after Render's memory kill,
    while queued/running/completed jobs and all other failure reasons remain
    untouched.
    """
    now = _now()
    with _engine(engine).begin() as connection:
        result = connection.execute(
            update(jobs).where(and_(
                jobs.c.job_id == str(job_id),
                jobs.c.status == "failed",
                jobs.c.stage == "stopped_render_oom",
            )).values(status="running", started_at=now, updated_at=now,
                      finished_at=None, stage="local_runner_starting", error=None)
        )
    return bool(result.rowcount)


def progress(job_id: str, value: int, stage: str, *, engine=None):
    with _engine(engine).begin() as connection:
        connection.execute(update(jobs).where(jobs.c.job_id == str(job_id)).values(
            progress=max(0, min(100, int(value))), stage=str(stage)[:128], updated_at=_now()
        ))


def complete(job_id: str, result: dict, *, result_id: str | None = None, engine=None):
    with _engine(engine).begin() as connection:
        connection.execute(update(jobs).where(jobs.c.job_id == str(job_id)).values(
            status="completed", progress=100, stage="completed",
            result_json=json.dumps(result or {}, sort_keys=True, allow_nan=False),
            result_id=str(result_id) if result_id else None,
            finished_at=_now(), updated_at=_now(), error=None,
        ))


def fail(job_id: str, error: str, *, engine=None):
    with _engine(engine).begin() as connection:
        connection.execute(update(jobs).where(jobs.c.job_id == str(job_id)).values(
            status="failed", stage="failed", error=str(error)[:2000],
            finished_at=_now(), updated_at=_now(),
        ))


def find_result(result_id: str, *, engine=None):
    with _engine(engine).begin() as connection:
        row = connection.execute(select(jobs).where(jobs.c.result_id == str(result_id)).order_by(jobs.c.finished_at.desc()).limit(1)).mappings().first()
    return _row_payload(row)


def latest_result(job_type: str, *, engine=None):
    with _engine(engine).begin() as connection:
        row = connection.execute(
            select(jobs).where(and_(jobs.c.job_type == str(job_type), jobs.c.status == "completed"))
            .order_by(jobs.c.finished_at.desc()).limit(1)
        ).mappings().first()
    return ( _row_payload(row) or {} ).get("result")


def resume_candidates(*, engine=None, stale_after_seconds: int = 120):
    """Return queued work and re-queue work abandoned by a process restart."""
    chosen = _engine(engine)
    cutoff = _now().timestamp() - int(stale_after_seconds)
    try:
        with chosen.begin() as connection:
            rows = connection.execute(
                select(jobs).where(jobs.c.status == "queued")
                .order_by(jobs.c.created_at.asc()).limit(4)
            ).mappings().all()
            stale = connection.execute(
                select(jobs.c.job_id).where(and_(
                    jobs.c.status == "running",
                    jobs.c.updated_at < datetime.fromtimestamp(cutoff, tz=timezone.utc),
                )).limit(4)
            ).scalars().all()
            if stale:
                connection.execute(update(jobs).where(jobs.c.job_id.in_(stale)).values(
                    status="queued", stage="requeued_after_restart", updated_at=_now(), error=None
                ))
                rows += connection.execute(select(jobs).where(jobs.c.job_id.in_(stale))).mappings().all()
    except Exception:
        # Startup must remain available if a migration is still being applied;
        # the next request will create/read the registry normally.
        return []
    return [_row_payload(row) for row in rows]

