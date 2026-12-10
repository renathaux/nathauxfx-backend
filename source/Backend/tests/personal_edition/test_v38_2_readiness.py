from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, insert
from sqlalchemy.pool import StaticPool


def _app(monkeypatch):
    import personal_edition.bootstrap as bootstrap
    from personal_edition import auth_store

    legacy = FastAPI()

    @legacy.get("/health-check")
    def health_check():
        return {"ok": True}

    @legacy.get("/panel-data")
    def panel_data():
        return {"EURUSD": {"price": 1.1}, "XAUUSD": {"price": 2000}}

    @legacy.get("/ctrader/status")
    def ctrader_status():
        return {"connected": False, "read_only_test": True}

    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    auth_store.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(insert(auth_store.users).values(
            id="owner-1",
            email="owner@example.com",
            full_name="Owner",
            password_hash=auth_store._hash_password("correct-password"),
            role="owner",
            is_active=True,
            email_verified=True,
            approval_status="APPROVED",
            last_login_at=None,
            updated_at=0.0,
        ))
    monkeypatch.setattr(auth_store, "default_engine", engine)
    monkeypatch.setattr(bootstrap, "create_legacy_app", lambda: legacy)
    monkeypatch.setattr(bootstrap, "_app", None)
    monkeypatch.setenv("PERSONAL_OWNER_EMAIL", "owner@example.com")
    monkeypatch.setenv("PERSONAL_OWNER_ROLE", "owner")
    return bootstrap.create_app()


def test_owner_auth_dashboard_and_read_only_surface(monkeypatch):
    app = _app(monkeypatch)
    client = TestClient(app)

    assert client.get("/personal/health").status_code == 200
    assert client.get("/personal-assets/style.css").status_code == 200
    assert client.get("/personal-assets/app.js").status_code == 200
    assert client.get("/personal/strategy").status_code == 401
    assert client.post("/auth/login", json={
        "email": "not-owner@example.com", "password": "correct-password"
    }).status_code == 401

    login = client.post("/auth/login", json={
        "email": "owner@example.com", "password": "correct-password"
    })
    assert login.status_code == 200
    token = login.json()["session_token"]
    headers = {"Authorization": f"Bearer {token}"}
    strategy = client.get("/personal/strategy", headers=headers)
    assert strategy.status_code == 200
    assert strategy.json()["strategy_id"] == "nathauxfx-personal-v1"
    assert client.get("/panel-data").status_code == 200


def test_mutating_controls_and_backtest_remain_owner_and_csrf_gated(monkeypatch):
    app = _app(monkeypatch)
    client = TestClient(app)

    assert client.post("/personal/manual-order", json={}).status_code == 401
    assert client.post("/personal/live-auto", json={}).status_code == 401
    replay = {
        "symbol": "EURUSD",
        "start": "2026-01-01T00:00:00Z",
        "end": "2026-01-01T00:05:00Z",
        "candles_5m": [{
            "timestamp": "2026-01-01T00:00:00Z",
            "open": 1.1, "high": 1.101, "low": 1.099, "close": 1.1,
        }],
    }
    assert client.post("/personal/backtest", json=replay).status_code == 401

    login = client.post("/auth/login", json={
        "email": "owner@example.com", "password": "correct-password"
    })
    token = login.json()["session_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.post("/personal/live-auto", json={}, headers=headers).status_code == 403
    assert client.post("/personal/manual-order", json={}, headers=headers).status_code == 403


def test_blueprint_and_native_launcher_are_safe_defaults():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
    blueprint = open(os.path.join(root, "render.yaml"), encoding="utf-8").read()
    launcher = open(os.path.join(root, "harness/native/start-personal.sh"), encoding="utf-8").read()
    assert "runtime: python" in blueprint
    assert "healthCheckPath: /personal/health" in blueprint
    assert 'autoDeployTrigger: "off"' in blueprint
    assert 'key: LIVE_AUTO_TRADE_ENABLED\n        value: "false"' in blueprint
    assert ": \"${DATABASE_URL:?" in launcher
    assert "exec uvicorn personal_edition.bootstrap:create_app --factory" in launcher


def test_personal_runtime_has_no_paper_auto_surface(monkeypatch):
    app = _app(monkeypatch)
    client = TestClient(app)
    assert client.post("/personal/paper-auto").status_code in {404, 405}
    assert client.post("/ctrader/accounts/active", json={}).status_code in {404, 405}
    assert "Paper Auto" not in client.get("/").text
    assert "paper-state" not in client.get("/personal-assets/app.js").text
