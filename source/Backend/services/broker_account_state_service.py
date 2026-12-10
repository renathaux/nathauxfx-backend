"""Durable storage for the selected cTrader account."""

import json
import threading
from datetime import datetime, timezone

from db import SessionLocal
from models import RuntimeSetting


SETTING_NAME = "ctrader_active_account"
_LOCK = threading.RLock()


def load_personal_ctrader_account_state(session_factory=None):
    """Load the owner account registry without touching legacy checkpoints."""
    from models import PersonalCTraderAccount
    from db import SessionLocal

    factory = session_factory or SessionLocal
    try:
        with factory() as session:
            rows = session.query(PersonalCTraderAccount).all()
    except Exception as exc:
        print("PERSONAL_CTRADER_ACCOUNT_LOAD_ERROR =", type(exc).__name__)
        return {"accounts": [], "forgotten_account_ids": [], "last_refresh": None}

    accounts = []
    forgotten = []
    latest = None
    for row in rows:
        latest = max(latest, row.updated_at) if latest and row.updated_at else (row.updated_at or latest)
        if row.forgotten:
            forgotten.append(str(row.account_id))
            continue
        payload = dict(row.payload or {})
        payload.setdefault("account_id", str(row.account_id))
        payload.setdefault("env", str(row.environment or "demo").lower())
        accounts.append(payload)
    return {
        "accounts": accounts,
        "forgotten_account_ids": sorted(set(forgotten)),
        "last_refresh": latest.isoformat() if latest else None,
    }


def save_personal_ctrader_account_state(accounts, forgotten_account_ids=(), *, session_factory=None, updated_by="personal_edition"):
    """Upsert discovered accounts and retain explicit owner forget decisions."""
    from models import PersonalCTraderAccount
    from db import SessionLocal

    factory = session_factory or SessionLocal
    now = datetime.now(timezone.utc)
    forgotten = {str(value) for value in (forgotten_account_ids or ()) if value is not None}
    with _LOCK:
        with factory() as session:
            for account in accounts or []:
                if not isinstance(account, dict):
                    continue
                account_id = str(account.get("account_id") or "").strip()
                if not account_id:
                    continue
                environment = str(account.get("env") or account.get("mode") or "demo").strip().lower()
                if environment not in {"demo", "live"}:
                    environment = "demo"
                row = session.get(PersonalCTraderAccount, (account_id, environment))
                if row is None:
                    row = PersonalCTraderAccount(account_id=account_id, environment=environment)
                    session.add(row)
                row.payload = dict(account)
                row.forgotten = account_id in forgotten
                row.updated_at = now
                row.updated_by = str(updated_by or "personal_edition")
            for account_id in forgotten:
                matches = session.query(PersonalCTraderAccount).filter(
                    PersonalCTraderAccount.account_id == account_id
                ).all()
                for row in matches:
                    row.forgotten = True
                    row.updated_at = now
                    row.updated_by = str(updated_by or "personal_edition")
            session.commit()
    return load_personal_ctrader_account_state(factory)


def clear_personal_ctrader_account_state(*, session_factory=None):
    from models import PersonalCTraderAccount
    from db import SessionLocal

    factory = session_factory or SessionLocal
    with _LOCK:
        with factory() as session:
            session.query(PersonalCTraderAccount).delete()
            session.commit()
    return {"accounts": [], "forgotten_account_ids": [], "last_refresh": None}

def load_active_account_selection(session_factory=None):
    factory = session_factory or SessionLocal
    try:
        with factory() as session:
            row = session.get(RuntimeSetting, SETTING_NAME)
            if row is None or not row.setting_value:
                return {}
            payload = json.loads(row.setting_value)
            revision = row.updated_at.isoformat() if row.updated_at else None
    except Exception as exc:
        print("CTRADER_ACTIVE_ACCOUNT_DURABLE_LOAD_ERROR =", str(exc))
        return {}

    if not isinstance(payload, dict):
        return {}
    account_id = str(payload.get("account_id") or "").strip()
    environment = str(payload.get("env") or "").strip().lower()
    return {
        "active_account_id": account_id or None,
        "active_account_env": environment if environment in {"demo", "live"} else None,
        "selection_revision": revision,
    }


def save_active_account_selection(
    account_id,
    environment,
    session_factory=None,
    updated_by="ctrader_connector",
):
    payload = json.dumps({
        "account_id": str(account_id or "").strip() or None,
        "env": str(environment or "").strip().lower() or None,
    }, separators=(",", ":"))
    factory = session_factory or SessionLocal
    try:
        with _LOCK:
            with factory() as session:
                row = session.get(RuntimeSetting, SETTING_NAME)
                if row is None:
                    row = RuntimeSetting(setting_name=SETTING_NAME)
                    session.add(row)
                row.setting_value = payload
                row.updated_at = datetime.now(timezone.utc)
                row.updated_by = str(updated_by)
                session.commit()
    except Exception as exc:
        print("CTRADER_ACTIVE_ACCOUNT_DURABLE_SAVE_ERROR =", str(exc))
        return False
    return True
