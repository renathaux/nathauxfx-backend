from __future__ import annotations

import copy
from pathlib import Path

import pytest

from personal_edition.recovery_v1 import (
    PersonalRecoveryConfig,
    PersonalRecoveryCoordinator,
    PersonalRecoveryError,
)


def _config(tmp_path: Path, *, stale=300.0):
    return PersonalRecoveryConfig(
        account_id="48817926", environment="demo", owner_id="owner-1",
        strategy_id="nathauxfx-personal-v1", strategy_hash="a" * 64,
        state_root=tmp_path, stale_after_seconds=stale,
    )


def _database(*, position=False, pending_order=False):
    return {
        "selection": {"account_id": "48817926", "environment": "demo", "revision": "r1"},
        "risk_history_required_from": 0,
        "runtime_owners": ["owner-1"],
        "checkpoint_heads": [{"kind": "live_backup", "file_hash": "old"}],
        "required_checkpoints": ["live_backup"],
        "submissions": ([{"broker_order_id": "order-1", "attempt_status": "ACCEPTED",
                           "reconciliation_status": "MATCHED"}] if pending_order else []),
        "pending_order_ids": ["order-1"] if pending_order else [],
        "lifecycles": ([{
            "setup_id": "setup-1", "broker_position_id": "position-1", "status": "CONSUMED",
            "execution_snapshot": {"initial_sl": "1.0900", "tp2": "1.1200"},
        }] if position else []),
    }


def _broker(*, position=False, order=False, authenticated=True, observed_at=1000):
    return {
        "account_id": "48817926", "environment": "demo", "authenticated": authenticated,
        "complete": True, "balance": "10000", "equity": "10000",
        "positions": ([{"position_id": "position-1", "symbol": "EURUSD", "side": "BUY",
                         "volume": "1000", "entry": "1.1000", "stop_loss": "1.0900",
                         "take_profit": "1.1200"}] if position else []),
        "orders": ([{"order_id": "order-1"}] if order else []), "deals": [],
        "history_from": 0, "history_to": observed_at, "history_complete": True,
        "observed_at": observed_at, "metadata": {"EURUSD": {"metadata_hash": "m1"}},
    }


def _coordinator(tmp_path, database, broker, *, clock=lambda: 1000,
                 legacy=lambda: False, authenticate=None, stale=300):
    return PersonalRecoveryCoordinator(
        config=_config(tmp_path, stale=stale),
        read_database=lambda: copy.deepcopy(database),
        authenticate=authenticate or (lambda: {"authenticated": True}),
        read_broker=lambda: copy.deepcopy(broker),
        legacy_runtime_active=legacy,
        clock=clock,
    )


def test_personal_recovery_generates_receipt_and_requires_owner_authorization(tmp_path):
    coordinator = _coordinator(tmp_path, _database(), _broker())
    result = coordinator.start()
    assert result.status == "MANAGEMENT_READY"
    assert result.receipt_hash and (tmp_path / "personal-recovery-v1.json").is_file()
    assert coordinator.can_execute is False
    with pytest.raises(PersonalRecoveryError, match="PERSONAL_OWNER_AUTHORIZATION_REQUIRED"):
        coordinator.authorize_entries(owner_authorized=False)
    coordinator.authorize_entries(owner_authorized=True)
    assert coordinator.can_execute is True
    coordinator.revoke_entries()
    assert coordinator.can_execute is False


@pytest.mark.parametrize("authenticate", [lambda: {"authenticated": False},
                                           lambda: (_ for _ in ()).throw(ConnectionError("offline"))])
def test_authentication_and_network_failures_quarantine(tmp_path, authenticate):
    result = _coordinator(tmp_path, _database(), _broker(), authenticate=authenticate).start()
    assert result.status == "READ_ONLY_QUARANTINED"
    assert result.quarantined is True
    assert result.entry_authorized is False


def test_authenticated_wrong_account_is_rejected(tmp_path):
    result = _coordinator(
        tmp_path, _database(), _broker(),
        authenticate=lambda: {"authenticated": True, "account_id": "other", "environment": "demo"},
    ).start()
    assert result.reason == "RECOVERY_ACCOUNT_CONFLICT"


def test_unexpected_position_and_duplicate_order_quarantine(tmp_path):
    unexpected = _coordinator(tmp_path / "position", _database(), _broker(position=True)).start()
    assert unexpected.reason == "RECOVERY_UNEXPECTED_POSITION"
    duplicate = _broker(order=True)
    duplicate["orders"].append({"order_id": "order-1"})
    result = _coordinator(tmp_path / "orders", _database(pending_order=True), duplicate).start()
    assert result.reason == "RECOVERY_DUPLICATE_ORDER"


def test_protection_mismatch_quarantines(tmp_path):
    broker = _broker(position=True)
    broker["positions"][0]["stop_loss"] = "1.0890"
    result = _coordinator(tmp_path, _database(position=True), broker).start()
    assert result.reason == "RECOVERY_PROTECTION_MISMATCH"


def test_stale_receipt_is_rejected_on_restart(tmp_path):
    first = _coordinator(tmp_path, _database(), _broker(), clock=lambda: 1000, stale=10)
    assert first.start().status == "MANAGEMENT_READY"
    second = _coordinator(tmp_path, _database(), _broker(), clock=lambda: 1011, stale=10)
    result = second.start()
    assert result.reason == "RECOVERY_RECEIPT_STALE"
    assert result.status == "READ_ONLY_QUARANTINED"


def test_restart_reuses_deterministic_receipt_hash(tmp_path):
    first = _coordinator(tmp_path, _database(), _broker(), clock=lambda: 1000)
    first_result = first.start()
    second = _coordinator(tmp_path, _database(), _broker(), clock=lambda: 1000)
    second_result = second.start()
    assert first_result.receipt_hash == second_result.receipt_hash
    assert second_result.status == "MANAGEMENT_READY"


def test_interrupted_or_corrupt_receipt_quarantines(tmp_path):
    tmp_path.mkdir(exist_ok=True)
    (tmp_path / "personal-recovery-v1.json").write_text("{", encoding="utf-8")
    (tmp_path / "personal-recovery-interrupted.tmp").write_text("partial", encoding="utf-8")
    result = _coordinator(tmp_path, _database(), _broker()).start()
    assert result.reason == "RECOVERY_RECEIPT_SCHEMA_INVALID"
    assert (tmp_path / "personal-recovery-interrupted.tmp").read_text() == "partial"


def test_legacy_runtime_and_concurrent_personal_runtime_are_blocked(tmp_path):
    legacy = _coordinator(tmp_path / "legacy", _database(), _broker(), legacy=lambda: True).start()
    assert legacy.reason == "RECOVERY_LEGACY_RUNTIME_CONFLICT"
    first = _coordinator(tmp_path / "lock", _database(), _broker())
    first.lease.acquire()
    try:
        second = _coordinator(tmp_path / "lock", _database(), _broker()).start()
        assert second.reason == "RECOVERY_PERSONAL_RUNTIME_CONFLICT"
    finally:
        first.lease.release()


def test_expected_pending_order_is_reconciled(tmp_path):
    result = _coordinator(tmp_path, _database(pending_order=True), _broker(order=True)).start()
    assert result.status == "MANAGEMENT_READY"
