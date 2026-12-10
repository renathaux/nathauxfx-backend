"""Assemble the V38 personal runtime without changing the legacy runtime."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

from closed_market_bootstrap import create_app as create_legacy_app
from personal_edition.auth import router as personal_auth_router
from personal_edition.routes import router as personal_router


_app: FastAPI | None = None
_STATIC_DIR = Path(__file__).resolve().parent / "static"


_ALLOWED_EXACT = {
    "/", "/docs", "/docs/oauth2-redirect", "/openapi.json", "/redoc",
    "/health-check", "/database-status", "/system-status",
    "/ctrader/status", "/ctrader-status", "/health/ctrader",
    "/ctrader/connect", "/ctrader/callback", "/ctrader/accounts",
    "/ctrader/accounts/refresh", "/ctrader/accounts/active",
    "/ctrader/disconnect", "/connect-ctrader", "/refresh-ctrader-accounts",
    "/set-active-ctrader-account", "/disconnect-ctrader",
    "/panel-data", "/dashboard-feed", "/chart/live-ticks",
    "/chart/candles-history", "/chart/candles-window",
    "/live-prices", "/auto-trade-status", "/settings/auto-trade-state",
    "/auth/login", "/auth/session", "/auth/logout", "/auth/me", "/auth/change-password",
    "/personal/health", "/personal/status", "/personal/strategy",
    "/personal/recovery-status", "/personal/recovery-authorize",
    "/personal/performance", "/personal/backtest",
    "/personal/manual-order", "/personal/close-trade", "/personal/modify-trade",
    "/personal/paper-auto", "/personal/live-auto",
    "/personal-assets/{asset_name}",
}

_PERSONAL_REPLACED_PATHS = {
    "/",
    "/auth/login", "/auth/session", "/auth/logout", "/auth/me", "/auth/change-password",
}


def _keep_route(route) -> bool:
    path = getattr(route, "path", None)
    if path in _ALLOWED_EXACT:
        return True
    # FastAPI 0.166+ stores included routers as lazy wrapper objects rather
    # than expanding each operation into ``app.routes`` immediately.  Keep
    # only the two explicitly-owned personal routers; legacy lazy routers are
    # discarded just like legacy concrete routes.
    original_router = getattr(route, "original_router", None)
    return original_router is personal_auth_router or original_router is personal_router


def _home() -> str:
    return (_STATIC_DIR / "index.html").read_text(encoding="utf-8")


def create_app() -> FastAPI:
    global _app
    if _app is not None:
        return _app
    app = create_legacy_app()
    # The personal composition never runs the commercial cutover startup.
    # The legacy source remains available for rollback, while this runtime
    # installs personal-recovery-v1 only when explicitly enabled for staging.
    app.router.on_startup = [
        handler for handler in app.router.on_startup
        if not getattr(handler, "_recovery_startup", False)
    ]
    import closed_market_bootstrap as _closed_market_bootstrap
    from personal_edition.recovery_v1 import install as install_personal_recovery
    api_module = getattr(_closed_market_bootstrap, "api", None)
    if api_module is not None:
        install_personal_recovery(app, api_module)
    # Remove the legacy multi-user auth handlers before installing the owner-
    # only handlers.  Keeping both would make route order decide which login
    # policy wins, which is unsafe and difficult to audit.
    app.routes[:] = [
        route for route in app.routes
        if getattr(route, "path", None) not in _PERSONAL_REPLACED_PATHS
    ]
    app.include_router(personal_auth_router)
    app.include_router(personal_router)
    app.routes[:] = [route for route in app.routes if _keep_route(route)]

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def personal_home():
        return _home()

    @app.get("/personal-assets/{asset_name}", include_in_schema=False)
    def personal_asset(asset_name: str):
        if asset_name not in {"style.css", "app.js"}:
            raise HTTPException(status_code=404, detail="PERSONAL_ASSET_NOT_FOUND")
        path = _STATIC_DIR / asset_name
        if not path.is_file():
            raise HTTPException(status_code=404, detail="PERSONAL_ASSET_NOT_FOUND")
        return FileResponse(path)

    app.title = "NathauxFX Personal"
    app.description = "Private single-owner trading and research workspace."
    app.state.personal_edition = True
    app.state.personal_edition_version = "38.2.0"
    _app = app
    return app

