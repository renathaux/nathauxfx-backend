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
_ORIGINAL_STATIC_DIR = _STATIC_DIR / "original"
_PERSONAL_LOGIN = _STATIC_DIR / "personal-login.html"


_ALLOWED_EXACT = {
    "/", "/docs", "/docs/oauth2-redirect", "/openapi.json", "/redoc",
    "/health-check", "/database-status", "/system-status",
    "/ctrader/status", "/ctrader-status", "/health/ctrader",
    "/ctrader/connect", "/ctrader/callback", "/ctrader/accounts",
    "/ctrader/accounts/refresh",
    "/ctrader/disconnect", "/connect-ctrader", "/refresh-ctrader-accounts",
    "/disconnect-ctrader",
    "/ctrader/accounts/active", "/ctrader/accounts/forget", "/ctrader/accounts/clear",
    "/panel-data", "/dashboard-feed", "/chart/live-ticks",
    "/chart/candles-history", "/chart/candles-window",
    "/live-prices", "/auto-trade-status", "/settings/auto-trade-state",
    "/auth/login", "/auth/session", "/auth/logout", "/auth/me", "/auth/change-password",
    "/personal/health", "/personal/status", "/personal/accounts", "/personal/select-account", "/personal/strategy",
    "/personal/recovery-status", "/personal/recovery-authorize",
    "/personal/performance", "/personal/backtest",
    "/personal/certification/status", "/personal/certification/run",
    "/personal/certification/jobs/{job_id}", "/personal/research/jobs/{job_id}",
    "/personal/certification/report/{report_id}", "/personal/certification/report-json/{report_id}",
    "/strategy-lab/replay",
    "/personal/manual-order", "/personal/close-trade", "/personal/modify-trade",
    "/personal/live-auto",
    "/personal-assets/{asset_name}",
}

_PERSONAL_REPLACED_PATHS = {
    "/",
    "/auth/login", "/auth/session", "/auth/logout", "/auth/me", "/auth/change-password",
    # These legacy handlers invoke the commercial recovery context directly.
    # The personal runtime owns read-only diagnostics for these paths so a
    # missing legacy capability cannot turn the dashboard into a 500.
    "/health-check", "/ctrader/status", "/ctrader-status", "/live-prices",
    "/auto-trade-status",
    "/panel-data", "/dashboard-feed",
    # Account-management handlers are reinstalled owner-gated below so they
    # can use the personal registry instead of commercial recovery state.
    "/ctrader/connect", "/ctrader/callback", "/ctrader/accounts",
    "/ctrader/accounts/refresh", "/ctrader/disconnect",
    "/ctrader/accounts/active", "/ctrader/accounts/forget", "/ctrader/accounts/clear",
    "/connect-ctrader", "/refresh-ctrader-accounts", "/disconnect-ctrader",
    "/strategy-lab/replay",
}


def _remove_legacy_recovery_middleware(app: FastAPI) -> None:
    """Keep the personal composition independent of legacy ASGI recovery.

    ``closed_market_bootstrap`` installs ``RecoveryContextMiddleware`` before
    the personal startup hook is added.  Removing its startup callback alone
    is insufficient: Starlette would still execute the middleware on every
    request and attempt to resolve a commercial recovery token.  Personal
    recovery performs its own bounded, read-only broker reconciliation and
    all execution routes remain owner/recovery gated in ``personal_edition``.
    """
    kept = []
    for middleware in getattr(app, "user_middleware", []):
        cls = getattr(middleware, "cls", None)
        name = getattr(cls, "__name__", "")
        module = getattr(cls, "__module__", "")
        if name == "RecoveryContextMiddleware" and module == "startup_recovery.asgi":
            continue
        kept.append(middleware)
    app.user_middleware[:] = kept
    # Starlette builds this lazily, but clear it defensively for test hosts or
    # embedders that may have already materialized the stack.
    if getattr(app, "middleware_stack", None) is not None:
        app.middleware_stack = None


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


def _resume_research_jobs() -> None:
    """Resume bounded research work left queued by a Render restart."""
    try:
        from personal_edition import jobs, routes
        jobs.ensure_table()
        for job in jobs.resume_candidates():
            target = {
                "certification": lambda job_id, _payload: routes._run_certification_job(job_id),
                "replay": routes._run_replay_job,
            }.get(job.get("job_type"))
            if target is None:
                jobs.fail(job["job_id"], "UNKNOWN_RESEARCH_JOB_TYPE")
                continue
            import threading
            threading.Thread(
                target=target, args=(job["job_id"], job.get("payload") or {}),
                daemon=True, name=f"personal-resume-{job['job_id'][:8]}",
            ).start()
    except Exception as exc:
        # A missing migration must not make the owner dashboard unavailable;
        # startup_recovery will apply it before the next process restart.
        print("PERSONAL_RESEARCH_JOB_RESUME_SKIPPED =", type(exc).__name__)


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
    _remove_legacy_recovery_middleware(app)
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
        # Keep the original NathauxFX dark landing page and responsive shell.
        # The personal owner login is the only access path; startup.js rewires
        # the former Get Started/signup actions to the owner login screen.
        original = _ORIGINAL_STATIC_DIR / "index.html"
        if original.is_file():
            return HTMLResponse(original.read_text(encoding="utf-8"))
        return _home()

    @app.get("/account.html", response_class=HTMLResponse, include_in_schema=False)
    @app.get("/owner.html", response_class=HTMLResponse, include_in_schema=False)
    def personal_login_page():
        if _PERSONAL_LOGIN.is_file():
            return HTMLResponse(_PERSONAL_LOGIN.read_text(encoding="utf-8"))
        return HTMLResponse(_home())

    @app.get("/app", response_class=HTMLResponse, include_in_schema=False)
    @app.get("/app.html", response_class=HTMLResponse, include_in_schema=False)
    def original_dashboard():
        path = _ORIGINAL_STATIC_DIR / "app.html"
        if not path.is_file():
            raise HTTPException(status_code=404, detail="PERSONAL_DASHBOARD_NOT_FOUND")
        return HTMLResponse(path.read_text(encoding="utf-8"))

    @app.get("/personal-assets/{asset_name}", include_in_schema=False)
    def personal_asset(asset_name: str):
        if asset_name not in {"style.css", "app.js"}:
            raise HTTPException(status_code=404, detail="PERSONAL_ASSET_NOT_FOUND")
        path = _STATIC_DIR / asset_name
        if not path.is_file():
            raise HTTPException(status_code=404, detail="PERSONAL_ASSET_NOT_FOUND")
        return FileResponse(path)

    @app.get("/{asset_path:path}", include_in_schema=False)
    def original_frontend_asset(asset_path: str):
        """Serve committed original frontend assets without exposing paths.

        API routes are registered before this catch-all.  Only files inside the
        archived frontend tree are eligible, and path traversal is rejected.
        """
        relative = str(asset_path or "").lstrip("/")
        candidate = (_ORIGINAL_STATIC_DIR / relative).resolve()
        try:
            candidate.relative_to(_ORIGINAL_STATIC_DIR.resolve())
        except ValueError:
            raise HTTPException(status_code=404, detail="PERSONAL_ASSET_NOT_FOUND") from None
        if not candidate.is_file():
            raise HTTPException(status_code=404, detail="PERSONAL_ASSET_NOT_FOUND")
        return FileResponse(candidate)

    app.title = "NathauxFX Personal"
    app.description = "Private single-owner trading and research workspace."
    app.state.personal_edition = True
    app.state.personal_edition_version = "38.5.0"
    app.state.personal_recovery_v1_registered = bool(
        api_module is not None
        and getattr(api_module, "_PERSONAL_RECOVERY_V1_INSTALLED", False)
    )
    # FastAPI's lifespan compatibility layer in the pinned runtime exposes
    # startup handlers through the router rather than ``add_event_handler``.
    app.router.on_startup.append(_resume_research_jobs)
    _app = app
    return app

