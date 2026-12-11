from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool


def test_certification_identity_is_versioned_and_hashed():
    from personal_edition import certification

    identity = certification.certification_identity()
    assert identity["execution_engine_version"].startswith("v38.12-")
    assert identity["configuration_sha256"]
    assert set(identity["execution_source_sha256"]) == {
        "certification", "replay_engine", "execution_oracle", "baseline_v1",
    }
    assert all(identity["execution_source_sha256"].values())


def test_completed_job_identity_changes_when_engine_or_configuration_changes():
    from personal_edition import jobs

    engine = create_engine("sqlite+pysqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    jobs.ensure_table(engine=engine)
    first, created = jobs.create("owner", "certification", {
        "scope": "v38.12", "execution_engine_version": "v38.12-a",
        "execution_source_sha256": {"oracle": "a"}, "configuration_sha256": "cfg-a",
    }, engine=engine)
    second, created_second = jobs.create("owner", "certification", {
        "scope": "v38.12", "execution_engine_version": "v38.12-b",
        "execution_source_sha256": {"oracle": "b"}, "configuration_sha256": "cfg-b",
    }, engine=engine)
    assert created is True
    assert created_second is True
    assert first["job_id"] != second["job_id"]


def test_legacy_completed_report_is_not_returned_as_current(monkeypatch):
    from personal_edition import certification
    from personal_edition import jobs

    monkeypatch.setattr(jobs, "latest_result", lambda _job_type: {
        "report_id": "legacy", "report_version": "v38.11-owner-certification-v1",
    })
    with certification._REPORT_LOCK:
        certification._REPORTS.clear()
    assert certification.latest_report() is None
