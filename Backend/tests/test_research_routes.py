import json
from types import SimpleNamespace
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from test_research_runner import runner, request

@pytest.fixture
def client(runner,monkeypatch):
    from routes import research
    monkeypatch.setattr(research,'_actor',lambda *a,**k:dict(role='admin'))
    app=FastAPI();app.include_router(research.router)
    return TestClient(app)


def test_authenticated_api_uses_real_subprocess(client):
    response=client.post('/research/run',json=request(quantity=3))
    assert response.status_code==200,response.text
    assert response.json()['result']==dict(strategyId='fixture/v1',value=101,quantity=3)
    assert response.json()['runner']['sourceHashes']


def test_nonadmin_denied_before_spawn(client,runner,monkeypatch):
    from routes import research
    monkeypatch.setattr(research,'_actor',lambda *a,**k:dict(role='customer'))
    monkeypatch.setattr(runner.subprocess,'Popen',lambda *a,**k:pytest.fail('must not spawn'))
    assert client.post('/research/run',json=request()).status_code==403


def test_missing_auth_preserved(client,monkeypatch):
    from routes import research
    def denied(*a,**k):raise HTTPException(401,'SESSION_REQUIRED')
    monkeypatch.setattr(research,'_actor',denied)
    assert client.post('/research/run',json=request()).status_code==401


def test_body_byte_cap_and_nonfinite_json(client,runner,monkeypatch):
    monkeypatch.setattr(runner,'MAX_REQUEST_BYTES',100)
    monkeypatch.setattr(runner.subprocess,'Popen',lambda *a,**k:pytest.fail('must not spawn'))
    assert client.post('/research/run',content='x'*101,headers={'content-type':'application/json'}).status_code==413
    monkeypatch.setattr(runner,'MAX_REQUEST_BYTES',10000)
    assert client.post('/research/run',content='{"config":NaN}',headers={'content-type':'application/json'}).status_code==422


def test_unknown_paths_and_user_code_are_not_accepted(client):
    value=request();value['path']='/tmp/x.js'
    response=client.post('/research/run',json=value)
    assert response.status_code==422
    assert response.json()['detail']=='RESEARCH_REQUEST_INVALID'


def test_busy_admission_rejects_before_buffering_body(client,monkeypatch):
    from routes import research
    assert research._HTTP_SLOT.acquire(blocking=False)
    try:
        response=client.post('/research/run',content='x'*200,headers={'content-length':'999999999'})
        assert response.status_code==409
        assert response.json()['detail']=='RESEARCH_BUSY'
    finally:research._HTTP_SLOT.release()
