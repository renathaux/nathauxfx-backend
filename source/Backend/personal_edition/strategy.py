"""One version-controlled strategy contract for the personal application.

The first personal release deliberately reuses the already verified V3B
execution profile.  This module owns the identity and permitted parameter
surface; it does not create, clone, activate, or delete user strategies.
"""
from __future__ import annotations

import hashlib
import json

from services import active_strategy_config_service as active


PERSONAL_STRATEGY_ID = "nathauxfx-personal-v1"
PERSONAL_STRATEGY_VERSION = "V38-V3B"


def strategy_definition() -> dict:
    """Return the canonical simulator definition for the one active strategy."""
    return {
        "schema_version": 1,
        "symbols": ["EURUSD", "XAUUSD"],
        "trading_timeframe": "5m",
        "structure_timeframe": "5m",
        "trend": {"timeframe": None, "methods": []},
        "structure": {
            "trigger": "BOS_CHOCH",
            "break_validation": ["CLOSE_BEYOND", "MIN_BODY_PERCENT"],
            "minimum_body_percent": 50.0,
            "minimum_distance_pips": None,
        },
        "confirmation": {
            "max_setup_age_bars": 3,
            "rules": ["NEXT_SAME_DIRECTION"],
            "minimum_body_percent": None,
        },
        "entry": {
            "method": "CONFIRMATION_CLOSE",
            "remember_bos_on_confirmation_failure": False,
        },
        "stop_loss": {
            "distance_filter": {
                "enabled": False,
                "mode": "PERCENT_ENTRY",
                "minimum": None,
                "maximum": None,
            },
            "method": "LAST_SWING",
            "buffer_pips": 5.0,
            "fixed_distance": None,
        },
        "tp1": {
            "enabled": False,
            "target_r": None,
            "target_basis": "SL_DISTANCE",
            "close_percent": None,
            "protection_r": None,
            "protection_mode": "FIXED",
            "protection_trigger_method": "CANDLE_CLOSE",
            "protection_steps": [],
        },
        "tp2": {"method": "FIXED_R", "value": 1.90},
        "risk": {
            "method": "PERCENT_BALANCE",
            "value": 1.0,
            "max_concurrent_positions": 1,
            "max_combined_open_risk_percent": 1.0,
        },
        "fundamentals": {"mode": "BLOCK_OPPOSITE"},
        "session_filter": {"enabled": False, "timezone": "UTC", "blocked_start": "17:00", "blocked_end": "20:00"},
        "seasonal_filter": {"enabled": False, "timezone": "UTC", "blocked_start": "12-01", "blocked_end": "12-15"},
    }


def source_hash() -> str:
    canonical = json.dumps(strategy_definition(), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def descriptor() -> dict:
    settings = active.get_active_strategy_settings()
    return {
        "strategy_id": PERSONAL_STRATEGY_ID,
        "version": PERSONAL_STRATEGY_VERSION,
        "source_hash": source_hash(),
        "profile": settings.get("profile"),
        "fixed_rules": settings.get("fixed_rules") or {},
        "parameters": settings.get("current") or active.defaults(),
        "editable_parameters": list(active.FIELD_DEFINITIONS),
        "creation_api": False,
        "clone_api": False,
        "delete_api": False,
    }

