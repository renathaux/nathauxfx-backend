from __future__ import annotations

import os
from datetime import datetime, timezone, timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Query
from pydantic import BaseModel

from personal_edition.auth import require_owner
from personal_edition.strategy import PERSONAL_STRATEGY_ID, descriptor, strategy_definition
from services import active_strategy_config_service as active


router = APIRouter(tags=["personal-edition"])


@router.get("/personal/health")
def personal_health():
    return {"ok": True, "personal_edition": True, "version": "38.5.0"}


def _personal_recovery_snapshot() -> dict:
    runtime = _personal_recovery_runtime()
    if runtime is None:
        return {
            "status": "NOT_STARTED",
            "reason": "PERSONAL_RECOVERY_V1_NOT_STARTED",
            "entry_authorized": False,
            "account": None,
        }
    outcome = runtime.result()
    return {
        "status": outcome.status,
        "reason": outcome.reason,
        "entry_authorized": outcome.entry_authorized,
        "account": outcome.account,
    }


@router.get("/health-check")
def personal_health_check():
    """Safe liveness/readiness view for the personal runtime.

    It deliberately does not call the legacy account synchronizer. Broker
    observations, when enabled, are performed by Personal Recovery V1 during
    startup and exposed as a read-only snapshot here.
    """
    import api
    recovery = _personal_recovery_snapshot()
    database = {}
    try:
        database = api.database_runtime_status()
    except Exception as exc:
        database = {"connected": False, "error_type": type(exc).__name__}
    account = recovery.get("account") or {}
    return {
        "ok": bool(database.get("connected")),
        "backend_online": True,
        "personal_edition": True,
        "personal_recovery": recovery,
        "ctrader_auth_status": "connected" if account else "read_only",
        "active_account": account.get("account_id"),
        "data_source_status": os.getenv("MARKET_DATA_SOURCE", "ctrader"),
        "auto_trade_status": {"live": False, "paper": False},
        "database": database,
        "read_only": not bool(recovery.get("entry_authorized")),
    }


@router.get("/ctrader/status")
@router.get("/ctrader-status")
def personal_ctrader_status():
    """Return the last bounded broker observation without legacy token lookup."""
    import api
    recovery = _personal_recovery_snapshot()
    account = recovery.get("account") or {}
    return {
        "connected": bool(account),
        "auth_ok": bool(account),
        "account_found": bool(account),
        "execution_ready": False,
        "degraded": recovery.get("status") != "MANAGEMENT_READY",
        "reason": recovery.get("reason") or "personal recovery observation",
        "account_id": account.get("account_id"),
        "active_account_id": account.get("account_id"),
        "authorized_account_ids": [account.get("account_id")] if account.get("account_id") else [],
        "selected_account_source": "personal_recovery_v1" if account else None,
        "is_active_account_authorized": bool(account),
        "live_positions_count": len(account.get("positions") or []),
        "snapshot_source": "personal_recovery_v1",
        "personal_recovery": recovery,
        "auto_enabled": bool(getattr(api, "LIVE_AUTO_TRADE_ENABLED", {}).get("enabled", False)),
        "read_only": True,
    }


@router.get("/live-prices")
def personal_live_prices():
    """Read fresh quotes through the personal fixed-account reader only."""
    runtime = _personal_recovery_runtime()
    result = {}
    reason = None
    if runtime is not None:
        try:
            result = dict(runtime.quotes())
        except Exception as exc:
            reason = getattr(exc, "code", None) or type(exc).__name__
    prices = result.get("quotes") if isinstance(result, dict) else {}
    if not isinstance(prices, dict):
        prices = {}
    return {
        "live_prices": prices,
        "live_price_health": "OK" if prices else "UNAVAILABLE",
        "live_price_last_update": result.get("observed_at") if isinstance(result, dict) else None,
        "read_only": True,
        "stream_started": False,
        "reason": reason or (None if prices else "PERSONAL_RECOVERY_QUARANTINED"),
        "source": "personal_recovery_v1",
    }


@router.get("/panel-data")
@router.get("/dashboard-feed")
def personal_panel_data():
    """Serve a display-only dashboard snapshot without legacy recovery guards."""
    import copy
    import api

    data = copy.deepcopy(api.PANEL_CACHE.get("data") or api.default_panel())
    if not isinstance(data, dict):
        data = api.default_panel()
    quote_result = personal_live_prices()
    prices = quote_result.get("live_prices") or {}
    for symbol in ("EURUSD", "XAUUSD"):
        plan = data.setdefault(symbol, {})
        quote = prices.get(symbol) or {}
        if isinstance(quote, dict):
            bid, ask = quote.get("bid"), quote.get("ask")
            try:
                if bid is not None and ask is not None:
                    plan["bid"], plan["ask"] = float(bid), float(ask)
                    plan["price"] = (float(bid) + float(ask)) / 2.0
                    plan["price_source"] = "PERSONAL_RECOVERY_V1"
                    plan["live_price_available"] = True
            except (TypeError, ValueError):
                pass
        plan.setdefault("signal", "WAIT")
        plan.setdefault("signal_text", "WAIT (personal read-only runtime)")
        plan.setdefault("market_condition", "DISPLAY_ONLY")
    try:
        from services.indicator_candle_display_reader import load_closed_indicator_candles
        recovery = _personal_recovery_snapshot()
        account = recovery.get("account") or {}
        account_id = account.get("account_id")
        environment = str(account.get("environment") or "demo").upper()
        stream_scope = f"CTRADER:{environment}:{account_id}" if account_id else None
        frames = load_closed_indicator_candles(
            ["EURUSD", "XAUUSD"], ["5m", "15m", "1h"], limit=500,
            stream_scope=stream_scope,
        )
        candles = {}
        for symbol, symbol_frames in (frames or {}).items():
            candles[symbol] = {}
            for timeframe, frame in (symbol_frames or {}).items():
                rows = []
                for stamp, row in frame.tail(500).iterrows():
                    rows.append({
                        "timestamp": stamp.isoformat().replace("+00:00", "Z"),
                        "open": float(row["Open"]), "high": float(row["High"]),
                        "low": float(row["Low"]), "close": float(row["Close"]),
                    })
                candles[symbol][timeframe] = rows
        if candles:
            data["candles"] = candles
    except Exception:
        # Historical display is best-effort; never turn a read-only dashboard
        # into an execution or authentication failure.
        pass
    data["_meta"] = {
        "personal_edition": True,
        "read_only": True,
        "auto_trading": False,
        "quote_source": quote_result.get("source"),
        "quote_health": quote_result.get("live_price_health"),
    }
    return data


@router.get("/chart/live-ticks")
def personal_chart_live_ticks():
    """Display-only chart quote snapshot owned by Personal Recovery V1."""
    result = personal_live_prices()
    return {
        "ok": True,
        "source": result.get("source", "personal_recovery_v1"),
        "live_prices": result.get("live_prices", {}),
        "live_price_health": result.get("live_price_health"),
        "live_price_last_update": result.get("live_price_last_update"),
        "read_only": True,
        "stream_started": False,
    }


@router.get("/chart/candles-history")
def personal_chart_candle_history(
    request: Request,
    symbol: str = Query(...),
    timeframe: str = Query(...),
    days: int = Query(default=62, ge=1, le=62),
    end: datetime | None = Query(default=None),
):
    """Bounded closed-candle view through the fixed personal broker reader."""
    runtime = _personal_recovery_runtime()
    if runtime is None:
        raise HTTPException(status_code=503, detail="PERSONAL_RECOVERY_V1_NOT_READY")
    normalized_symbol = str(symbol or "").strip().upper().replace("/", "")
    normalized_timeframe = str(timeframe or "").strip().lower()
    if normalized_symbol not in {"EURUSD", "XAUUSD"}:
        raise HTTPException(status_code=422, detail="symbol must be EURUSD or XAUUSD")
    minutes = {"5m": 5, "15m": 15, "1h": 60}.get(normalized_timeframe)
    if minutes is None:
        raise HTTPException(status_code=422, detail="timeframe must be 5m, 15m, or 1h")
    now = datetime.now(timezone.utc)
    end_utc = end.astimezone(timezone.utc) if end is not None and end.tzinfo else (end.replace(tzinfo=timezone.utc) if end is not None else now)
    end_utc = min(end_utc, now)
    start_utc = end_utc - timedelta(days=days)
    try:
        frame = runtime.historical_candles(normalized_symbol, normalized_timeframe, start_utc, end_utc)
    except Exception as exc:
        code = getattr(exc, "code", None) or "RECOVERY_BROKER_READ_FAILED"
        raise HTTPException(status_code=503, detail=code) from None
    candles = []
    for stamp, row in frame.iterrows():
        stamp = stamp.to_pydatetime() if hasattr(stamp, "to_pydatetime") else stamp
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        stamp = stamp.astimezone(timezone.utc)
        if stamp + timedelta(minutes=minutes) > end_utc:
            continue
        candles.append({
            "timestamp": stamp.isoformat().replace("+00:00", "Z"),
            "open": float(row["Open"]), "high": float(row["High"]),
            "low": float(row["Low"]), "close": float(row["Close"]),
            **({"volume": float(row["Volume"])} if "Volume" in row.index else {}),
        })
    return {
        "symbol": normalized_symbol, "timeframe": normalized_timeframe,
        "days": days,
        "start_utc": start_utc.isoformat().replace("+00:00", "Z"),
        "end_utc": end_utc.isoformat().replace("+00:00", "Z"),
        "closed_only": True, "read_only": True, "count": len(candles),
        "candles": candles,
    }


@router.get("/chart/candles-window", include_in_schema=False)
def personal_chart_candle_window(
    symbol: str = Query(...),
    timeframe: str = Query(default="1m"),
    start: datetime = Query(...),
    end: datetime = Query(...),
):
    """Tightly bounded observation-only candle window."""
    if str(timeframe or "").lower() != "1m":
        raise HTTPException(status_code=422, detail="research window supports 1m only")
    # The personal reader intentionally supports strategy timeframes only;
    # retain the route but fail closed rather than invoking legacy checkpoint
    # state for an uncertified M1 stream.
    raise HTTPException(status_code=503, detail="PERSONAL_M1_HISTORY_NOT_CERTIFIED")


def _personal_recovery_runtime():
    import api
    return getattr(api, "_personal_recovery_runtime", None)


@router.get("/personal/recovery-status")
def personal_recovery_status(request: Request):
    require_owner(request)
    runtime = _personal_recovery_runtime()
    if runtime is None:
        return {
            "ok": True, "mode": "personal-recovery-v1", "status": "DISABLED",
            "reason": "PERSONAL_RECOVERY_V1_DISABLED", "entry_authorized": False,
            "auto_enabled": False, "account": None,
        }
    outcome = runtime.result()
    return {
        "ok": True, "mode": "personal-recovery-v1", "status": outcome.status,
        "reason": outcome.reason, "receipt_hash": outcome.receipt_hash,
        "entry_authorized": outcome.entry_authorized,
        "auto_enabled": False,
        "account": outcome.account,
    }


@router.post("/personal/recovery-authorize")
def personal_recovery_authorize(request: Request):
    require_owner(request, csrf=True)
    runtime = _personal_recovery_runtime()
    if runtime is None:
        raise HTTPException(status_code=423, detail="PERSONAL_RECOVERY_V1_DISABLED")
    try:
        runtime.authorize_entries(owner_authorized=True)
    except Exception as exc:
        detail = getattr(exc, "code", "RECOVERY_NOT_READY")
        raise HTTPException(status_code=423, detail=detail) from exc
    return {"ok": True, "entry_authorized": True, "auto_enabled": False}


@router.get("/personal/status")
def personal_status(request: Request):
    require_owner(request)
    import api
    return {
        "ok": True,
        "personal_edition": True,
        "symbols": ["EURUSD", "XAUUSD"],
        "strategy": descriptor(),
        "auto_enabled": bool(getattr(api, "LIVE_AUTO_TRADE_ENABLED", {}).get("enabled", False)),
        "account": {
            "account_id": getattr(api, "LIVE_ACCOUNT_STATE", {}).get("account_id"),
            "environment": getattr(api, "LIVE_ACCOUNT_STATE", {}).get("mode"),
            "connected": bool(getattr(api, "LIVE_ACCOUNT_STATE", {}).get("connected")),
        },
    }


@router.get("/personal/accounts")
def personal_accounts(request: Request):
    require_owner(request)
    import api
    result = api.fetch_ctrader_accounts(refresh=False)
    if not isinstance(result, dict):
        raise HTTPException(status_code=503, detail="CTRADER_ACCOUNT_LIST_UNAVAILABLE")
    return {"ok": bool(result.get("ok", True)), **result}


@router.post("/personal/select-account")
def personal_select_account(payload: dict, request: Request):
    require_owner(request, csrf=True)
    account_id = str(payload.get("account_id") or "").strip()
    if not account_id:
        raise HTTPException(status_code=422, detail="ACCOUNT_ID_REQUIRED")
    import api
    from ctrader_connector import get_active_ctrader_account_env, get_active_ctrader_account_id
    previous = (str(get_active_ctrader_account_id() or ""), str(get_active_ctrader_account_env() or ""))
    result = api.switch_ctrader_account_with_studio_management(
        account_id,
        confirmed=bool(payload.get("confirmed")),
    )
    if not result.get("ok"):
        if result.get("confirmation_required"):
            raise HTTPException(status_code=409, detail=result.get("reason"))
        raise HTTPException(status_code=423, detail=result.get("reason") or "ACCOUNT_SELECTION_FAILED")
    current = (str(get_active_ctrader_account_id() or ""), str(get_active_ctrader_account_env() or ""))
    if current != previous:
        try:
            api.live_auto_toggle({
                "enabled": False,
                "source": "personal_account_switch",
                "updated_by": "personal_owner",
            })
        except Exception as exc:
            raise HTTPException(status_code=503, detail="ACCOUNT_SWITCH_AUTO_DISABLE_FAILED") from exc
        runtime = _personal_recovery_runtime()
        if runtime is not None:
            runtime.revoke_entries(reason="ACCOUNT_SELECTION_CHANGED")
    return {"ok": True, "account": result.get("live_account"), "auto_enabled": False}


@router.get("/personal/strategy")
def personal_strategy(request: Request):
    require_owner(request)
    return {"ok": True, **descriptor()}


@router.put("/personal/strategy")
def update_personal_strategy(payload: dict, request: Request):
    require_owner(request, csrf=True)
    try:
        result = active.save_active_strategy_settings(
            payload,
            updated_by="personal_edition_owner",
        )
    except (ValueError, active.ActiveStrategyConfigError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, **descriptor(), "updated": result}


@router.get("/personal/performance")
def personal_performance(request: Request):
    require_owner(request)
    from routes.performance import PERFORMANCE_DATA_PROVIDER, build_performance_summary
    data = PERFORMANCE_DATA_PROVIDER() if PERFORMANCE_DATA_PROVIDER else {}
    return build_performance_summary(
        data.get("closed_trades"),
        monthly_trades=data.get("monthly_trades"),
        active_trades=data.get("active_trades"),
        floating_pnl=data.get("floating_pnl", 0),
    )


@router.post("/personal/manual-order")
def personal_manual_order(payload: dict, request: Request):
    """Owner/CSRF-gated manual order entry using the existing safe executor."""
    require_owner(request, csrf=True)
    import api
    return api.execute_live_order_core(dict(payload), source="personal_manual")


@router.post("/personal/close-trade")
def personal_close_trade(payload: dict, request: Request):
    require_owner(request, csrf=True)
    import api
    return api.close_live_trade(dict(payload))


@router.post("/personal/modify-trade")
def personal_modify_trade(payload: dict, request: Request):
    require_owner(request, csrf=True)
    import api
    return api.modify_live_position_levels(dict(payload))


@router.post("/personal/live-auto")
def personal_live_auto(payload: dict, request: Request):
    require_owner(request, csrf=True)
    if bool(payload.get("enabled")):
        runtime = _personal_recovery_runtime()
        if runtime is None or not runtime.can_execute:
            raise HTTPException(status_code=423, detail="PERSONAL_RECOVERY_AUTHORIZATION_REQUIRED")
        if payload.get("owner_authorized") is not True:
            raise HTTPException(status_code=423, detail="PERSONAL_OWNER_AUTHORIZATION_REQUIRED")
        import api
        mode = str(getattr(api, "LIVE_ACCOUNT_STATE", {}).get("mode") or "demo").lower()
        if mode == "live" and payload.get("live_account_confirmed") is not True:
            raise HTTPException(status_code=423, detail="LIVE_ACCOUNT_CONFIRMATION_REQUIRED")
    import api
    return api.live_auto_toggle(dict(payload))


class ReplayCandle(BaseModel):
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


class ReplayRequest(BaseModel):
    symbol: Literal["EURUSD", "XAUUSD"]
    start: datetime
    end: datetime
    candles_5m: list[ReplayCandle]
    starting_balance: float | None = None


def _account_balance() -> float | None:
    from ctrader_connector import get_ctrader_account_snapshot
    snapshot = get_ctrader_account_snapshot()
    values = []
    if isinstance(snapshot, dict):
        values.extend([snapshot.get("balance"), (snapshot.get("account") or {}).get("balance")])
    else:
        values.extend([getattr(snapshot, "balance", None), getattr(getattr(snapshot, "account", None), "balance", None)])
    for value in values:
        try:
            value = float(value)
        except (TypeError, ValueError):
            continue
        if value > 0:
            return value
    return None


@router.post("/personal/backtest")
def personal_backtest(payload: ReplayRequest, request: Request):
    require_owner(request, csrf=True)
    if payload.end <= payload.start:
        raise HTTPException(status_code=422, detail="end must be after start")
    if not payload.candles_5m:
        raise HTTPException(status_code=409, detail="CLOSED_CANDLE_REPLAY_REQUIRED")
    if len(payload.candles_5m) > 25000:
        raise HTTPException(status_code=413, detail="REPLAY_HISTORY_LIMIT_EXCEEDED")
    balance = _account_balance()
    if balance is None and os.getenv("PERSONAL_EDITION_ALLOW_TEST_BALANCE") == "1":
        balance = float(payload.starting_balance or 0)
    if balance is None or balance <= 0:
        raise HTTPException(status_code=409, detail="SELECTED_ACCOUNT_BALANCE_UNAVAILABLE")
    try:
        from services.strategy_simulator import run_simulation
        from services.strategy_simulator_static_data import build_static_market_bundle
        from ctrader_account_context import pinned_account
        with pinned_account() as identity:
            bundle = build_static_market_bundle(payload.candles_5m, payload.start, payload.end)
            result = run_simulation(
                strategy_definition(),
                bundle,
                payload.symbol,
                balance,
                include_replay=True,
                evaluation_start=payload.start,
                evaluation_end=payload.end,
            )
            scope = identity.scope
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"PERSONAL_BACKTEST_UNAVAILABLE: {type(exc).__name__}") from exc
    return {
        "ok": True,
        "personal_edition": True,
        "strategy_id": PERSONAL_STRATEGY_ID,
        "strategy_source_hash": descriptor()["source_hash"],
        "symbol": payload.symbol,
        "account_scope": scope,
        "history_source": "STATIC_CLOSED_CANDLE_REPLAY",
        "live_trading_enabled": False,
        **result,
    }

