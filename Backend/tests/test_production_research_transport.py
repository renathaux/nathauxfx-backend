import sys
from types import SimpleNamespace
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from services import customer_forex_guard as guard
from services.strategy_studio_owner import canonical_strategy_owner
from services.chart_transport_errors import install

@pytest.fixture
def identity(monkeypatch):
    actor={'role':'admin','email':'verified-owner@example.test','auth_method':'persistent_owner_session'}
    monkeypatch.setitem(sys.modules,'owner_identity',SimpleNamespace(legacy_owner_actor=lambda:dict(actor),canonical_strategy_owner=canonical_strategy_owner))
    return actor

def test_durable_restore_reaches_actual_research_auth_resolver(monkeypatch,identity):
    sessions={}
    monkeypatch.setattr(guard,'_persisted_owner_session_valid',lambda token:token=='synthetic-valid')
    assert guard.validate_owner_session('synthetic-valid',sessions)
    assert sessions['synthetic-valid']==identity
    monkeypatch.setitem(sys.modules,'api',SimpleNamespace(resolve_owner_session=lambda token:sessions.get(token)))
    from routes import research
    monkeypatch.setattr(research.research_runner,'run_research',lambda q:{'result':{'verified':True}})
    app=FastAPI();app.include_router(research.router)
    r=TestClient(app).post('/research/run',json={},headers={'Authorization':'Bearer synthetic-valid'})
    assert r.status_code==200,r.text
    assert r.json()['result']['verified']

def test_placeholder_requires_durable_revalidation(monkeypatch,identity):
    sessions={'old':{'role':'admin','email':'persisted-owner-session'}}
    monkeypatch.setattr(guard,'_persisted_owner_session_valid',lambda token:False)
    monkeypatch.setattr(guard,'_persist_owner_session',lambda token:pytest.fail('must not extend unverified placeholder'))
    assert not guard.validate_owner_session('old',sessions)
    monkeypatch.setattr(guard,'_persisted_owner_session_valid',lambda token:True)
    assert guard.validate_owner_session('old',sessions)
    assert sessions['old']==identity

def test_invalid_server_identity_fails_closed(monkeypatch):
    sessions={};monkeypatch.setattr(guard,'_persisted_owner_session_valid',lambda token:True)
    monkeypatch.setitem(sys.modules,'owner_identity',SimpleNamespace(legacy_owner_actor=lambda:{'role':'admin','email':'invalid'},canonical_strategy_owner=canonical_strategy_owner))
    with pytest.raises(HTTPException):guard.validate_owner_session('synthetic',sessions)
    assert not sessions

def test_expired_revoked_unknown_never_get_identity(monkeypatch,identity):
    monkeypatch.setattr(guard,'_persisted_owner_session_valid',lambda token:False)
    for token in ['','expired','revoked','unknown']:
        sessions={};assert not guard.validate_owner_session(token,sessions);assert not sessions

def test_research_nonadmin_still_denied(monkeypatch):
    from routes import research
    monkeypatch.setattr(research,'_actor',lambda *a,**k:{'role':'user','id':'test-user'})
    monkeypatch.setattr(research.research_runner,'run_research',lambda q:pytest.fail('must not spawn'))
    app=FastAPI();app.include_router(research.router)
    assert TestClient(app).post('/research/run',json={}).status_code==403

class SyntheticRecoveryError(RuntimeError):
    def __init__(self,code):self.code=code

@pytest.mark.parametrize('path,code',[('/chart/live-ticks','RECOVERY_TOKEN_MISSING'),('/chart/smc-structure','CHECKPOINT_PRODUCER_NOT_ADMITTED')])
def test_chart_denial_503_explicit_cors_no_fake_data(monkeypatch,path,code):
    monkeypatch.setitem(sys.modules,'startup_recovery.types',SimpleNamespace(RecoveryError=SyntheticRecoveryError))
    app=FastAPI()
    @app.get(path)
    def unavailable():raise SyntheticRecoveryError(code)
    install(app)
    r=TestClient(app).get(path,headers={'Origin':'https://www.nathauxfx.com','Cookie':'synthetic=1'})
    assert r.status_code==503
    assert r.json()==dict(ok=False,detail='CHART_DATA_NOT_ADMITTED',recovery_code=code,retryable=True)
    assert r.headers['access-control-allow-origin']=='https://www.nathauxfx.com'
    assert r.headers['access-control-allow-credentials']=='true'
    assert r.headers['cache-control']=='no-store'
    assert 'live_prices'not in r.json()

def test_unexpected_errors_not_masked_or_cross_origin_granted(monkeypatch):
    monkeypatch.setitem(sys.modules,'startup_recovery.types',SimpleNamespace(RecoveryError=SyntheticRecoveryError))
    app=FastAPI()
    @app.get('/chart/live-ticks')
    def error():raise ValueError('synthetic unexpected')
    install(app)
    r=TestClient(app,raise_server_exceptions=False).get('/chart/live-ticks',headers={'Origin':'https://untrusted.example'})
    assert r.status_code==500
    assert 'access-control-allow-origin'not in r.headers

def test_trading_mutation_denial_not_intercepted(monkeypatch):
    monkeypatch.setitem(sys.modules,'startup_recovery.types',SimpleNamespace(RecoveryError=SyntheticRecoveryError))
    app=FastAPI()
    @app.post('/execute-live-order')
    def denied():raise SyntheticRecoveryError('RECOVERY_TOKEN_MISSING')
    install(app)
    with pytest.raises(SyntheticRecoveryError):TestClient(app).post('/execute-live-order')
