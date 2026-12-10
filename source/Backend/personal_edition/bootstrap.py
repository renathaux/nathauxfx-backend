"""Assemble the V38 personal runtime without changing the legacy runtime."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from closed_market_bootstrap import create_app as create_legacy_app
from personal_edition.auth import router as personal_auth_router
from personal_edition.routes import router as personal_router


_app: FastAPI | None = None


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
    "/execute-trade", "/close-live-trade", "/modify-live-position-levels",
    "/live-auto-toggle", "/paper-auto-toggle",
    "/auth/login", "/auth/session", "/auth/logout", "/auth/me", "/auth/change-password",
    "/personal/health", "/personal/status", "/personal/strategy",
    "/personal/performance", "/personal/backtest",
}

_PERSONAL_REPLACED_PATHS = {
    "/auth/login", "/auth/session", "/auth/logout", "/auth/me", "/auth/change-password",
}


def _keep_route(route) -> bool:
    path = getattr(route, "path", None)
    return path in _ALLOWED_EXACT


def _home() -> str:
    return """<!doctype html>
<html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>NathauxFX Personal</title>
<style>body{margin:0;background:#f6f8fc;color:#101828;font:16px system-ui,sans-serif}main{max-width:1120px;margin:0 auto;padding:32px 20px}header{display:flex;justify-content:space-between;align-items:center;margin-bottom:28px}.brand{font-weight:800;font-size:26px}.pill{border:1px solid #d0d5dd;border-radius:999px;padding:8px 14px;background:white}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px}.card{background:#fff;border:1px solid #e4e7ec;border-radius:16px;padding:20px;box-shadow:0 4px 20px #1018280a}.muted{color:#667085}.actions{display:flex;gap:10px;flex-wrap:wrap}.button{border:0;border-radius:10px;padding:11px 15px;background:#2563eb;color:#fff;font-weight:700}</style></head>
<body><main><header><div class='brand'>NathauxFX</div><div class='pill'>Personal edition · V38</div></header>
<section class='grid'><article class='card'><h2>Markets</h2><p class='muted'>EURUSD and XAUUSD · closed-candle charts and live prices.</p><div class='actions'><button class='button'>EURUSD</button><button class='button'>XAUUSD</button></div></article>
<article class='card'><h2>One strategy</h2><p class='muted'>Version-controlled execution profile with owner-editable risk parameters.</p><a class='button' href='/personal/strategy'>View strategy</a></article>
<article class='card'><h2>Safety</h2><p class='muted'>LIVE Auto remains controlled by the existing broker and recovery safety gates.</p><a class='button' href='/personal/status'>Open status</a></article></section></main></body></html>"""


def create_app() -> FastAPI:
    global _app
    if _app is not None:
        return _app
    app = create_legacy_app()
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

    app.title = "NathauxFX Personal"
    app.description = "Private single-owner trading and research workspace."
    app.state.personal_edition = True
    app.state.personal_edition_version = "38.0.0"
    _app = app
    return app

