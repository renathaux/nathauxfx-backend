"""Sealed research-only entrypoint. Never runs the legacy application's lifespan.

The legacy application is used solely for its existing authenticated research
and owner-session transport. Its startup/recovery/trading routes are unreachable.
There is deliberately no environment-selectable fallback to execution mode.
"""
from contextlib import asynccontextmanager
import os
from fastapi import FastAPI, Request
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse

MODE = 'research-only'
PASSTHROUGH = frozenset({('POST','/login'),('GET','/owner/session'),('POST','/owner/logout'),('POST','/research/run'),('GET','/admin/runtime-identity')})

class ResearchBoundary:
    def __init__(self, app): self.app=app
    async def __call__(self, scope, receive, send):
        if scope['type']=='websocket':
            return await send({'type':'websocket.close','code':1008})
        if scope['type']!='http':
            raise RuntimeError('Legacy lifespan is forbidden in research-only mode')
        if (scope['method'],scope['path']) not in PASSTHROUGH:
            return await JSONResponse({'detail':'RESEARCH_ONLY_EXECUTION_DISABLED','operating_mode':MODE},status_code=423)(scope,receive,send)
        return await self.app(scope,receive,send)

def create_app():
    if os.environ.get('NATHAUXFX_OPERATING_MODE') != MODE:
        raise RuntimeError('Explicit research-only operating mode required')
    from live_integrity.build_identity import capture
    # Verification precedes application assembly and all request handling.
    build = capture()
    import closed_market_bootstrap
    legacy = closed_market_bootstrap.create_app()
    @asynccontextmanager
    async def lifespan(app):
        # Repeat at each startup/restart; failure prevents serving. Never forward
        # lifespan to legacy, restore preferences, acquire, reconcile or dispatch.
        app.state.build = capture()
        app.state.operating_mode=MODE
        yield
    app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
    app.state.build=build
    app.add_middleware(CORSMiddleware,allow_origins=['https://www.nathauxfx.com','https://nathauxfx.com'],allow_credentials=True,allow_methods=['GET','POST','OPTIONS'],allow_headers=['Authorization','Content-Type','X-FlowSignal-CSRF'])
    @app.middleware('http')
    async def mode_header(request,call_next):
        response=await call_next(request)
        response.headers['X-NathauxFX-Operating-Mode']=MODE
        response.headers['Cache-Control']='no-store'
        return response
    @app.get('/health')
    @app.get('/health-check')
    def health():
        return {'ok':True,'operating_mode':MODE,'build':app.state.build,'trading_recovery_started':False,'order_execution_available':False,'persisted_trading_preferences_restored':False,'live_quotes_available':False}
    @app.get('/health/db')
    def database_health():
        # Existing database connection, read-only transaction, one bounded probe.
        from db import engine
        from live_integrity.read_store import read_only
        from sqlalchemy import text
        try:
            with read_only(engine)as connection:connection.execute(text('SELECT 1')).scalar_one()
            return {'ok':True,'connected':True,'read_only':True,'operating_mode':MODE}
        except Exception:
            return JSONResponse({'ok':False,'connected':False,'operating_mode':MODE},status_code=503)
    from services.research_chart_reader import router, manifest
    manifest() # Verify sealed data once before concurrent serving
    app.include_router(router)
    # Mount does not propagate ASGI lifespan. Boundary also rejects lifespan if
    # invoked directly, and denies all paths outside this exact method/path set.
    app.mount('/',ResearchBoundary(legacy))
    return app
