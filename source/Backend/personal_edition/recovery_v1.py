"""Single-owner recovery without legacy commercial cutover manifests.

This module is deliberately independent from the legacy cutover adapter.  It
performs only read-side Neon/cTrader observations, reconciles them against the
durable execution ledger, and writes one canonical personal receipt.  A failed
observation is a read-only quarantine; it never grants execution authority.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping
import copy
import fcntl
import hashlib
import json
import math
import os
import tempfile
import threading
import time


class PersonalRecoveryError(RuntimeError):
    """A deterministic, user-visible recovery quarantine reason."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class PersonalRecoveryResult:
    status: str
    reason: str | None
    receipt_hash: str | None
    account: dict[str, Any] | None
    quarantined: bool
    entry_authorized: bool = False

    @property
    def ok(self) -> bool:
        return self.status == "MANAGEMENT_READY"


@dataclass
class PersonalRecoveryConfig:
    account_id: str
    environment: str
    owner_id: str
    strategy_id: str
    strategy_hash: str
    state_root: Path
    stale_after_seconds: float = 300.0
    tolerance: float = 1e-8


_lease_guard = threading.Lock()


def _canonical(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {str(k): _canonical(value[k]) for k in sorted(value)}
    if isinstance(value, (list, tuple)):
        return [_canonical(item) for item in value]
    if isinstance(value, float):
        if not math.isfinite(value):
            raise PersonalRecoveryError("RECOVERY_NONFINITE_VALUE")
        return value
    if value is None or isinstance(value, (str, int, bool)):
        return value
    return str(value)


def canonical_hash(value: Any) -> str:
    raw = json.dumps(_canonical(value), separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _number(value: Any) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise PersonalRecoveryError("RECOVERY_RISK_UNRESOLVED") from None
    if not math.isfinite(result) or result < 0:
        raise PersonalRecoveryError("RECOVERY_RISK_UNRESOLVED")
    return result


def _stable_database_view(database: Mapping[str, Any]) -> dict[str, Any]:
    """Hash semantic account/execution evidence, excluding poll timestamps."""
    result = copy.deepcopy(dict(database))
    for key in ("checkpoint_heads", "required_checkpoints", "settings_revision"):
        result.pop(key, None)
    for collection in ("lifecycles", "submissions", "strategy_selections", "settings"):
        for row in result.get(collection, []) or []:
            if isinstance(row, dict):
                row.pop("updated_at", None)
                row.pop("last_management_timestamp", None)
    return result


def _stable_broker_view(broker: Mapping[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(dict(broker))
    result.pop("observed_at", None)
    result.pop("quote_time", None)
    return result


def _expected_pending_order_ids(database: Mapping[str, Any]) -> set[str]:
    expected = {str(item) for item in (database.get("pending_order_ids") or [])}
    for row in database.get("submissions", []) or []:
        if not isinstance(row, Mapping):
            continue
        order_id = row.get("broker_order_id") or row.get("order_id")
        state = str(row.get("attempt_status") or row.get("reconciliation_status") or "").upper()
        if order_id and state in {"ACCEPTED", "MATCHED", "RECONCILED", "PENDING", "SUBMITTING"}:
            expected.add(str(order_id))
    return expected


def reconcile_observations(database: Mapping[str, Any], broker: Mapping[str, Any],
                           config: PersonalRecoveryConfig) -> dict[str, Any]:
    """Validate broker exposure against the selected account's durable ledger."""
    selected = database.get("selection") or {}
    if (str(selected.get("account_id")) != str(config.account_id)
            or str(selected.get("environment")) != str(config.environment)
            or str(broker.get("account_id")) != str(config.account_id)
            or str(broker.get("environment")) != str(config.environment)):
        raise PersonalRecoveryError("RECOVERY_ACCOUNT_CONFLICT")
    if broker.get("authenticated") is not True:
        raise PersonalRecoveryError("RECOVERY_AUTH_REAUTH_REQUIRED")
    if broker.get("complete") is not True:
        raise PersonalRecoveryError("RECOVERY_BROKER_INCOMPLETE")
    for key in ("positions", "orders", "deals"):
        if not isinstance(broker.get(key), list):
            raise PersonalRecoveryError("RECOVERY_BROKER_INCOMPLETE")
    _number(broker.get("balance"))
    _number(broker.get("equity"))
    if broker.get("history_complete") is not True:
        raise PersonalRecoveryError("RECOVERY_RISK_HISTORY_UNRESOLVED")
    try:
        if float(broker.get("history_from")) > float(database.get("risk_history_required_from")):
            raise PersonalRecoveryError("RECOVERY_RISK_HISTORY_UNRESOLVED")
    except (TypeError, ValueError):
        raise PersonalRecoveryError("RECOVERY_RISK_HISTORY_UNRESOLVED") from None

    unresolved = []
    for row in database.get("submissions", []) or []:
        state = str(row.get("attempt_status") or "").upper()
        reconciliation = str(row.get("reconciliation_status") or "").upper()
        if state not in {"ACCEPTED", "DEFINITELY_REJECTED", "FAILED_BEFORE_SEND"} or reconciliation not in {
            "NOT_REQUIRED", "RECONCILED", "MATCHED", ""
        }:
            unresolved.append(row)
    if unresolved:
        raise PersonalRecoveryError("RECOVERY_OPERATIONS_UNRESOLVED")

    order_ids = [str(item.get("order_id")) for item in broker["orders"] if item.get("order_id")]
    if len(order_ids) != len(set(order_ids)):
        raise PersonalRecoveryError("RECOVERY_DUPLICATE_ORDER")
    unexpected_orders = set(order_ids) - _expected_pending_order_ids(database)
    if unexpected_orders:
        raise PersonalRecoveryError("RECOVERY_UNEXPECTED_ORDER")

    seen_positions: set[str] = set()
    position_views: list[dict[str, Any]] = []
    lifecycles = database.get("lifecycles", []) or []
    for position in broker["positions"]:
        position_id = str(position.get("position_id") or "")
        if not position_id or position_id in seen_positions:
            raise PersonalRecoveryError("RECOVERY_DUPLICATE_POSITION")
        seen_positions.add(position_id)
        matches = [row for row in lifecycles if str(row.get("broker_position_id")) == position_id]
        if len(matches) != 1:
            raise PersonalRecoveryError("RECOVERY_UNEXPECTED_POSITION")
        row = matches[0]
        snapshot = row.get("execution_snapshot") or {}
        expected_sl = snapshot.get("initial_sl")
        expected_tp = snapshot.get("tp2")
        actual_sl = position.get("stop_loss")
        actual_tp = position.get("take_profit")
        if expected_sl is None or expected_tp is None or actual_sl is None or actual_tp is None:
            raise PersonalRecoveryError("RECOVERY_PROTECTION_UNVERIFIED")
        if (abs(float(expected_sl) - float(actual_sl)) > config.tolerance
                or abs(float(expected_tp) - float(actual_tp)) > config.tolerance):
            raise PersonalRecoveryError("RECOVERY_PROTECTION_MISMATCH")
        position_views.append({
            "position_id": position_id,
            "symbol": position.get("symbol"),
            "side": position.get("side") or position.get("direction"),
            "volume": position.get("volume"),
            "entry": position.get("entry"),
            "stop_loss": actual_sl,
            "take_profit": actual_tp,
            "setup_id": row.get("setup_id"),
        })
    active_ids = {str(row.get("broker_position_id")) for row in lifecycles
                  if row.get("broker_position_id") and str(row.get("status") or "").upper()
                  in {"CONSUMED", "SUBMITTING", "RECONCILIATION_REQUIRED"}}
    if active_ids - seen_positions:
        raise PersonalRecoveryError("RECOVERY_POSITION_DISAPPEARED")

    return {
        "account_id": str(config.account_id),
        "environment": str(config.environment),
        "balance": broker.get("balance"),
        "equity": broker.get("equity"),
        "positions": sorted(position_views, key=lambda item: item["position_id"]),
        "pending_orders": sorted(order_ids),
        "observed_at": broker.get("observed_at"),
    }


def build_receipt(database: Mapping[str, Any], broker: Mapping[str, Any],
                  account: Mapping[str, Any], config: PersonalRecoveryConfig) -> dict[str, Any]:
    body = {
        "schema": 1,
        "mode": "personal-recovery-v1",
        "account_scope": f"CTRADER:{config.environment.upper()}:{config.account_id}",
        "account_id": str(config.account_id),
        "environment": str(config.environment),
        "owner_id": str(config.owner_id),
        "strategy_id": config.strategy_id,
        "strategy_hash": config.strategy_hash,
        "database_hash": canonical_hash(_stable_database_view(database)),
        "broker_hash": canonical_hash(_stable_broker_view(broker)),
        "account_hash": canonical_hash(account),
        "account": _canonical(account),
        "created_at": float(account.get("observed_at") or time.time()),
    }
    body["receipt_hash"] = canonical_hash(body)
    return body


def validate_receipt(receipt: Mapping[str, Any], database: Mapping[str, Any],
                     broker: Mapping[str, Any], config: PersonalRecoveryConfig,
                     *, now: float) -> None:
    if not isinstance(receipt, Mapping) or receipt.get("schema") != 1 or receipt.get("mode") != "personal-recovery-v1":
        raise PersonalRecoveryError("RECOVERY_RECEIPT_SCHEMA_INVALID")
    expected_hash = receipt.get("receipt_hash")
    body = dict(receipt)
    body.pop("receipt_hash", None)
    if expected_hash != canonical_hash(body):
        raise PersonalRecoveryError("RECOVERY_RECEIPT_HASH_MISMATCH")
    if (receipt.get("account_id") != str(config.account_id)
            or receipt.get("environment") != str(config.environment)
            or receipt.get("owner_id") != str(config.owner_id)
            or receipt.get("strategy_id") != config.strategy_id
            or receipt.get("strategy_hash") != config.strategy_hash):
        raise PersonalRecoveryError("RECOVERY_RECEIPT_IDENTITY_MISMATCH")
    if now - float(receipt.get("created_at", 0)) > config.stale_after_seconds:
        raise PersonalRecoveryError("RECOVERY_RECEIPT_STALE")
    if receipt.get("database_hash") != canonical_hash(_stable_database_view(database)):
        raise PersonalRecoveryError("RECOVERY_RECEIPT_DATABASE_CHANGED")
    if receipt.get("broker_hash") != canonical_hash(_stable_broker_view(broker)):
        raise PersonalRecoveryError("RECOVERY_RECEIPT_BROKER_CHANGED")


class _Lease:
    def __init__(self, path: Path):
        self.path = path
        self.handle = None

    def acquire(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with _lease_guard:
            self.handle = open(self.path, "a+")
            try:
                fcntl.flock(self.handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                self.handle.close()
                self.handle = None
                raise PersonalRecoveryError("RECOVERY_PERSONAL_RUNTIME_CONFLICT")

    def release(self) -> None:
        if self.handle is not None:
            try:
                fcntl.flock(self.handle.fileno(), fcntl.LOCK_UN)
            finally:
                self.handle.close()
                self.handle = None


class PersonalRecoveryCoordinator:
    """Read/reconcile/receipt lifecycle for the single-owner runtime."""

    def __init__(self, *, config: PersonalRecoveryConfig,
                 read_database: Callable[[], Mapping[str, Any]],
                 authenticate: Callable[[], Mapping[str, Any]],
                 read_broker: Callable[[], Mapping[str, Any]],
                 read_quotes: Callable[[], Mapping[str, Any]] | None = None,
                 read_history: Callable[..., Any] | None = None,
                 legacy_runtime_active: Callable[[], bool] = lambda: False,
                 clock: Callable[[], float] = time.time):
        self.config = config
        self.read_database = read_database
        self.authenticate = authenticate
        self.read_broker = read_broker
        self.read_quotes = read_quotes
        self.read_history = read_history
        self.legacy_runtime_active = legacy_runtime_active
        self.clock = clock
        self.lease = _Lease(config.state_root / ".personal-recovery-v1.lock")
        self.receipt_path = config.state_root / "personal-recovery-v1.json"
        self.status = "NOT_STARTED"
        self.reason: str | None = None
        self.receipt: dict[str, Any] | None = None
        self.account: dict[str, Any] | None = None
        self.entry_authorized = False

    def _write_receipt(self, receipt: Mapping[str, Any]) -> None:
        self.config.state_root.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix="personal-recovery-", dir=self.config.state_root)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(receipt, handle, sort_keys=True, separators=(",", ":"))
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.receipt_path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def _read_receipt(self) -> dict[str, Any] | None:
        try:
            with self.receipt_path.open(encoding="utf-8") as handle:
                value = json.load(handle)
            return dict(value) if isinstance(value, Mapping) else None
        except FileNotFoundError:
            return None
        except (OSError, ValueError, TypeError):
            raise PersonalRecoveryError("RECOVERY_RECEIPT_SCHEMA_INVALID") from None

    def start(self) -> PersonalRecoveryResult:
        self.status, self.reason, self.entry_authorized = "STARTING", None, False
        try:
            if self.legacy_runtime_active():
                raise PersonalRecoveryError("RECOVERY_LEGACY_RUNTIME_CONFLICT")
            self.lease.acquire()
            database = dict(self.read_database())
            authentication = dict(self.authenticate())
            if authentication.get("authenticated") is not True:
                raise PersonalRecoveryError("RECOVERY_AUTH_REAUTH_REQUIRED")
            if ((authentication.get("account_id") is not None
                 and str(authentication.get("account_id")) != str(self.config.account_id))
                    or (authentication.get("environment") is not None
                        and str(authentication.get("environment")) != str(self.config.environment))):
                raise PersonalRecoveryError("RECOVERY_ACCOUNT_CONFLICT")
            broker = dict(self.read_broker())
            account = reconcile_observations(database, broker, self.config)
            existing = self._read_receipt()
            if existing is not None:
                validate_receipt(existing, database, broker, self.config, now=self.clock())
                receipt = existing
            else:
                receipt = build_receipt(database, broker, account, self.config)
                self._write_receipt(receipt)
            self.receipt, self.account = receipt, account
            self.status, self.reason = "MANAGEMENT_READY", None
            return PersonalRecoveryResult(self.status, None, receipt["receipt_hash"], account, False)
        except PersonalRecoveryError as exc:
            self.status, self.reason, self.entry_authorized = "READ_ONLY_QUARANTINED", exc.code, False
            self.receipt, self.account = None, None
            return PersonalRecoveryResult(self.status, exc.code, None, None, True)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            code = "RECOVERY_PERSONAL_STARTUP_FAILED"
            self.status, self.reason, self.entry_authorized = "READ_ONLY_QUARANTINED", code, False
            self.receipt, self.account = None, None
            return PersonalRecoveryResult(self.status, code, None, None, True)
        finally:
            self.lease.release()

    def authorize_entries(self, *, owner_authorized: bool) -> None:
        if self.status != "MANAGEMENT_READY":
            raise PersonalRecoveryError("RECOVERY_NOT_READY")
        if owner_authorized is not True:
            raise PersonalRecoveryError("PERSONAL_OWNER_AUTHORIZATION_REQUIRED")
        self.entry_authorized = True

    def revoke_entries(self, *, reason: str | None = None) -> None:
        self.entry_authorized = False
        if reason:
            self.reason = reason

    @property
    def can_execute(self) -> bool:
        return self.status == "MANAGEMENT_READY" and self.entry_authorized

    def result(self) -> PersonalRecoveryResult:
        return PersonalRecoveryResult(self.status, self.reason,
            self.receipt.get("receipt_hash") if self.receipt else None,
            copy.deepcopy(self.account), self.status == "READ_ONLY_QUARANTINED",
            self.entry_authorized)

    def quotes(self) -> Mapping[str, Any]:
        if self.status != "MANAGEMENT_READY" or self.read_quotes is None:
            raise PersonalRecoveryError("RECOVERY_NOT_READY")
        return self.read_quotes()

    def historical_candles(self, symbol, timeframe, start, end):
        if self.status != "MANAGEMENT_READY" or self.read_history is None:
            raise PersonalRecoveryError("RECOVERY_NOT_READY")
        return self.read_history(symbol, timeframe, start, end)


def install(app, api_module, *, enabled: bool | None = None):
    """Install a personal recovery startup hook; disabled means no broker I/O."""
    enabled = (str(os.getenv("PERSONAL_RECOVERY_V1_ENABLED", "false")).lower()
               in {"1", "true", "yes", "on"}) if enabled is None else bool(enabled)
    print("PERSONAL_RECOVERY_V1_REGISTERED =", {"enabled": enabled})
    if getattr(api_module, "_PERSONAL_RECOVERY_V1_INSTALLED", False):
        return getattr(api_module, "_personal_recovery_runtime", None)

    runtime = None
    if enabled:
        def startup():
            nonlocal runtime
            print("PERSONAL_RECOVERY_V1_STARTUP_BEGIN =", {"enabled": True})
            try:
                from db import SessionLocal, engine
                from live_integrity.snapshots import selected
                from startup_recovery.readers import DatabaseReader, ReadAdapters
                from startup_recovery.types import AccountScope
                with DatabaseReader(engine, history_from=0).transaction() as connection:
                    selection = selected(connection)
                scope = AccountScope("ctrader", selection["environment"], str(selection["account_id"]))
                readers = ReadAdapters(engine, history_from=0)
                from personal_edition.strategy import descriptor
                owner_id = str((readers.database(scope).get("runtime_owners") or ["personal-owner"])[0])
                config = PersonalRecoveryConfig(
                    account_id=scope.account_id, environment=scope.environment, owner_id=owner_id,
                    strategy_id=descriptor()["strategy_id"], strategy_hash=descriptor()["source_hash"],
                    state_root=Path(os.getenv("FLOWSIGNAL_STATE_ROOT", "/tmp/nathauxfx-state")),
                )
                runtime = PersonalRecoveryCoordinator(
                    config=config,
                    read_database=lambda: readers.database(scope),
                    authenticate=lambda: readers.authenticate(scope),
                    read_broker=lambda: readers.broker(scope),
                    read_quotes=lambda: readers.quotes(scope),
                    read_history=lambda symbol, timeframe, start, end: readers.historical_candles(
                        scope, symbol, timeframe, start, end
                    ),
                    legacy_runtime_active=lambda: getattr(api_module, "_recovery_runtime", None) is not None,
                )
                outcome = runtime.start()
                api_module.ENGINE_RUNTIME_STATE["personal_recovery"] = {
                    "mode": "personal-recovery-v1", "status": outcome.status,
                    "reason": outcome.reason, "receipt_hash": outcome.receipt_hash,
                    "entry_authorized": outcome.entry_authorized,
                }
                api_module._personal_recovery_runtime = runtime
                if outcome.account:
                    api_module.LIVE_ACCOUNT_STATE = {
                        **getattr(api_module, "LIVE_ACCOUNT_STATE", {}), **outcome.account,
                        "execution_ready": False, "personal_recovery": True,
                    }
                print("PERSONAL_RECOVERY_V1_STARTUP_RESULT =", {
                    "status": outcome.status,
                    "reason": outcome.reason,
                    "entry_authorized": outcome.entry_authorized,
                })
            except Exception as exc:
                api_module.ENGINE_RUNTIME_STATE["personal_recovery"] = {
                    "mode": "personal-recovery-v1", "status": "READ_ONLY_QUARANTINED",
                    "reason": "RECOVERY_PERSONAL_STARTUP_FAILED", "detail": type(exc).__name__,
                    "entry_authorized": False,
                }
                api_module._personal_recovery_runtime = None
                print("PERSONAL_RECOVERY_V1_STARTUP_FAILED =", {
                    "error_type": type(exc).__name__,
                    "reason": getattr(exc, "code", None) or str(exc)[:80],
                })
        startup._personal_recovery_v1 = True
        app.router.on_startup.append(startup)
    api_module._PERSONAL_RECOVERY_V1_INSTALLED = True
    api_module._personal_recovery_runtime = runtime
    return runtime
