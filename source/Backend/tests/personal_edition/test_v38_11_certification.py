from __future__ import annotations

import os

import pandas as pd


def _frames():
    index = pd.date_range("2026-01-01", periods=4, freq="5min", tz="UTC")
    frame5 = pd.DataFrame(
        {"Open": [1.1, 1.1, 1.1, 1.1], "High": [1.101] * 4, "Low": [1.099] * 4, "Close": [1.1] * 4},
        index=index,
    )
    return frame5, frame5.copy()


def test_certification_is_disabled_without_explicit_staging_gate(monkeypatch):
    from personal_edition import certification

    monkeypatch.delenv("PERSONAL_CERTIFICATION_ENABLED", raising=False)
    monkeypatch.delenv("PERSONAL_CERTIFICATION_STAGE", raising=False)
    assert certification.enabled() is False
    monkeypatch.setenv("PERSONAL_CERTIFICATION_ENABLED", "true")
    monkeypatch.setenv("PERSONAL_CERTIFICATION_STAGE", "staging")
    assert certification.enabled() is True
    monkeypatch.setenv("ENVIRONMENT", "production")
    assert certification.enabled() is False


def test_certification_replays_twice_and_records_oracle_and_hash(monkeypatch):
    from personal_edition import certification

    frame5, frame15 = _frames()
    broker = {
        "selected_account": {
            "account_id": 123,
            "environment": "demo",
            "currency": "USD",
            "balance": 10000.0,
            "equity": 10000.0,
            "balance_verified": True,
            "equity_verified": True,
        },
        "symbols": {
            symbol: {
                "ok": True,
                "symbol": symbol,
                "metadata_source": "test",
                "pip_size": 0.0001 if symbol == "EURUSD" else 0.01,
                "tick_size": 0.00001 if symbol == "EURUSD" else 0.01,
                "pip_value_per_lot": 10.0 if symbol == "EURUSD" else 1.0,
                "lot_size": 100000 if symbol == "EURUSD" else 100,
                "min_volume_units": 1000,
                "max_volume_units": 1000000,
                "volume_step_units": 1000,
            }
            for symbol in certification._SYMBOLS
        },
    }
    monkeypatch.setattr(certification, "enabled", lambda: True)
    monkeypatch.setattr(certification, "_broker_observations", lambda: broker)
    monkeypatch.setattr(certification, "_quote_observations", lambda: {
        symbol: {"available": True, "bid": 1.0, "ask": 1.0001, "spread_price": 0.0001, "source": "test"}
        for symbol in certification._SYMBOLS
    })
    monkeypatch.setattr(certification, "_commission_observation", lambda: {"available": True, "deals": 1})
    monkeypatch.setattr(certification, "_archive_window", lambda symbol: (
        pd.Timestamp("2026-01-01", tz="UTC"), pd.Timestamp("2026-01-02", tz="UTC"), frame15, frame5, {}
    ))
    result = {
        "summary": {"total_simulated_trades": 1},
        "candle_counts": {"5m": 4, "15m": 4},
        "trades": [{
            "entry_timestamp": "2026-01-01T00:00:00+00:00",
            "result": "LOSS",
            "execution_oracle": {"status": "planned"},
        }],
        "event_trace": [],
    }
    monkeypatch.setattr("services.strategy_lab.run_replay", lambda *args, **kwargs: result)
    monkeypatch.setattr("api.LIVE_AUTO_TRADE_ENABLED", {"enabled": False}, raising=False)

    report = certification.run_certification()
    # Historical bid/ask and the account's commission tariff are not present
    # in the candle archive, so the control must not overclaim certification.
    assert report["certification_status"] == "CONDITIONAL"
    assert report["verification"]["reproducible_ledgers"] is True
    assert report["verification"]["independent_oracle_complete"] is True
    assert report["report_sha256"]
    for symbol in certification._SYMBOLS:
        assert report["symbols"][symbol]["scenarios"]["observed_quote_cost"]["oracle"]["all_trades_have_oracle"] is True
    assert certification.get_report(report["report_id"])["report_sha256"] == report["report_sha256"]


def test_certification_csrf_accepts_shared_client_header_and_rejects_missing_or_invalid(monkeypatch):
    from fastapi.testclient import TestClient
    from personal_edition import certification
    from tests.personal_edition.test_v38_2_readiness import _app

    # Reuse the existing owner-auth fixture and expose only the staging flag;
    # the certification body is stubbed so this test never reaches broker IO.
    app = _app(monkeypatch)
    monkeypatch.setenv("PERSONAL_CERTIFICATION_ENABLED", "true")
    monkeypatch.setenv("PERSONAL_CERTIFICATION_STAGE", "staging")
    monkeypatch.setattr(certification, "run_certification", lambda progress=None: {
        "report_id": "csrf-test", "report_sha256": "hash", "certification_status": "CONDITIONAL"
    })
    client = TestClient(app)
    login = client.post("/auth/login", json={
        "email": "owner@example.com", "password": "correct-password"
    })
    assert login.status_code == 200
    token = login.json()["session_token"]
    csrf = login.json()["csrf_token"]
    base = {"Authorization": f"Bearer {token}"}

    missing = client.post("/personal/certification/run", json={}, headers=base)
    assert missing.status_code == 403
    invalid = client.post(
        "/personal/certification/run", json={},
        headers={**base, "X-FlowSignal-CSRF": "wrong-token"},
    )
    assert invalid.status_code == 403
    valid = client.post(
        "/personal/certification/run", json={},
        headers={**base, "X-FlowSignal-CSRF": csrf},
    )
    assert valid.status_code == 202
    assert valid.json()["job_id"]
    job_id = valid.json()["job_id"]
    for _ in range(20):
        status = client.get(f"/personal/certification/jobs/{job_id}", headers=base)
        assert status.status_code == 200
        if status.json()["status"] == "completed":
            assert status.json()["result"]["report_id"] == "csrf-test"
            break
    else:
        raise AssertionError("certification job did not complete")

    # The original dashboard owner tab authenticates with the HttpOnly cookie
    # plus its bearer-backed owner session.  It must work without requiring a
    # customer FlowSignalUser token in the browser.
    secure_client = TestClient(app, base_url="https://testserver")
    secure_login = secure_client.post("/auth/login", json={
        "email": "owner@example.com", "password": "correct-password"
    })
    assert secure_login.status_code == 200
    cookie_only = secure_client.post(
        "/personal/certification/run", json={},
        headers={"X-FlowSignal-CSRF": secure_login.json()["csrf_token"]},
    )
    assert cookie_only.status_code == 202


def test_ctrader_oauth_state_is_owner_bound_and_single_use(monkeypatch):
    from fastapi.testclient import TestClient
    from personal_edition import oauth_state
    from tests.personal_edition.test_v38_2_readiness import _app

    app = _app(monkeypatch)
    client = TestClient(app, base_url="https://staging.example.test")
    login = client.post("/auth/login", json={
        "email": "owner@example.com", "password": "correct-password"
    })
    assert login.status_code == 200

    import api
    captured = {}

    def authorization_url(*, redirect_uri=None, state=None):
        captured.update(redirect_uri=redirect_uri, state=state)
        return {"ok": True, "authorization_url": f"https://connect.example.test/?redirect_uri={redirect_uri}&state={state}"}

    monkeypatch.setattr(api, "build_ctrader_authorization_url", authorization_url)
    connect = client.get("/ctrader/connect", headers={"x-forwarded-proto": "https"})
    assert connect.status_code == 200
    assert captured["redirect_uri"] == "https://staging.example.test/ctrader/callback"
    assert captured["state"]

    callback_result = {}

    def callback(request, *, redirect_uri=None, frontend_origin=None):
        callback_result.update(redirect_uri=redirect_uri, frontend_origin=frontend_origin, code=request.query_params.get("code"))
        return {"ok": True}

    monkeypatch.setattr(api, "ctrader_oauth_callback", callback)
    first = client.get(
        f"/ctrader/callback?code=redacted-test-code&state={captured['state']}",
        headers={"x-forwarded-proto": "https"},
    )
    assert first.status_code == 200
    assert callback_result == {
        "redirect_uri": "https://staging.example.test/ctrader/callback",
        "frontend_origin": "https://staging.example.test",
        "code": "redacted-test-code",
    }

    # Replaying the same callback must fail before token exchange.
    replay = client.get(
        f"/ctrader/callback?code=redacted-test-code&state={captured['state']}",
        headers={"x-forwarded-proto": "https"},
    )
    assert replay.status_code == 400
    assert "OAUTH_STATE_INVALID_OR_EXPIRED" in replay.text

    from starlette.requests import Request
    scope = {
        "type": "http", "method": "GET", "path": "/ctrader/callback-debug",
        "query_string": b"code=authorization-secret&state=oauth-secret",
        "headers": [(b"host", b"staging.example.test"), (b"x-forwarded-proto", b"https")],
        "scheme": "https", "server": ("staging.example.test", 443),
        "client": ("127.0.0.1", 1), "root_path": "", "http_version": "1.1",
    }
    diagnostic = api.ctrader_callback_debug(Request(scope))
    assert "authorization-secret" not in str(diagnostic)
    assert "oauth-secret" not in str(diagnostic)
    assert diagnostic["query_keys"] == ["code", "state"]
    oauth_state.clear()
