from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool


def _engine():
    return create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


def test_research_jobs_are_durable_deduplicated_and_owner_scoped():
    from personal_edition import jobs

    engine = _engine()
    jobs.ensure_table(engine=engine)
    first, created = jobs.create("owner-1", "replay", {"symbol": "EURUSD", "start": "2021-12-10"}, engine=engine)
    assert created is True
    duplicate, duplicate_created = jobs.create("owner-1", "replay", {"symbol": "EURUSD", "start": "2021-12-10"}, engine=engine)
    assert duplicate_created is False
    assert duplicate["job_id"] == first["job_id"]

    assert jobs.claim(first["job_id"], engine=engine) is True
    assert jobs.claim(first["job_id"], engine=engine) is False
    jobs.progress(first["job_id"], 42, "replaying_archive", engine=engine)
    jobs.complete(first["job_id"], {"summary": {"trades": 3}}, engine=engine, result_id="replay-result")
    completed = jobs.get(first["job_id"], owner_id="owner-1", engine=engine)
    assert completed["status"] == "completed"
    assert completed["progress"] == 100
    assert completed["result"]["summary"]["trades"] == 3
    assert jobs.get(first["job_id"], owner_id="other-owner", engine=engine) is None
    assert jobs.find_result("replay-result", engine=engine)["job_id"] == first["job_id"]


def test_restart_resume_candidates_are_bounded():
    from personal_edition import jobs

    engine = _engine()
    jobs.ensure_table(engine=engine)
    first, _ = jobs.create("owner-1", "replay", {"symbol": "EURUSD"}, engine=engine)
    candidates = jobs.resume_candidates(engine=engine)
    assert [item["job_id"] for item in candidates] == [first["job_id"]]


def test_replay_accepts_five_calendar_years_and_rejects_longer_window():
    from personal_edition.routes import _validate_replay_request

    symbol, strategy, start, end = _validate_replay_request({
        "symbol": "EURUSD", "strategy": "baseline_v1",
        "start": "2021-12-10T00:00:00Z", "end": "2026-12-09T23:59:59Z",
    })
    assert (symbol, strategy) == ("EURUSD", "baseline_v1")
    assert end > start
    with pytest.raises(ValueError, match="five calendar years"):
        _validate_replay_request({
            "symbol": "XAUUSD", "strategy": "baseline_v1",
            "start": "2021-12-10T00:00:00Z", "end": "2026-12-10T00:00:01Z",
        })


def test_replay_route_queues_and_persists_completed_result(monkeypatch):
    from fastapi.testclient import TestClient
    from personal_edition import routes
    from tests.personal_edition.test_v38_2_readiness import _app

    app = _app(monkeypatch)
    monkeypatch.setattr(routes, "_execute_personal_replay", lambda payload, progress=None: {
        "summary": {"total_simulated_trades": 0},
        "candle_counts": {"15m": 2, "5m": 6},
        "trades": [], "event_trace": [],
    })
    client = TestClient(app)
    login = client.post("/auth/login", json={"email": "owner@example.com", "password": "correct-password"})
    assert login.status_code == 200
    token = login.json()["session_token"]
    response = client.post(
        "/strategy-lab/replay",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "symbol": "EURUSD", "strategy": "baseline_v1",
            "start": "2021-12-10T00:00:00Z", "end": "2021-12-10T01:00:00Z",
        },
    )
    assert response.status_code == 202
    job_id = response.json()["job_id"]
    for _ in range(20):
        status = client.get(f"/personal/research/jobs/{job_id}", headers={"Authorization": f"Bearer {token}"})
        assert status.status_code == 200
        if status.json()["status"] == "completed":
            assert status.json()["result"]["candle_counts"]["5m"] == 6
            break
    else:
        raise AssertionError("replay job did not complete")
