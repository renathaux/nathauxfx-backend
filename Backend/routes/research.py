"""Authenticated admin-only historical research. No candle/account DB reads here."""
from __future__ import annotations

import json
import threading
from fastapi import APIRouter, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from routes.strategy_studio import _actor
from services import research_runner

router = APIRouter(prefix='/research', tags=['historical-research'])
_HTTP_SLOT = threading.Lock()


def _admin(request):
    # Existing owner Bearer or customer session/CSRF rules; never invent auth.
    actor = _actor(request, mutation=True)
    role = actor.get('role') if isinstance(actor, dict) else getattr(actor, 'role', None)
    if str(role or '').lower() != 'admin':
        raise HTTPException(status_code=403, detail='ADMIN_REQUIRED')


def _invalid_constant(_):
    raise ValueError('nonfinite JSON')


@router.post('/run')
async def research_run(request: Request):
    _admin(request)
    # Bound admitted body/JSON memory too, not only child concurrency.
    if not _HTTP_SLOT.acquire(blocking=False):
        raise HTTPException(status_code=409, detail='RESEARCH_BUSY')
    try:
        return await _run_admitted(request)
    finally:
        _HTTP_SLOT.release()


async def _run_admitted(request):
    length = request.headers.get('content-length')
    if length:
        try:
            too_large = int(length) > research_runner.MAX_REQUEST_BYTES
        except ValueError:
            raise HTTPException(status_code=400, detail='RESEARCH_CONTENT_LENGTH_INVALID')
        if too_large:
            raise HTTPException(status_code=413, detail='RESEARCH_REQUEST_TOO_LARGE')
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > research_runner.MAX_REQUEST_BYTES:
            raise HTTPException(status_code=413, detail='RESEARCH_REQUEST_TOO_LARGE')
        body.extend(chunk)
    try:
        payload = json.loads(body, parse_constant=_invalid_constant)
    except (ValueError, UnicodeDecodeError, RecursionError):
        raise HTTPException(status_code=422, detail='RESEARCH_REQUEST_INVALID')
    del body
    try:
        # Keep health/auth endpoints responsive while one bounded child runs.
        return await run_in_threadpool(research_runner.run_research, payload)
    except research_runner.ResearchRunnerError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.code) from exc
