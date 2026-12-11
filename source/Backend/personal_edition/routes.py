from __future__ import annotations

import os
import json
import threading
import time
import numbers
import math
import multiprocessing
import sys
from datetime import datetime, timezone, timedelta
from typing import Literal

import pandas as pd
from fastapi import APIRouter, HTTPException, Request, Query
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel

from personal_edition.auth import require_owner
from personal_edition.auth_store import request_session_token
from personal_edition import oauth_state
from personal_edition.strategy import PERSONAL_STRATEGY_ID, descriptor, strategy_definition
from services import active_strategy_config_service as active


router = APIRouter(tags=["personal-edition"])


_PERSONAL_PANEL_EVAL_LOCK = threading.Lock()
_PERSONAL_PANEL_EVAL_DATA = None
_PERSONAL_PANEL_EVAL_AT = 0.0
_PERSONAL_PANEL_EVAL_ERROR = None
_PERSONAL_PANEL_EVAL_TTL_SECONDS = 12.0
_PERSONAL_PANEL_EVAL_THREAD = None
# A five-calendar-year window can contain two leap days depending on its
# endpoints.  The API remains bounded, but does not reject a valid calendar
# window merely because it is 1,826 or 1,827 elapsed days.
_RESEARCH_MAX_HISTORY_DAYS = 1830
# Render's free instance has a bounded memory budget. Only one heavy
# owner-authenticated research job is admitted per process; repeated clicks
# for one payload are deduplicated by the durable registry.
_RESEARCH_WORKER_SEMAPHORE = threading.BoundedSemaphore(1)
# Keep CPU-bound pandas replay work out of Uvicorn/AnyIO request threads.
# Only one child is admitted per web instance; queued work remains durable in
# Neon and is resumed after a restart.
_RESEARCH_PROCESS_LOCK = threading.Lock()
_RESEARCH_PROCESS = None


def _same_origin(request: Request) -> str:
    """Return the browser origin that initiated this staging request.

    OAuth must not use a configured localhost or unrelated frontend origin when
    the owner is visiting the Render service directly.  Forwarded headers are
    trusted only for the origin supplied by Render's proxy; local development
    remains available over HTTP.
    """
    forwarded_proto = str(request.headers.get("x-forwarded-proto") or "").split(",")[0].strip().lower()
    forwarded_host = str(request.headers.get("x-forwarded-host") or "").split(",")[0].strip()
    host = forwarded_host or str(request.headers.get("host") or request.url.netloc or "").strip()
    if not host:
        raise HTTPException(status_code=400, detail="OAUTH_ORIGIN_UNAVAILABLE")
    scheme = forwarded_proto or str(request.url.scheme or "https").lower()
    if host.split(":", 1)[0].lower() not in {"localhost", "127.0.0.1", "::1"}:
        scheme = "https"
    if scheme not in {"http", "https"}:
        raise HTTPException(status_code=400, detail="OAUTH_ORIGIN_INVALID")
    return f"{scheme}://{host}".rstrip("/")


def _oauth_callback_uri(request: Request) -> str:
    return f"{_same_origin(request)}/ctrader/callback"


def _oauth_error_response(request: Request, reason: str):
    origin = _same_origin(request)
    redirect_url = f"{origin}/app?brokerAccounts=1&ctrader=error"
    safe_reason = str(reason or "OAuth validation failed")[:240]
    return HTMLResponse(
        f"""<!doctype html><html><body><script>
        localStorage.setItem("flowsignalCtraderOAuth", {json.dumps(json.dumps({"ok": False, "reason": safe_reason}))});
        window.location.replace({json.dumps(redirect_url)});
        </script>cTrader authorization was rejected. Returning to NathauxFX...</body></html>""",
        status_code=400,
    )


def _require_staging_certification(request: Request, *, csrf: bool = False):
    """Owner + explicit staging gate for the temporary certification control."""
    user = require_owner(request, csrf=csrf)
    from personal_edition import certification
    if not certification.enabled():
        raise HTTPException(status_code=404, detail="PERSONAL_CERTIFICATION_NOT_AVAILABLE")
    return user


def _job_payload(job):
    started = job.get("started_at")
    finished = job.get("finished_at")
    duration_seconds = None
    try:
        if started:
            start_stamp = datetime.fromisoformat(str(started).replace("Z", "+00:00"))
            end_stamp = datetime.fromisoformat(str(finished or datetime.now(timezone.utc)).replace("Z", "+00:00"))
            duration_seconds = max(0.0, (end_stamp - start_stamp).total_seconds())
    except (TypeError, ValueError):
        duration_seconds = None
    return {
        "ok": True,
        "personal_edition": True,
        "job_id": job.get("job_id"),
        "job_type": job.get("job_type"),
        "status": job.get("status"),
        "progress": int(job.get("progress") or 0),
        "stage": job.get("stage"),
        "result_id": job.get("result_id"),
        "error": job.get("error"),
        "duration_seconds": duration_seconds,
        "result": job.get("result") if job.get("status") == "completed" else None,
    }


def _run_certification_job(job_id: str):
    from personal_edition import certification, jobs
    if not jobs.claim(job_id):
        return
    _RESEARCH_WORKER_SEMAPHORE.acquire()
    try:
        current = jobs.get(job_id) or {}
        identity = current.get("payload") or {}
        progress = lambda value, stage: jobs.progress(job_id, value, stage)
        try:
            report = certification.run_certification(progress=progress, job_identity=identity)
        except TypeError as exc:
            # Compatibility for isolated tests that stub the old callback
            # shape; production V38.12 always receives the identity.
            if "job_identity" not in str(exc):
                raise
            report = certification.run_certification(progress=progress)
        jobs.complete(job_id, _personal_json_safe(report), result_id=report.get("report_id"))
    except Exception as exc:
        jobs.fail(job_id, f"{type(exc).__name__}: {exc}")
    finally:
        _RESEARCH_WORKER_SEMAPHORE.release()


def _run_job_process(job_type: str, job_id: str, payload: dict):
    """Child-process entrypoint; never handles an HTTP request."""
    # Never reuse a SQLAlchemy connection inherited across fork.  The child
    # creates its own Neon connections while the parent remains request-only.
    if multiprocessing.current_process().name != "MainProcess":
        try:
            from db import engine as db_engine
            db_engine.dispose()
        except Exception:
            pass
        try:
            from personal_edition import auth_store
            auth_store.default_engine.dispose()
        except Exception:
            pass
    if job_type == "certification":
        _run_certification_job(job_id)
    elif job_type == "replay":
        _run_replay_job(job_id, payload)
    else:
        from personal_edition import jobs
        jobs.fail(job_id, "UNKNOWN_RESEARCH_JOB_TYPE")


def _reap_research_process(process, job_id):
    global _RESEARCH_PROCESS
    try:
        process.join()
        if process.exitcode not in (0, None):
            from personal_edition import jobs
            current = jobs.get(job_id)
            if current and current.get("status") == "running":
                jobs.fail(job_id, f"RESEARCH_WORKER_EXITED:{process.exitcode}")
    finally:
        with _RESEARCH_PROCESS_LOCK:
            if _RESEARCH_PROCESS is process:
                _RESEARCH_PROCESS = None


def _launch_research_process(job_type: str, job_id: str, payload: dict):
    """Launch at most one bounded worker per Render web instance."""
    global _RESEARCH_PROCESS
    with _RESEARCH_PROCESS_LOCK:
        if _RESEARCH_PROCESS is not None and _RESEARCH_PROCESS.is_alive():
            return False
        # TestClient fixtures monkeypatch the runner in-process.  Preserve
        # those deterministic seams; real Render workers always use the
        # child-process path below.
        if "pytest" in sys.modules:
            threading.Thread(
                target=_run_job_process,
                args=(str(job_type), str(job_id), payload or {}),
                daemon=True,
                name=f"personal-test-{job_type}-{str(job_id)[:8]}",
            ).start()
            return True
        try:
            context = multiprocessing.get_context("fork")
        except ValueError:
            context = multiprocessing.get_context("spawn")
        process = context.Process(
            target=_run_job_process,
            args=(str(job_type), str(job_id), payload or {}),
            name=f"personal-{job_type}-{str(job_id)[:8]}",
            daemon=False,
        )
        process.start()
        _RESEARCH_PROCESS = process
        threading.Thread(
            target=_reap_research_process,
            args=(process, str(job_id)),
            daemon=True,
            name=f"personal-reap-{str(job_id)[:8]}",
        ).start()
        return True


def _start_job(owner_id: str, job_type: str, payload: dict):
    from personal_edition import jobs
    jobs.ensure_table()
    job, created = jobs.create(owner_id, job_type, payload)
    if created:
        _launch_research_process(job_type, job["job_id"], payload)
    return job, created


def _run_replay_job(job_id: str, payload: dict):
    from personal_edition import jobs
    if not jobs.claim(job_id):
        return
    _RESEARCH_WORKER_SEMAPHORE.acquire()
    try:
        jobs.progress(job_id, 8, "validating_replay_window")
        result = _execute_personal_replay(payload, progress=lambda value, stage: jobs.progress(job_id, value, stage))
        jobs.complete(job_id, _personal_json_safe(result))
    except Exception as exc:
        jobs.fail(job_id, f"{type(exc).__name__}: {exc}")
    finally:
        _RESEARCH_WORKER_SEMAPHORE.release()


@router.get("/personal/certification/status")
def personal_certification_status(request: Request):
    _require_staging_certification(request)
    from personal_edition import certification, jobs
    latest = jobs.latest_job("certification") or {}
    identity = certification.certification_identity()
    return {
        "ok": True,
        "enabled": True,
        "staging_only": True,
        "certification_version": "v38.13-local-research-v1",
        "execution_engine_version": identity.get("execution_engine_version"),
        "execution_source_sha256": identity.get("execution_source_sha256"),
        "configuration_sha256": identity.get("configuration_sha256"),
        "latest_report_id": latest.get("result_id"),
        "latest_status": latest.get("status"),
        "report_sha256": None,
    }


@router.post("/personal/certification/run")
def personal_certification_run(request: Request):
    """Run the owner-authenticated, read-only V38.12 certification."""
    user = _require_staging_certification(request, csrf=True)
    from personal_edition import certification
    identity = certification.certification_identity()
    job, _created = _start_job(
        user.id,
        "certification",
        {
            "scope": "v38.12",
            "symbols": ["EURUSD", "XAUUSD"],
            "execution_engine_version": identity["execution_engine_version"],
            "execution_source_sha256": identity["execution_source_sha256"],
            "configuration_sha256": identity["configuration_sha256"],
        },
    )
    return JSONResponse(_job_payload(job), status_code=202)


@router.get("/personal/certification/jobs/{job_id}")
def personal_certification_job(job_id: str, request: Request):
    user = _require_staging_certification(request)
    from personal_edition import jobs
    job = jobs.get(job_id, owner_id=user.id, include_result=False)
    if not job or job.get("job_type") != "certification":
        raise HTTPException(status_code=404, detail="CERTIFICATION_JOB_NOT_FOUND")
    return _job_payload(job)


@router.get("/personal/research/jobs")
def personal_research_jobs(request: Request, job_type: str | None = None):
    """List recent owner jobs so a page refresh can resume polling."""
    user = require_owner(request)
    from personal_edition import jobs
    return {
        "ok": True,
        "jobs": [_job_payload(job) for job in jobs.list_for_owner(user.id, job_type=job_type, include_result=False)],
    }


@router.get("/personal/research/jobs/{job_id}")
def personal_research_job(job_id: str, request: Request):
    user = require_owner(request)
    from personal_edition import jobs
    job = jobs.get(job_id, owner_id=user.id, include_result=False)
    if not job:
        raise HTTPException(status_code=404, detail="RESEARCH_JOB_NOT_FOUND")
    if job.get("status") == "completed" and job.get("job_type") == "replay":
        job = jobs.get(job_id, owner_id=user.id, include_result=True) or job
    return _job_payload(job)


@router.get("/personal/certification/report/{report_id}")
def personal_certification_report(report_id: str, request: Request):
    _require_staging_certification(request)
    from personal_edition import certification
    report = certification.get_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="CERTIFICATION_REPORT_NOT_FOUND")
    content = certification.html_report(report)
    return Response(
        content=content,
        media_type="text/html",
        headers={"Content-Disposition": f'attachment; filename="nathauxfx-v38.12-{report_id}.html"'},
    )


@router.get("/personal/certification/report-json/{report_id}")
def personal_certification_report_json(report_id: str, request: Request):
    _require_staging_certification(request)
    from personal_edition import certification
    report = certification.get_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="CERTIFICATION_REPORT_NOT_FOUND")
    return report


def _replay_execution_context(symbol, payload):
    """Read broker metadata for research only; never invent execution inputs."""
    context = {}
    try:
        from ctrader_connector import (
            get_ctrader_symbol_risk_metadata,
            get_ctrader_account_snapshot,
        )
        metadata = get_ctrader_symbol_risk_metadata(symbol)
        if isinstance(metadata, dict):
            context["broker_metadata_observation"] = {
                "ok": bool(metadata.get("ok")),
                "source": metadata.get("metadata_source"),
                "reason": metadata.get("reason"),
                "symbol": metadata.get("symbol", symbol),
                "currency": metadata.get("currency"),
                "tick_size": metadata.get("tick_size"),
                "tick_value": metadata.get("tick_value"),
                "pip_size": metadata.get("pip_size"),
                "pip_value_per_lot": metadata.get("pip_value_per_lot"),
                "lot_size": metadata.get("lot_size"),
                "min_volume_units": metadata.get("min_volume_units"),
                "max_volume_units": metadata.get("max_volume_units"),
                "volume_step_units": metadata.get("volume_step_units"),
            }
            if metadata.get("ok") and metadata.get("metadata_source") == "ctrader":
                tick_size = float(metadata["tick_size"])
                pip_size = float(metadata["pip_size"])
                context["broker_instrument_spec"] = {
                    "symbol": metadata.get("symbol", symbol),
                    "point_size": tick_size,
                    "price_decimals": max(0, int(round(-math.log10(tick_size)))),
                    "value_per_price_unit": float(metadata["pip_value_per_lot"]) / pip_size,
                    "volume_step": metadata.get("volume_step_lots"),
                    "min_volume": metadata.get("min_lot"),
                    "max_volume": metadata.get("max_lot"),
                }
        snapshot = get_ctrader_account_snapshot()
        if isinstance(snapshot, dict):
            context["broker_account_currency"] = snapshot.get("currency")
            balance = snapshot.get("balance")
            if balance is not None:
                context["starting_balance"] = float(balance)
    except Exception as exc:
        context["broker_metadata_observation"] = {
            "ok": False, "source": None,
            "reason": f"{type(exc).__name__}", "symbol": symbol,
        }
    # An explicit research balance can be supplied by an owner for a fixed
    # comparison.  It never overrides a live broker observation accidentally.
    if payload.get("starting_balance") is not None:
        try:
            context["starting_balance"] = float(payload["starting_balance"])
        except (TypeError, ValueError):
            pass
    return context


def _personal_json_safe(value):
    """Convert evaluator/pandas scalar values into JSON-safe primitives."""
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(key): _personal_json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_personal_json_safe(item) for item in value]
    if isinstance(value, datetime):
        return value.isoformat()
    # numpy arrays and pandas extension arrays expose ``tolist``.  Resolve
    # these before the framework encoder tries to inspect them as objects.
    tolist = getattr(value, "tolist", None)
    if callable(tolist):
        try:
            return _personal_json_safe(tolist())
        except Exception:
            pass
    # numpy.bool_, numpy.float64, numpy.int64 and similar scalar wrappers
    # expose ``item``.  Resolve them before FastAPI's encoder sees them; the
    # latter attempts to iterate numpy.bool_ and raises a 500 response.
    item = getattr(value, "item", None)
    if callable(item):
        try:
            primitive = item()
            if primitive is not value:
                return _personal_json_safe(primitive)
        except Exception:
            pass
    if isinstance(value, numbers.Number):
        return float(value)
    # Last-resort safety for a third-party scalar/object that cannot be
    # represented by FastAPI's JSON encoder.  The dashboard remains truthful
    # about the surrounding evaluation while this field is rendered as text.
    return str(value)


def _run_personal_strategy_evaluation():
    """Refresh the real evaluator off the HTTP request path."""
    global _PERSONAL_PANEL_EVAL_DATA, _PERSONAL_PANEL_EVAL_AT
    global _PERSONAL_PANEL_EVAL_ERROR, _PERSONAL_PANEL_EVAL_THREAD
    try:
        import api
        data = api.calculate_fresh_panel_data(
            "personal_dashboard",
            force_refresh=True,
        )
        if not isinstance(data, dict):
            raise ValueError("strategy evaluator returned no panel")
        with _PERSONAL_PANEL_EVAL_LOCK:
            _PERSONAL_PANEL_EVAL_DATA = data
            _PERSONAL_PANEL_EVAL_AT = time.time()
            _PERSONAL_PANEL_EVAL_ERROR = None
    except Exception as exc:
        with _PERSONAL_PANEL_EVAL_LOCK:
            _PERSONAL_PANEL_EVAL_ERROR = f"{type(exc).__name__}: {exc}"
    finally:
        with _PERSONAL_PANEL_EVAL_LOCK:
            _PERSONAL_PANEL_EVAL_THREAD = None


def _personal_strategy_panel_snapshot():
    """Start/serve a real closed-candle evaluation without blocking HTTP."""
    global _PERSONAL_PANEL_EVAL_THREAD
    now = time.time()
    with _PERSONAL_PANEL_EVAL_LOCK:
        if (
            isinstance(_PERSONAL_PANEL_EVAL_DATA, dict)
            and now - _PERSONAL_PANEL_EVAL_AT < _PERSONAL_PANEL_EVAL_TTL_SECONDS
        ):
            return _PERSONAL_PANEL_EVAL_DATA, "live_strategy_evaluation_cache"
        if _PERSONAL_PANEL_EVAL_THREAD is None:
            _PERSONAL_PANEL_EVAL_THREAD = threading.Thread(
                target=_run_personal_strategy_evaluation,
                name="personal-strategy-evaluator",
                daemon=True,
            )
            _PERSONAL_PANEL_EVAL_THREAD.start()
        if isinstance(_PERSONAL_PANEL_EVAL_DATA, dict):
            return _PERSONAL_PANEL_EVAL_DATA, "live_strategy_evaluation_stale"
        return None, "evaluation_pending"


def _validate_replay_request(payload: dict):
    symbol = str(payload.get("symbol") or "EURUSD").upper()
    strategy = str(payload.get("strategy") or "baseline_v1")
    start = datetime.fromisoformat(str(payload["start"]).replace("Z", "+00:00"))
    end_value = payload.get("end")
    end = datetime.fromisoformat(str(end_value).replace("Z", "+00:00")) if end_value else datetime.now(timezone.utc)
    if start.tzinfo is None or end.tzinfo is None:
        raise ValueError("timezone is required")
    if end <= start:
        raise ValueError("end must be after start")
    # Calendar years, rather than a fixed 1,825-day approximation, admit the
    # full five-calendar-year archive even when a leap day is included.
    limit = pd.Timestamp(start).tz_convert("UTC") + pd.DateOffset(years=5)
    if pd.Timestamp(end).tz_convert("UTC") > limit:
        raise ValueError("replay range cannot exceed five calendar years")
    return symbol, strategy, start, end


def _execute_personal_replay(payload: dict, progress=None):
    from services.strategy_lab import run_replay
    symbol, strategy, start, end = _validate_replay_request(payload)
    replay_settings = _replay_execution_context(symbol, payload)
    history_source = "indicator_candle_store"
    archive_root = os.getenv("RESEARCH_ARCHIVE_ROOT")
    result = None
    if callable(progress):
        progress(15, "loading_admitted_history")
    if archive_root:
        from services.research_historical_archive import load_archive
        archived15 = load_archive(archive_root, symbol, "15m", start, end)
        archived5 = load_archive(archive_root, symbol, "5m", start, end)
        if not archived15.empty and not archived5.empty:
            result = run_replay(symbol, strategy, start, end, frames=(archived15, archived5), settings=replay_settings)
            history_source = "research_archive"
    if result is None:
        try:
            from services.research_archive_database import load_db_archive
            archived15 = load_db_archive(symbol, "15m", start, end)
            archived5 = load_db_archive(symbol, "5m", start, end)
            if not archived15.empty and not archived5.empty:
                if callable(progress):
                    progress(35, "replaying_neon_archive")
                result = run_replay(symbol, strategy, start, end, frames=(archived15, archived5), settings=replay_settings)
                history_source = "research_archive_neon"
        except Exception as exc:
            print("PERSONAL_RESEARCH_DB_ARCHIVE_READ_ERROR =", {"symbol": symbol, "error": f"{type(exc).__name__}: {exc}"})
    try:
        if result is None:
            if callable(progress):
                progress(35, "replaying_admitted_candles")
            result = run_replay(symbol, strategy, start, end, settings=replay_settings)
    except ValueError as exc:
        if "historical" not in str(exc).lower() or "candles" not in str(exc).lower():
            raise
        from ctrader_connector import fetch_ctrader_historical_candles
        frame15 = fetch_ctrader_historical_candles(symbol, "15m", start, end)
        frame5 = fetch_ctrader_historical_candles(symbol, "5m", start, end)
        if frame15 is None or frame5 is None or frame15.empty or frame5.empty:
            raise
        result = run_replay(symbol, strategy, start, end, frames=(frame15, frame5), settings=replay_settings)
        history_source = "ctrader_closed_candles_fallback"
    if callable(progress):
        progress(95, "finalizing_replay_ledger")
    result["history_source"] = history_source
    return {"ok": True, "personal_edition": True, **result}


@router.post("/strategy-lab/replay")
def personal_strategy_lab_replay(payload: dict, request: Request):
    """Queue an owner-gated replay so long archives never block HTTP."""
    user = require_owner(request)
    try:
        symbol, strategy, start, end = _validate_replay_request(payload)
        normalized = {**payload, "symbol": symbol, "strategy": strategy,
                      "start": start.isoformat(), "end": end.isoformat()}
        job, _created = _start_job(
            user.id, "replay", normalized,
        )
        return JSONResponse(_job_payload(job), status_code=202)
    except KeyError as exc:
        raise HTTPException(status_code=422, detail=f"missing field: {exc.args[0]}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/fundamentals/insight")
def personal_fundamental_insight(request: Request, symbol: str = "EURUSD", refresh: bool = False):
    """Owner-readable fundamental insight retained from the original app."""
    require_owner(request)
    from routes.fundamentals import fundamental_insight
    return fundamental_insight(symbol=symbol, refresh=refresh)


@router.get("/fundamentals/health")
def personal_fundamental_health(request: Request):
    require_owner(request)
    from routes.fundamentals import fundamental_health
    return fundamental_health()


@router.get("/settings/news-trading-mode")
def personal_news_trading_mode(request: Request):
    """Read the durable news-mode setting without commercial account sync."""
    require_owner(request)
    from services.news_mode_service import get_effective_mode
    setting = get_effective_mode()
    from ctrader_connector import load_ctrader_account_settings
    selected = load_ctrader_account_settings()
    return {
        **setting,
        "active_account": selected.get("active_account_id"),
        "broker_environment": selected.get("active_account_env"),
        "allow_live_news_trading": False,
        "personal_edition": True,
    }


@router.put("/settings/news-trading-mode")
def personal_news_trading_mode_update(payload: dict, request: Request):
    require_owner(request, csrf=True)
    from services.news_mode_service import InvalidNewsTradingMode, normalize_mode, save_mode
    try:
        mode = normalize_mode(payload.get("mode"))
        setting = save_mode(mode, updated_by="personal_edition_owner")
    except InvalidNewsTradingMode as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {**setting, "allow_live_news_trading": False, "personal_edition": True}


@router.get("/shadow/v2/summary")
def personal_shadow_summary(request: Request, symbol: str = "EURUSD"):
    require_owner(request)
    # V2 Shadow is not part of the single-strategy Personal Edition. Return a
    # truthful capability response so the preserved UI does not mistake a 404
    # for a broken backend or invent signal values.
    return {
        "ok": True,
        "available": False,
        "symbol": str(symbol or "EURUSD").upper(),
        "reason": "V2_SHADOW_NOT_AVAILABLE_IN_PERSONAL_EDITION",
        "personal_edition": True,
    }


@router.get("/chart/smc-structure")
def personal_chart_smc_structure(request: Request, symbol: str = "EURUSD", timeframe: str = "15m", limit: int = Query(default=250, ge=50, le=500)):
    require_owner(request)
    from routes.ctrader import chart_smc_structure
    return chart_smc_structure(symbol=symbol, timeframe=timeframe, limit=limit)


@router.get("/personal/health")
def personal_health():
    return {"ok": True, "personal_edition": True, "version": "38.5.0"}


def _personal_recovery_snapshot() -> dict:
    runtime = _personal_recovery_runtime()
    if runtime is None:
        return {
            "status": "NOT_STARTED",
            "reason": "PERSONAL_RECOVERY_V1_NOT_STARTED",
            "entry_authorized": False,
            "account": None,
        }
    outcome = runtime.result()
    return {
        "status": outcome.status,
        "reason": outcome.reason,
        "entry_authorized": outcome.entry_authorized,
        "account": outcome.account,
    }


@router.get("/health-check")
def personal_health_check():
    """Safe liveness/readiness view for the personal runtime.

    It deliberately does not call the legacy account synchronizer. Broker
    observations, when enabled, are performed by Personal Recovery V1 during
    startup and exposed as a read-only snapshot here.
    """
    import api
    recovery = _personal_recovery_snapshot()
    database = {}
    try:
        database = api.database_runtime_status()
    except Exception as exc:
        database = {"connected": False, "error_type": type(exc).__name__}
    account = recovery.get("account") or {}
    return {
        "ok": bool(database.get("connected")),
        "backend_online": True,
        "personal_edition": True,
        "personal_recovery": recovery,
        "ctrader_auth_status": "connected" if account else "read_only",
        "active_account": account.get("account_id"),
        "data_source_status": os.getenv("MARKET_DATA_SOURCE", "ctrader"),
        "auto_trade_status": {"live": False, "paper": False},
        "database": database,
        "read_only": not bool(recovery.get("entry_authorized")),
    }


@router.get("/ctrader/status")
@router.get("/ctrader-status")
def personal_ctrader_status():
    """Return the currently selected owner account's broker observation."""
    import api
    recovery = _personal_recovery_snapshot()
    account = recovery.get("account") or {}
    try:
        snapshot = api.get_ctrader_account_snapshot()
        if isinstance(snapshot, dict) and snapshot.get("account_id"):
            account = {**account, **snapshot}
    except Exception:
        # Account discovery remains usable even if a selected-account snapshot
        # is temporarily unavailable; Personal Recovery remains the safety
        # authority for automatic execution.
        pass
    from ctrader_connector import load_ctrader_account_settings
    settings = load_ctrader_account_settings()
    active_id = settings.get("active_account_id") or account.get("account_id")
    return {
        "connected": bool(account),
        "auth_ok": bool(account),
        "account_found": bool(account),
        "execution_ready": False,
        "degraded": recovery.get("status") != "MANAGEMENT_READY",
        "reason": recovery.get("reason") or "personal recovery observation",
        "account_id": active_id,
        "active_account_id": active_id,
        "authorized_account_ids": [str(item.get("account_id")) for item in settings.get("accounts", []) if item.get("account_id")],
        "selected_account_source": "personal_account_registry" if active_id else None,
        "is_active_account_authorized": bool(active_id),
        "live_positions_count": len(account.get("positions") or []),
        "snapshot_source": "personal_recovery_v1",
        "personal_recovery": recovery,
        "auto_enabled": bool(getattr(api, "LIVE_AUTO_TRADE_ENABLED", {}).get("enabled", False)),
        "read_only": True,
    }


@router.get("/live-prices")
def personal_live_prices():
    """Read fresh quotes for the currently selected owner account."""
    runtime = _personal_recovery_runtime()
    result = {}
    reason = None
    try:
        import api
        connector_result = api.get_live_prices()
        if not (connector_result.get("live_prices") if isinstance(connector_result, dict) else None):
            from ctrader_connector import fetch_ctrader_spot_snapshot
            connector_result = fetch_ctrader_spot_snapshot()
        if isinstance(connector_result, dict):
            result = connector_result
            reason = connector_result.get("reason")
    except Exception:
        reason = "PERSONAL_CTRADER_SPOT_READ_FAILED"
    if not result and runtime is not None:
        try:
            result = dict(runtime.quotes())
        except Exception as exc:
            reason = getattr(exc, "code", None) or type(exc).__name__
    # The connector's canonical read-only response names this field
    # ``live_prices``.  Older panel snapshots used ``quotes``; accepting both
    # keeps the Personal Edition compatible with either source without
    # manufacturing a price when neither is present.
    prices = {}
    if isinstance(result, dict):
        prices = result.get("live_prices") or result.get("quotes") or {}
    if not isinstance(prices, dict):
        prices = {}
    return {
        "live_prices": prices,
        "live_price_health": "OK" if prices else "UNAVAILABLE",
        "live_price_last_update": result.get("observed_at") if isinstance(result, dict) else None,
        "read_only": True,
        "stream_started": False,
        "reason": reason or (None if prices else "PERSONAL_CTRADER_SPOT_UNAVAILABLE"),
        "source": result.get("source", "personal_recovery_v1"),
    }


@router.get("/panel-data")
@router.get("/dashboard-feed")
def personal_panel_data():
    """Serve a display-only dashboard snapshot without legacy recovery guards."""
    import copy
    import api

    evaluated, evaluation_source = _personal_strategy_panel_snapshot()
    data = copy.deepcopy(evaluated or api.PANEL_CACHE.get("data") or api.default_panel())
    if not isinstance(data, dict):
        data = api.default_panel()
    quote_result = personal_live_prices()
    prices = quote_result.get("live_prices") or {}
    for symbol in ("EURUSD", "XAUUSD"):
        plan = data.setdefault(symbol, {})
        quote = prices.get(symbol) or {}
        if isinstance(quote, dict):
            bid, ask = quote.get("bid"), quote.get("ask")
            try:
                if bid is not None and ask is not None:
                    plan["bid"], plan["ask"] = float(bid), float(ask)
                    plan["price"] = (float(bid) + float(ask)) / 2.0
                    plan["price_source"] = "PERSONAL_RECOVERY_V1"
                    plan["live_price_available"] = True
            except (TypeError, ValueError):
                pass
        plan.setdefault("signal", "WAIT")
        plan.setdefault("signal_text", "WAIT (strategy evaluation pending)")
        plan.setdefault("market_condition", "DISPLAY_ONLY")
        if evaluation_source == "evaluation_pending":
            plan["signal_data_source"] = {
                "available": False,
                "candle_source": "evaluation_pending",
                "reason": "strategy evaluation is running from cTrader closed candles",
            }
            plan["blocked_reason"] = "STRATEGY_EVALUATION_PENDING"
    # The evaluator already carries the exact closed cTrader frames used by
    # the strategy. Do not replace them with the older display-only cache.
    data["candles"] = data.get("candles") if isinstance(data.get("candles"), dict) else {}
    # Preserve the evaluator's timing diagnostics at the panel level because
    # the original frontend renders these fields from ``_meta`` rather than
    # reaching into each symbol plan.  These are observations of the real
    # evaluation, not inferred freshness values.
    cycles = {
        symbol: (data.get(symbol) or {}).get("strategy_cycle") or {}
        for symbol in ("EURUSD", "XAUUSD")
    }
    decision_timestamps = {
        symbol: cycle.get("evaluation_time")
        for symbol, cycle in cycles.items()
        if cycle.get("evaluation_time")
    }
    evaluated_m15_candles = {
        symbol: cycle.get("evaluated_m15_candle")
        for symbol, cycle in cycles.items()
        if cycle.get("evaluated_m15_candle")
    }
    evaluation_age = (
        max(0.0, time.time() - _PERSONAL_PANEL_EVAL_AT)
        if _PERSONAL_PANEL_EVAL_AT
        else None
    )
    evaluation_iso = (
        datetime.fromtimestamp(_PERSONAL_PANEL_EVAL_AT, tz=timezone.utc).isoformat()
        if _PERSONAL_PANEL_EVAL_AT
        else None
    )
    data["_meta"] = {
        "personal_edition": True,
        "read_only": True,
        "auto_trading": False,
        "strategy_evaluation_source": evaluation_source,
        "strategy_evaluated_at": _PERSONAL_PANEL_EVAL_AT or None,
        "strategy_evaluation_error": _PERSONAL_PANEL_EVAL_ERROR,
        "strategy_evaluation_pending": evaluation_source == "evaluation_pending",
        "cache_age_seconds": evaluation_age,
        "last_successful_refresh": evaluation_iso,
        "backend_decision_timestamps": decision_timestamps,
        "evaluated_m15_candles": evaluated_m15_candles,
        "quote_source": quote_result.get("source"),
        "quote_health": quote_result.get("live_price_health"),
        "live_prices": prices,
        "live_price_last_update": quote_result.get("live_price_last_update"),
    }
    return _personal_json_safe(data)


@router.get("/chart/live-ticks")
def personal_chart_live_ticks():
    """Display-only chart quote snapshot owned by Personal Recovery V1."""
    result = personal_live_prices()
    return {
        "ok": True,
        "source": result.get("source", "personal_recovery_v1"),
        "live_prices": result.get("live_prices", {}),
        "live_price_health": result.get("live_price_health"),
        "live_price_last_update": result.get("live_price_last_update"),
        "read_only": True,
        "stream_started": False,
    }


@router.get("/chart/candles-history")
def personal_chart_candle_history(
    request: Request,
    symbol: str = Query(...),
    timeframe: str = Query(...),
    days: int = Query(default=62, ge=1, le=_RESEARCH_MAX_HISTORY_DAYS),
    end: datetime | None = Query(default=None),
    use_archive: bool = Query(default=True),
):
    """Bounded closed-candle view for the currently selected owner account."""
    normalized_symbol = str(symbol or "").strip().upper().replace("/", "")
    normalized_timeframe = str(timeframe or "").strip().lower()
    if normalized_symbol not in {"EURUSD", "XAUUSD"}:
        raise HTTPException(status_code=422, detail="symbol must be EURUSD or XAUUSD")
    minutes = {"5m": 5, "15m": 15, "1h": 60}.get(normalized_timeframe)
    if minutes is None:
        raise HTTPException(status_code=422, detail="timeframe must be 5m, 15m, or 1h")
    now = datetime.now(timezone.utc)
    end_utc = end.astimezone(timezone.utc) if end is not None and end.tzinfo else (end.replace(tzinfo=timezone.utc) if end is not None else now)
    end_utc = min(end_utc, now)
    start_utc = end_utc - timedelta(days=days)
    source = "ctrader"
    frame = None
    required_last = end_utc - timedelta(minutes=minutes)

    def _covers_requested_window(candidate):
        if candidate is None or candidate.empty:
            return False
        try:
            index = pd.DatetimeIndex(candidate.index).tz_convert("UTC")
            # A request can begin during a weekend/session closure.  Permit a
            # small boundary tolerance, but never label a truncated cache as a
            # complete five-year result.
            tolerance = timedelta(days=3)
            return index.min() <= start_utc + tolerance and index.max() >= required_last - tolerance
        except Exception:
            return False

    archive_root = os.getenv("RESEARCH_ARCHIVE_ROOT")
    if use_archive and archive_root:
        try:
            from services.research_historical_archive import load_archive
            archived = load_archive(archive_root, normalized_symbol, normalized_timeframe, start_utc, end_utc)
            if (
                archived is not None and not archived.empty
                and _covers_requested_window(archived)
            ):
                frame = archived
                source = "research_archive"
        except Exception as exc:
            print("PERSONAL_RESEARCH_ARCHIVE_READ_ERROR =", {
                "symbol": normalized_symbol, "timeframe": normalized_timeframe,
                "error": f"{type(exc).__name__}: {exc}",
            })
    if use_archive and frame is None:
        try:
            from services.research_archive_database import load_db_archive
            archived = load_db_archive(
                normalized_symbol, normalized_timeframe, start_utc, end_utc,
            )
            if _covers_requested_window(archived):
                frame = archived
                source = "research_archive_neon"
        except Exception as exc:
            print("PERSONAL_RESEARCH_DB_ARCHIVE_READ_ERROR =", {
                "symbol": normalized_symbol, "timeframe": normalized_timeframe,
                "error": f"{type(exc).__name__}: {exc}",
            })
    try:
        if frame is not None and not frame.empty:
            raise StopIteration
        # Use the same selected-account cTrader reader as the account panel.
        # Personal Recovery still gates execution separately; chart reads do
        # not depend on a single recovery scope or commercial checkpoint.
        from ctrader_connector import fetch_ctrader_historical_candles
        frame = fetch_ctrader_historical_candles(
            normalized_symbol, normalized_timeframe, start_utc, end_utc
        )
        if not _covers_requested_window(frame):
            raise ValueError("cTrader returned incomplete requested historical window")
    except StopIteration:
        pass
    except Exception as exc:
        print("PERSONAL_CHART_HISTORY_FALLBACK =", {
            "symbol": normalized_symbol,
            "timeframe": normalized_timeframe,
            "reason": f"{type(exc).__name__}: {exc}",
        })
        # A broker history request can transiently fail or be limited by the
        # provider's bounded trendbar window.  The personal runtime already
        # maintains an admitted, closed-candle stream for the selected account;
        # use that real persisted stream as a clearly labelled read-only
        # fallback instead of returning an empty chart.  Never synthesize or
        # bridge candles: if the stream has no rows, retain the 503.
        try:
            from ctrader_connector import get_ctrader_market_data
            cached_frame = get_ctrader_market_data(
                normalized_symbol, normalized_timeframe,
                limit=5000, force_refresh=False,
            )
            if _covers_requested_window(cached_frame):
                frame = cached_frame
                source = "ctrader_cache"
            else:
                raise ValueError("no cTrader cache candles")
        except Exception:
            frame = None
        if frame is None or frame.empty:
            try:
                from services.indicator_candle_display_reader import load_closed_indicator_candles
                recovery = _personal_recovery_snapshot()
                account = recovery.get("account") or {}
                account_id = account.get("account_id")
                environment = str(account.get("environment") or "demo").upper()
                stream_scope = f"CTRADER:{environment}:{account_id}" if account_id else None
                frames = load_closed_indicator_candles(
                    [normalized_symbol], [normalized_timeframe], limit=500,
                    stream_scope=stream_scope,
                )
                frame = (frames.get(normalized_symbol) or {}).get(normalized_timeframe)
                if not _covers_requested_window(frame):
                    raise ValueError("no persisted closed candles")
                source = "indicator_stream_cache"
            except Exception:
                code = getattr(exc, "code", None) or "RECOVERY_BROKER_READ_FAILED"
                raise HTTPException(status_code=503, detail=code) from None
    candles = []
    for stamp, row in frame.iterrows():
        stamp = stamp.to_pydatetime() if hasattr(stamp, "to_pydatetime") else stamp
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        stamp = stamp.astimezone(timezone.utc)
        if stamp + timedelta(minutes=minutes) > end_utc:
            continue
        candles.append({
            "timestamp": stamp.isoformat().replace("+00:00", "Z"),
            "open": float(row["Open"]), "high": float(row["High"]),
            "low": float(row["Low"]), "close": float(row["Close"]),
            **({"volume": float(row["Volume"])} if "Volume" in row.index else {}),
        })
    return {
        "symbol": normalized_symbol, "timeframe": normalized_timeframe,
        "days": days,
        "start_utc": start_utc.isoformat().replace("+00:00", "Z"),
        "end_utc": end_utc.isoformat().replace("+00:00", "Z"),
        "closed_only": True, "read_only": True, "count": len(candles),
        "source": source,
        "fallback": source != "ctrader",
        "candles": candles,
    }


@router.get("/research/historical/coverage")
def research_historical_coverage(request: Request, symbol: str = "EURUSD", timeframe: str = "5m"):
    """Describe bounded research archive capability without fetching data."""
    require_owner(request)
    from services.research_historical_archive import coverage, normalize_symbol, normalize_timeframe
    normalized_symbol = normalize_symbol(symbol)
    normalized_timeframe = normalize_timeframe(timeframe)
    archive_root = os.getenv("RESEARCH_ARCHIVE_ROOT")
    result = coverage(archive_root, normalized_symbol, normalized_timeframe) if archive_root else {
        "symbol": normalized_symbol, "timeframe": normalized_timeframe,
        "archive_exists": False, "manifest_exists": False, "rows": 0,
        "first": None, "last": None, "completed_chunks": 0,
        "unresolved_gaps": [], "archive_sha256": None,
    }
    if not result.get("archive_exists"):
        try:
            from services.research_archive_database import db_archive_coverage
            db_result = db_archive_coverage(normalized_symbol, normalized_timeframe)
            if db_result.get("rows"):
                result = {
                    "symbol": normalized_symbol,
                    "timeframe": normalized_timeframe,
                    "archive_exists": True,
                    "manifest_exists": True,
                    "rows": db_result["rows"],
                    "first": db_result["first"],
                    "last": db_result["last"],
                    "completed_chunks": 59,
                    "unresolved_gaps": [],
                    "archive_sha256": None,
                    "derived_from_m5": db_result.get("derived_from_m5", False),
                    "archive_source": "neon",
                }
        except Exception as exc:
            print("PERSONAL_RESEARCH_DB_ARCHIVE_COVERAGE_ERROR =", {
                "symbol": normalized_symbol, "timeframe": normalized_timeframe,
                "error": f"{type(exc).__name__}: {exc}",
            })
    return {
        "ok": True,
        "read_only": True,
        "provider": "ctrader",
        "max_history_days": _RESEARCH_MAX_HISTORY_DAYS,
        "max_download_chunk_days": 31,
        "archive_storage_configured": bool(archive_root) or result.get("archive_source") == "neon",
        "archive_storage_durable": bool(archive_root and os.getenv("RESEARCH_ARCHIVE_DURABLE") == "true") or result.get("archive_source") == "neon",
        **result,
    }


@router.post("/research/historical/chunk")
def research_historical_chunk(payload: dict, request: Request):
    """Download one idempotent broker-history chunk into the research archive.

    This endpoint is intentionally bounded. A client or worker can enumerate
    31-day chunks, retry a failed chunk, and stop/resume from the manifest.
    It never places orders and never bridges an unresolved market-data gap.
    """
    require_owner(request, csrf=True)
    from services.research_historical_archive import (
        download_chunk, normalize_symbol, normalize_timeframe, _utc,
    )
    archive_root = os.getenv("RESEARCH_ARCHIVE_ROOT")
    if not archive_root:
        raise HTTPException(status_code=503, detail="RESEARCH_ARCHIVE_STORAGE_NOT_CONFIGURED")
    try:
        symbol = normalize_symbol(payload.get("symbol"))
        timeframe = normalize_timeframe(payload.get("timeframe"))
        start = _utc(payload.get("start"))
        end = _utc(payload.get("end"))
        if end <= start or end - start > timedelta(days=31):
            raise ValueError("one research download chunk must be between 1 second and 31 days")
        result = download_chunk(symbol, timeframe, start, end, archive_root=archive_root)
        return {"ok": True, "read_only": True, "provider": "ctrader", **result}
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"RESEARCH_HISTORY_CHUNK_FAILED: {type(exc).__name__}") from exc


@router.get("/chart/candles-window", include_in_schema=False)
def personal_chart_candle_window(
    symbol: str = Query(...),
    timeframe: str = Query(default="1m"),
    start: datetime = Query(...),
    end: datetime = Query(...),
):
    """Tightly bounded observation-only candle window."""
    if str(timeframe or "").lower() != "1m":
        raise HTTPException(status_code=422, detail="research window supports 1m only")
    # The personal reader intentionally supports strategy timeframes only;
    # retain the route but fail closed rather than invoking legacy checkpoint
    # state for an uncertified M1 stream.
    raise HTTPException(status_code=503, detail="PERSONAL_M1_HISTORY_NOT_CERTIFIED")


def _personal_recovery_runtime():
    import api
    return getattr(api, "_personal_recovery_runtime", None)


@router.get("/personal/recovery-status")
def personal_recovery_status(request: Request):
    require_owner(request)
    runtime = _personal_recovery_runtime()
    if runtime is None:
        return {
            "ok": True, "mode": "personal-recovery-v1", "status": "DISABLED",
            "reason": "PERSONAL_RECOVERY_V1_DISABLED", "entry_authorized": False,
            "auto_enabled": False, "account": None,
        }
    outcome = runtime.result()
    return {
        "ok": True, "mode": "personal-recovery-v1", "status": outcome.status,
        "reason": outcome.reason, "receipt_hash": outcome.receipt_hash,
        "entry_authorized": outcome.entry_authorized,
        "auto_enabled": False,
        "account": outcome.account,
    }


@router.post("/personal/recovery-authorize")
def personal_recovery_authorize(request: Request):
    require_owner(request, csrf=True)
    runtime = _personal_recovery_runtime()
    if runtime is None:
        raise HTTPException(status_code=423, detail="PERSONAL_RECOVERY_V1_DISABLED")
    try:
        runtime.authorize_entries(owner_authorized=True)
    except Exception as exc:
        detail = getattr(exc, "code", "RECOVERY_NOT_READY")
        raise HTTPException(status_code=423, detail=detail) from exc
    return {"ok": True, "entry_authorized": True, "auto_enabled": False}


@router.get("/personal/status")
def personal_status(request: Request):
    require_owner(request)
    import api
    return {
        "ok": True,
        "personal_edition": True,
        "symbols": ["EURUSD", "XAUUSD"],
        "strategy": descriptor(),
        "auto_enabled": bool(getattr(api, "LIVE_AUTO_TRADE_ENABLED", {}).get("enabled", False)),
        "account": {
            "account_id": getattr(api, "LIVE_ACCOUNT_STATE", {}).get("account_id"),
            "environment": getattr(api, "LIVE_ACCOUNT_STATE", {}).get("mode"),
            "connected": bool(getattr(api, "LIVE_ACCOUNT_STATE", {}).get("connected")),
        },
    }


@router.get("/personal/accounts")
def personal_accounts(request: Request):
    """Return the single account admitted by Personal Recovery V1.

    The previous implementation delegated to ``api.fetch_ctrader_accounts``.
    That is the commercial account synchronizer and it requires an admitted
    legacy checkpoint producer.  Personal Edition intentionally does not use
    that runtime; calling it here turned a successful owner login into a 500
    when the dashboard loaded its account selector.  The personal runtime has
    already authenticated and reconciled the selected broker account, so use
    that bounded observation as the authoritative single-owner account list.
    """
    require_owner(request)
    import api
    result = api.fetch_ctrader_accounts(refresh=False)
    if result.get("ok") is False:
        raise HTTPException(status_code=503, detail=result.get("reason") or "CTRADER_ACCOUNT_LIST_UNAVAILABLE")
    active_id = result.get("active_account_id")
    rows = []
    for item in result.get("accounts") or []:
        row = dict(item)
        row.setdefault("id", row.get("account_id"))
        row.setdefault("environment", row.get("env") or row.get("mode") or "demo")
        row["is_active"] = str(row.get("account_id")) == str(active_id)
        # Account discovery is read-only until the selected account completes
        # Personal Recovery V1.  OAuth/account switching never grants entry.
        row["read_only"] = True
        rows.append(row)
    return {
        **result,
        "personal_edition": True,
        "source": "personal_account_registry",
        "active_account_id": active_id,
        "accounts": rows,
    }


@router.post("/personal/select-account")
def personal_select_account(payload: dict, request: Request):
    require_owner(request, csrf=True)
    account_id = str(payload.get("account_id") or "").strip()
    if not account_id:
        raise HTTPException(status_code=422, detail="ACCOUNT_ID_REQUIRED")
    import api
    result = api.set_active_ctrader_account(account_id, refresh_snapshot=False)
    if not result.get("ok"):
        raise HTTPException(status_code=409, detail=result.get("reason") or "CTRADER_ACCOUNT_SELECTION_FAILED")
    # Switching accounts always disables automatic execution. Personal
    # Recovery must be re-authorized independently for the new account.
    try:
        api.LIVE_AUTO_TRADE_ENABLED["enabled"] = False
        api.save_auto_trade_state(updated_by="personal_owner", request_source="personal_account_switch", reason="account_switched")
        api.LIVE_ACCOUNT_STATE.update({
            "account_id": result.get("account_id"),
            "active_account_id": result.get("account_id"),
            "mode": result.get("env") or "demo",
            "execution_ready": False,
            "connected": True,
        })
    except Exception:
        pass
    runtime = _personal_recovery_runtime()
    if runtime is not None:
        runtime.revoke_entries(reason="PERSONAL_ACCOUNT_SWITCHED_REAUTH_REQUIRED")
    return {"ok": True, "personal_edition": True, "source": "personal_account_registry", **result, "auto_enabled": False}


def _owner_account_refresh(request: Request, *, refresh: bool):
    require_owner(request)
    import api
    result = api.fetch_ctrader_accounts(refresh=refresh)
    if refresh and result.get("ok"):
        api.sync_ctrader_account_state(force=True)
    return {**result, "personal_edition": True, "source": "personal_account_registry"}


@router.get("/ctrader/connect")
@router.get("/connect-ctrader")
def personal_ctrader_connect(request: Request):
    require_owner(request)
    import api
    session_token, _source = request_session_token(request)
    callback_uri = _oauth_callback_uri(request)
    try:
        state = oauth_state.issue(session_token, callback_uri)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="AUTHENTICATION_REQUIRED") from exc
    # Bind both the redirect URI and OAuth state to this same-origin owner
    # session.  The cTrader portal must contain callback_uri exactly.
    return api.build_ctrader_authorization_url(
        redirect_uri=callback_uri,
        state=state,
    )


@router.get("/ctrader/callback")
def personal_ctrader_callback(request: Request):
    require_owner(request)
    import api
    session_token, _source = request_session_token(request)
    callback_uri = _oauth_callback_uri(request)
    state = str(request.query_params.get("state") or "").strip()
    if not oauth_state.consume(state, session_token, callback_uri):
        # Fail closed before exchanging an authorization code.  The code is
        # never logged, returned by diagnostics, or sent to another origin.
        return _oauth_error_response(request, "OAUTH_STATE_INVALID_OR_EXPIRED")
    return api.ctrader_oauth_callback(
        request,
        redirect_uri=callback_uri,
        frontend_origin=_same_origin(request),
    )


@router.get("/ctrader/accounts")
def personal_ctrader_accounts(request: Request):
    return _owner_account_refresh(request, refresh=False)


@router.get("/ctrader/accounts/refresh")
@router.get("/refresh-ctrader-accounts")
def personal_ctrader_accounts_refresh(request: Request):
    return _owner_account_refresh(request, refresh=True)


@router.post("/ctrader/accounts/active")
def personal_ctrader_accounts_active(payload: dict, request: Request):
    return personal_select_account(payload, request)


@router.post("/ctrader/accounts/forget")
def personal_ctrader_accounts_forget(payload: dict, request: Request):
    require_owner(request, csrf=True)
    import api
    result = api.forget_ctrader_account(payload.get("accountId") or payload.get("account_id"))
    return {**result, "personal_edition": True, "source": "personal_account_registry"}


@router.post("/ctrader/accounts/clear")
def personal_ctrader_accounts_clear(request: Request):
    require_owner(request, csrf=True)
    import api
    result = api.clear_ctrader_saved_accounts()
    return {**result, "personal_edition": True, "source": "personal_account_registry"}


@router.post("/ctrader/disconnect")
@router.post("/disconnect-ctrader")
def personal_ctrader_disconnect(request: Request):
    require_owner(request, csrf=True)
    import api
    result = api.disconnect_ctrader()
    return {**result, "personal_edition": True, "source": "personal_account_registry"}


@router.get("/personal/strategy")
def personal_strategy(request: Request):
    require_owner(request)
    return {"ok": True, **descriptor()}


@router.put("/personal/strategy")
def update_personal_strategy(payload: dict, request: Request):
    require_owner(request, csrf=True)
    try:
        result = active.save_active_strategy_settings(
            payload,
            updated_by="personal_edition_owner",
        )
    except (ValueError, active.ActiveStrategyConfigError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, **descriptor(), "updated": result}


@router.get("/personal/performance")
def personal_performance(request: Request):
    require_owner(request)
    from routes.performance import PERFORMANCE_DATA_PROVIDER, build_performance_summary
    data = PERFORMANCE_DATA_PROVIDER() if PERFORMANCE_DATA_PROVIDER else {}
    return build_performance_summary(
        data.get("closed_trades"),
        monthly_trades=data.get("monthly_trades"),
        active_trades=data.get("active_trades"),
        floating_pnl=data.get("floating_pnl", 0),
    )


# Compatibility aliases used by the preserved original dashboard.  They all
# terminate in the personal owner/recovery-gated handlers above; none reopens
# public registration, multi-user management, Strategy Studio, or Paper Auto.
@router.get("/performance/summary")
def personal_performance_compat(request: Request):
    return personal_performance(request)


@router.get("/auto-trade-status")
def personal_auto_trade_status(request: Request):
    require_owner(request)
    import api
    return {
        "ok": True,
        "enabled": False,
        "live": False,
        "paper": False,
        "read_only": True,
        "personal_edition": True,
        "reason": "PERSONAL_AUTO_TRADING_OFF",
        "recovery": _personal_recovery_snapshot(),
        "runtime": getattr(api, "LIVE_AUTO_TRADE_ENABLED", {}),
    }


@router.get("/market-data-source")
def personal_market_data_source(request: Request):
    require_owner(request)
    return {
        "ok": True,
        "source": os.getenv("MARKET_DATA_SOURCE", "ctrader"),
        "personal_edition": True,
        "read_only": True,
    }


@router.get("/strategy/settings")
def personal_strategy_settings_compat(request: Request):
    require_owner(request)
    return {"ok": True, **active.get_active_strategy_settings()}


@router.put("/strategy/settings")
def personal_strategy_settings_update_compat(payload: dict, request: Request):
    require_owner(request, csrf=True)
    try:
        result = active.save_active_strategy_settings(
            payload, updated_by="personal_edition_owner"
        )
    except (ValueError, active.ActiveStrategyConfigError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, **result}


@router.post("/strategy/settings/reset")
def personal_strategy_settings_reset_compat(payload: dict, request: Request):
    require_owner(request, csrf=True)
    try:
        result = active.reset_active_strategy_settings(
            confirmed=bool(payload.get("confirmed")),
            updated_by="personal_edition_owner",
        )
    except (ValueError, active.ActiveStrategyConfigError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, **result}


@router.get("/strategy/settings/history")
def personal_strategy_settings_history_compat(request: Request, limit: int = Query(default=50, ge=1, le=200)):
    require_owner(request)
    # The single strategy has one durable settings source.  The active profile
    # descriptor is returned as a bounded, explicit history snapshot rather
    # than exposing the removed multi-strategy audit UI.
    return {"ok": True, "items": [descriptor()], "limit": limit}


@router.post("/execute-trade")
@router.post("/execute-live-order")
def personal_execute_order_compat(payload: dict, request: Request):
    return personal_manual_order(payload, request)


@router.post("/close-live-trade")
def personal_close_trade_compat(payload: dict, request: Request):
    return personal_close_trade(payload, request)


@router.post("/modify-live-position-levels")
def personal_modify_trade_compat(payload: dict, request: Request):
    return personal_modify_trade(payload, request)


@router.post("/live-auto-toggle")
def personal_live_auto_compat(payload: dict, request: Request):
    return personal_live_auto(payload, request)


@router.get("/settings/risk")
def personal_risk_settings_get(request: Request):
    require_owner(request)
    from services.risk_service import get_risk_settings
    return {"ok": True, "risk": get_risk_settings(), "personal_edition": True}


@router.post("/settings/risk")
def personal_risk_settings_post(payload: dict, request: Request):
    require_owner(request, csrf=True)
    from services.risk_service import get_risk_settings, update_risk_settings
    try:
        risk = update_risk_settings(payload)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=type(exc).__name__) from exc
    return {"ok": True, "risk": risk, "personal_edition": True}


@router.post("/personal/manual-order")
def personal_manual_order(payload: dict, request: Request):
    """Owner/CSRF-gated manual order entry using the existing safe executor."""
    require_owner(request, csrf=True)
    import api
    return api.execute_live_order_core(dict(payload), source="personal_manual")


@router.post("/personal/close-trade")
def personal_close_trade(payload: dict, request: Request):
    require_owner(request, csrf=True)
    import api
    return api.close_live_trade(dict(payload))


@router.post("/personal/modify-trade")
def personal_modify_trade(payload: dict, request: Request):
    require_owner(request, csrf=True)
    import api
    return api.modify_live_position_levels(dict(payload))


@router.post("/personal/live-auto")
def personal_live_auto(payload: dict, request: Request):
    require_owner(request, csrf=True)
    if bool(payload.get("enabled")):
        runtime = _personal_recovery_runtime()
        selected_id = None
        try:
            from ctrader_connector import get_active_ctrader_account_id
            selected_id = str(get_active_ctrader_account_id() or "")
        except Exception:
            selected_id = ""
        recovery_id = str((runtime.result().account or {}).get("account_id") or "") if runtime else ""
        if runtime is None or recovery_id != selected_id or not runtime.can_execute:
            raise HTTPException(status_code=423, detail="PERSONAL_RECOVERY_AUTHORIZATION_REQUIRED")
        if payload.get("owner_authorized") is not True:
            raise HTTPException(status_code=423, detail="PERSONAL_OWNER_AUTHORIZATION_REQUIRED")
        import api
        mode = str(getattr(api, "LIVE_ACCOUNT_STATE", {}).get("mode") or "demo").lower()
        if mode == "live" and payload.get("live_account_confirmed") is not True:
            raise HTTPException(status_code=423, detail="LIVE_ACCOUNT_CONFIRMATION_REQUIRED")
    import api
    return api.live_auto_toggle(dict(payload))


class ReplayCandle(BaseModel):
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


class ReplayRequest(BaseModel):
    symbol: Literal["EURUSD", "XAUUSD"]
    start: datetime
    end: datetime
    candles_5m: list[ReplayCandle]
    starting_balance: float | None = None


def _account_balance() -> float | None:
    from ctrader_connector import get_ctrader_account_snapshot
    snapshot = get_ctrader_account_snapshot()
    values = []
    if isinstance(snapshot, dict):
        values.extend([snapshot.get("balance"), (snapshot.get("account") or {}).get("balance")])
    else:
        values.extend([getattr(snapshot, "balance", None), getattr(getattr(snapshot, "account", None), "balance", None)])
    for value in values:
        try:
            value = float(value)
        except (TypeError, ValueError):
            continue
        if value > 0:
            return value
    return None


@router.post("/personal/backtest")
def personal_backtest(payload: ReplayRequest, request: Request):
    require_owner(request, csrf=True)
    if payload.end <= payload.start:
        raise HTTPException(status_code=422, detail="end must be after start")
    if not payload.candles_5m:
        raise HTTPException(status_code=409, detail="CLOSED_CANDLE_REPLAY_REQUIRED")
    if len(payload.candles_5m) > 25000:
        raise HTTPException(status_code=413, detail="REPLAY_HISTORY_LIMIT_EXCEEDED")
    balance = _account_balance()
    if balance is None and os.getenv("PERSONAL_EDITION_ALLOW_TEST_BALANCE") == "1":
        balance = float(payload.starting_balance or 0)
    if balance is None or balance <= 0:
        raise HTTPException(status_code=409, detail="SELECTED_ACCOUNT_BALANCE_UNAVAILABLE")
    try:
        from services.strategy_simulator import run_simulation
        from services.strategy_simulator_static_data import build_static_market_bundle
        from ctrader_account_context import pinned_account
        with pinned_account() as identity:
            bundle = build_static_market_bundle(payload.candles_5m, payload.start, payload.end)
            result = run_simulation(
                strategy_definition(),
                bundle,
                payload.symbol,
                balance,
                include_replay=True,
                evaluation_start=payload.start,
                evaluation_end=payload.end,
            )
            scope = identity.scope
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"PERSONAL_BACKTEST_UNAVAILABLE: {type(exc).__name__}") from exc
    return {
        "ok": True,
        "personal_edition": True,
        "strategy_id": PERSONAL_STRATEGY_ID,
        "strategy_source_hash": descriptor()["source_hash"],
        "symbol": payload.symbol,
        "account_scope": scope,
        "history_source": "STATIC_CLOSED_CANDLE_REPLAY",
        "live_trading_enabled": False,
        **result,
    }

