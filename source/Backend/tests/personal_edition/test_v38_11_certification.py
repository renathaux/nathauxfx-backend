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
    monkeypatch.setattr(certification, "run_certification", lambda: {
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
    assert valid.status_code == 200
    assert valid.json()["report_id"] == "csrf-test"
