"""Short-lived, owner-bound cTrader OAuth state for Personal Edition.

The state is intentionally process-local.  A restart invalidates outstanding
authorizations rather than accepting a callback that cannot be tied to the
current authenticated owner session.  The authorization code is never stored
or logged here.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time


_TTL_SECONDS = 10 * 60
_LOCK = threading.Lock()
_PENDING: dict[str, tuple[str, str, float]] = {}


def _digest(value: str) -> str:
    return hashlib.sha256(str(value or "").encode("utf-8")).hexdigest()


def issue(session_token: str, redirect_uri: str, *, now: float | None = None) -> str:
    """Issue a state value bound to the current owner session and callback."""
    if not str(session_token or "").strip() or not str(redirect_uri or "").strip():
        raise ValueError("OAuth state requires an authenticated session and redirect URI")
    current = float(time.time() if now is None else now)
    state = secrets.token_urlsafe(32)
    with _LOCK:
        # Keep the bounded store small even if a browser starts several flows.
        for key, (_session_hash, _redirect_hash, expires_at) in list(_PENDING.items()):
            if expires_at <= current:
                _PENDING.pop(key, None)
        _PENDING[_digest(state)] = (_digest(session_token), _digest(redirect_uri), current + _TTL_SECONDS)
    return state


def consume(state: str, session_token: str, redirect_uri: str, *, now: float | None = None) -> bool:
    """Consume a state exactly once and require owner-session/origin binding."""
    if not str(state or "").strip() or not str(session_token or "").strip() or not str(redirect_uri or "").strip():
        return False
    current = float(time.time() if now is None else now)
    key = _digest(state)
    with _LOCK:
        record = _PENDING.pop(key, None)
    if not record:
        return False
    session_hash, redirect_hash, expires_at = record
    return (
        expires_at > current
        and hmac.compare_digest(session_hash, _digest(session_token))
        and hmac.compare_digest(redirect_hash, _digest(redirect_uri))
    )


def clear() -> None:
    with _LOCK:
        _PENDING.clear()

