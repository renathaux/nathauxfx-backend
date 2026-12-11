"""Minimal owner-auth store used by the personal runtime.

Unlike the legacy auth service this module defines only the two tables needed
for owner sessions. It never creates tables implicitly, so removing legacy
verification/reset tables cannot be undone by an auth request.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import time
import uuid
from dataclasses import dataclass

from fastapi import HTTPException, Request, Response
from sqlalchemy import Boolean, Column, Float, MetaData, String, Table, Text, select, update

from db import engine as default_engine


SESSION_COOKIE = "flowsignal_session"
SESSION_SECONDS = int(os.getenv("FLOWSIGNAL_SESSION_SECONDS", str(60 * 60 * 24 * 7)))
PBKDF2_ITERATIONS = max(600_000, int(os.getenv("FLOWSIGNAL_PBKDF2_ITERATIONS", "600000")))
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

metadata = MetaData()
users = Table(
    "flowsignal_users", metadata,
    Column("id", String(36), primary_key=True),
    Column("email", String(320), nullable=False, unique=True),
    Column("full_name", String(160), nullable=False),
    Column("password_hash", Text, nullable=False),
    Column("role", String(16), nullable=False),
    Column("is_active", Boolean, nullable=False),
    Column("email_verified", Boolean, nullable=False),
    Column("approval_status", String(24), nullable=False),
    Column("last_login_at", Float),
    Column("updated_at", Float, nullable=False),
)
sessions = Table(
    "flowsignal_sessions", metadata,
    Column("token_hash", String(64), primary_key=True),
    Column("user_id", String(36), nullable=False, index=True),
    Column("csrf_token", String(64), nullable=False),
    Column("created_at", Float, nullable=False),
    Column("expires_at", Float, nullable=False, index=True),
    Column("last_seen_at", Float, nullable=False),
    Column("revoked_at", Float),
)


@dataclass(frozen=True)
class CurrentUser:
    id: str
    email: str
    role: str
    email_verified: bool
    full_name: str = ""


def _engine(engine=None):
    return engine or default_engine


def normalize_email(value: str) -> str:
    email = str(value or "").strip().lower()
    if not EMAIL_RE.fullmatch(email):
        raise RuntimeError("INVALID_EMAIL")
    return email


def _hash_password(password: str, *, iterations: int = PBKDF2_ITERATIONS) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", str(password).encode(), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def _verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, rounds, salt_hex, digest_hex = str(encoded).split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.pbkdf2_hmac("sha256", str(password).encode(), salt, int(rounds))
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def _token_hash(token: str) -> str:
    return hashlib.sha256(str(token).encode()).hexdigest()


def public_user(row: dict) -> dict:
    return {"id": row["id"], "email": row["email"], "full_name": row.get("full_name") or row["email"], "role": row["role"], "email_verified": bool(row.get("email_verified")), "approval_status": str(row.get("approval_status") or "APPROVED")}


def authenticate(email: str, password: str, *, engine=None) -> dict:
    chosen = _engine(engine)
    normalized = normalize_email(email)
    with chosen.begin() as connection:
        row = connection.execute(select(users).where(users.c.email == normalized)).mappings().first()
        if not row or not row["is_active"] or not _verify_password(password, row["password_hash"]):
            raise RuntimeError("INVALID_EMAIL_OR_PASSWORD")
        connection.execute(update(users).where(users.c.id == row["id"]).values(last_login_at=time.time(), updated_at=time.time()))
    return dict(row)


def create_session(user_id: str, *, engine=None):
    chosen = _engine(engine)
    now = time.time(); token = secrets.token_urlsafe(48); csrf = secrets.token_urlsafe(32); expires = now + SESSION_SECONDS
    with chosen.begin() as connection:
        connection.execute(sessions.insert().values(token_hash=_token_hash(token), user_id=str(user_id), csrf_token=csrf, created_at=now, expires_at=expires, last_seen_at=now))
    return token, csrf, expires


def request_session_token(request: Request) -> tuple[str, str]:
    token = str(request.cookies.get(SESSION_COOKIE) or "").strip()
    if token:
        return token, "cookie"
    raw = str(request.headers.get("authorization") or "")
    if raw.lower().startswith("bearer "):
        return raw.split(" ", 1)[1].strip(), "bearer"
    return "", "none"


def session_snapshot(token: str, *, engine=None):
    if not token:
        return None
    chosen = _engine(engine); now = time.time()
    with chosen.begin() as connection:
        row = connection.execute(select(sessions, users).join(users, users.c.id == sessions.c.user_id).where(sessions.c.token_hash == _token_hash(token), sessions.c.revoked_at.is_(None), sessions.c.expires_at > now)).mappings().first()
        if not row:
            return None
        connection.execute(update(sessions).where(sessions.c.token_hash == _token_hash(token)).values(last_seen_at=now))
    return CurrentUser(id=str(row["id"]), email=str(row["email"]), role=str(row["role"]), email_verified=bool(row["email_verified"]), full_name=str(row.get("full_name") or "")), str(row["csrf_token"])


def current_user(request: Request):
    token, _ = request_session_token(request); snapshot = session_snapshot(token)
    if not snapshot:
        raise HTTPException(status_code=401, detail="AUTHENTICATION_REQUIRED")
    return snapshot[0]


def current_user_with_csrf(request: Request):
    token, _ = request_session_token(request); snapshot = session_snapshot(token)
    if not snapshot:
        raise HTTPException(status_code=401, detail="AUTHENTICATION_REQUIRED")
    # ``user-auth.js`` and the shared FlowSignal API client use the canonical
    # X-FlowSignal-CSRF header.  Keep the older aliases for compatibility, but
    # do not weaken the comparison or accept a token from the request body.
    supplied = str(
        request.headers.get("x-flowsignal-csrf")
        or request.headers.get("x-csrf-token")
        or request.headers.get("x-csrf")
        or ""
    )
    if not supplied or not hmac.compare_digest(supplied, snapshot[1]):
        raise HTTPException(status_code=403, detail="CSRF_REQUIRED")
    return snapshot[0]


def revoke_session(token: str, *, engine=None):
    if not token:
        return
    with _engine(engine).begin() as connection:
        connection.execute(update(sessions).where(sessions.c.token_hash == _token_hash(token)).values(revoked_at=time.time()))


def set_session_cookie(response: Response, token: str):
    response.set_cookie(SESSION_COOKIE, token, max_age=SESSION_SECONDS, httponly=True, secure=True, samesite="lax", path="/")


def clear_session_cookie(response: Response):
    response.delete_cookie(SESSION_COOKIE, path="/", secure=True, samesite="lax")


def change_password(user_id: str, current_password: str, new_password: str, token: str, *, engine=None):
    if len(str(new_password or "")) < 10:
        raise RuntimeError("PASSWORD_LENGTH_INVALID")
    chosen = _engine(engine); now = time.time()
    with chosen.begin() as connection:
        row = connection.execute(select(users).where(users.c.id == str(user_id))).mappings().first()
        if not row or not _verify_password(current_password, row["password_hash"]):
            raise RuntimeError("CURRENT_PASSWORD_INVALID")
        connection.execute(update(users).where(users.c.id == str(user_id)).values(password_hash=_hash_password(new_password), updated_at=now))
        connection.execute(update(sessions).where(sessions.c.user_id == str(user_id), sessions.c.token_hash != _token_hash(token), sessions.c.revoked_at.is_(None)).values(revoked_at=now))
    return {"ok": True, "password_changed": True}
