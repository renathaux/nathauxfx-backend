from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

from personal_edition.config import owner_email, owner_role
from personal_edition.auth_store import (
    authenticate,
    change_password,
    clear_session_cookie,
    create_session,
    current_user,
    current_user_with_csrf,
    public_user,
    request_session_token,
    revoke_session,
    session_snapshot,
    set_session_cookie,
)


router = APIRouter(prefix="/auth", tags=["personal-auth"])


class LoginRequest(BaseModel):
    email: str
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


def require_owner(request: Request, *, csrf: bool = False):
    user = current_user_with_csrf(request) if csrf else current_user(request)
    if user.email.casefold() != owner_email() or user.role.casefold() != owner_role():
        raise HTTPException(status_code=403, detail="PERSONAL_OWNER_REQUIRED")
    return user


def _clear(response: Response) -> None:
    clear_session_cookie(response)


@router.post("/login")
def login(payload: LoginRequest, response: Response):
    configured_email = owner_email()
    if str(payload.email or "").strip().lower() != configured_email:
        _clear(response)
        raise HTTPException(status_code=401, detail="INVALID_OWNER_CREDENTIALS")
    try:
        row = authenticate(configured_email, payload.password)
    except RuntimeError as exc:
        _clear(response)
        raise HTTPException(status_code=401, detail="INVALID_OWNER_CREDENTIALS") from exc
    if str(row.get("role") or "").lower() != owner_role():
        _clear(response)
        raise HTTPException(status_code=403, detail="PERSONAL_OWNER_ROLE_REQUIRED")
    token, csrf, expires = create_session(str(row["id"]))
    set_session_cookie(response, token)
    return {
        "ok": True,
        "user": public_user(row),
        "session_token": token,
        "csrf_token": csrf,
        "expires_at": expires,
        "personal_edition": True,
    }


@router.get("/session")
def session(request: Request):
    token, _source = request_session_token(request)
    snapshot = session_snapshot(token)
    if not snapshot:
        return {"ok": True, "authenticated": False, "personal_edition": True}
    user, csrf = snapshot
    authenticated = (
        user.email.casefold() == owner_email()
        and user.role.casefold() == owner_role()
    )
    return {
        "ok": True,
        "authenticated": authenticated,
        "personal_edition": True,
        "user": {"id": user.id, "email": user.email, "role": user.role} if authenticated else None,
        "csrf_token": csrf if authenticated else None,
    }


@router.post("/logout")
def logout(request: Request, response: Response):
    token, _source = request_session_token(request)
    if token:
        revoke_session(token)
    _clear(response)
    return {"ok": True, "authenticated": False, "personal_edition": True}


@router.get("/me")
def me(request: Request):
    user = require_owner(request)
    return {"ok": True, "personal_edition": True, "user": public_user({
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "email_verified": user.email_verified,
        "approval_status": "APPROVED",
    })}


@router.post("/change-password")
def update_password(payload: ChangePasswordRequest, request: Request):
    user = require_owner(request, csrf=True)
    token, _source = request_session_token(request)
    try:
        return change_password(user.id, payload.current_password, payload.new_password, token)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

