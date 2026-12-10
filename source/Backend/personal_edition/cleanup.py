"""Guarded V38.1 cleanup plan; never mutates production implicitly."""
from __future__ import annotations

from sqlalchemy import inspect, text


CLEANUP_CONFIRMATION = "I_UNDERSTAND_V38_1_DATA_REMOVAL"
CANDIDATE_TABLES = (
    "flowsignal_email_verification_codes",
    "flowsignal_password_reset_codes",
    "users",
    "deriv_binary_demo_settings",
    "deriv_v5_demo_executions",
    "broker_integration_test_submissions",
    "playing_with_neon",
)


def preflight(engine) -> dict:
    inspector = inspect(engine)
    existing = set(inspector.get_table_names())
    counts = {}
    blockers = []
    with engine.connect() as connection:
        for table in CANDIDATE_TABLES:
            if table not in existing:
                counts[table] = 0
                continue
            count = int(connection.execute(text(f'SELECT COUNT(*) FROM "{table}"')).scalar_one())
            counts[table] = count
            if count:
                blockers.append({"table": table, "rows": count, "reason": "archive/export required before removal"})
    return {"ready": not blockers, "existing_tables": sorted(existing), "counts": counts, "blockers": blockers}


def guarded_drop_sql(confirmation: str) -> list[str]:
    if confirmation != CLEANUP_CONFIRMATION:
        raise ValueError("PERSONAL_CLEANUP_CONFIRMATION_REQUIRED")
    return [
        "DROP TABLE IF EXISTS flowsignal_email_verification_codes",
        "DROP TABLE IF EXISTS flowsignal_password_reset_codes",
        "DROP TABLE IF EXISTS users",
        "DROP TABLE IF EXISTS deriv_binary_demo_settings",
        "DROP TABLE IF EXISTS deriv_v5_demo_executions",
        "DROP TABLE IF EXISTS broker_integration_test_submissions",
        "DROP TABLE IF EXISTS playing_with_neon",
    ]
