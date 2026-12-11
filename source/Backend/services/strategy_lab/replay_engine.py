"""Chronological, in-memory Strategy Lab replay coordinator."""
from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import pandas as pd

from services.strategy_settings_service import defaults, get_strategy_settings
from . import production_math
from .execution_oracle import (
    CostModel,
    InstrumentSpec,
    prepare_fill,
    resolve_ohlc_candle,
)

# Keep these baseline aliases for backwards-compatible tests and callers that
# monkeypatch the Phase 1 replay seams.
from .baseline_v1 import candidates, evaluate_event, resolve_trade
from . import (
    v2_m5_quality,
    v2a_m5_quality,
    v2b_m5_quality,
    v2c_m15_quality,
    v3_m5_two_close,
    v3a_m5_bos_body_50,
    v3b_m5_frozen_candidate,
)
from .data_source import load_candles
from .metrics import summarize_r

MAX_SPAN_CALENDAR_YEARS = 5
PURE_5M_STRATEGIES = {
    "v3_m5_two_close",
    "v3a_m5_bos_body_50",
    "v3b_m5_frozen_candidate",
}
AVAILABLE_STRATEGIES = {
    "baseline_v1",
    "v2_m5_quality",
    "v2a_m5_quality_50_30",
    "v2b_m5_quality_45_35",
    "v2c_m15_quality_60_30",
    "v3_m5_two_close",
    "v3a_m5_bos_body_50",
    "v3b_m5_frozen_candidate",
}


def _utc(value):
    stamp = pd.Timestamp(value)
    return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")


def _oracle_spec(settings, symbol):
    """Build an oracle specification only from explicit broker metadata.

    Replay must not guess contract size, value-per-price-unit, commission, or
    account balance.  Missing metadata is represented as an unavailable oracle
    rather than silently producing misleading dollar results.
    """
    raw = settings.get("broker_instrument_spec") or settings.get("instrument_spec") or {}
    if not isinstance(raw, dict):
        return None, "missing_broker_instrument_spec"
    required = ("point_size", "price_decimals", "value_per_price_unit")
    if any(raw.get(key) is None for key in required):
        return None, "missing_broker_instrument_spec"
    try:
        spec = InstrumentSpec(
            symbol=str(raw.get("symbol") or symbol).upper(),
            point_size=float(raw["point_size"]),
            price_decimals=int(raw["price_decimals"]),
            value_per_price_unit=float(raw["value_per_price_unit"]),
            volume_step=(float(raw["volume_step"]) if raw.get("volume_step") is not None else None),
            min_volume=(float(raw["min_volume"]) if raw.get("min_volume") is not None else None),
            max_volume=(float(raw["max_volume"]) if raw.get("max_volume") is not None else None),
        )
        if spec.point_size <= 0 or spec.value_per_price_unit <= 0:
            raise ValueError("non-positive broker instrument specification")
        return spec, None
    except (TypeError, ValueError):
        return None, "invalid_broker_instrument_spec"


def _oracle_frame(frame5):
    """Precompute immutable arrays used by every trade's oracle check.

    The old implementation walked the complete M5 DataFrame with ``iterrows``
    for every trade.  A 31-day archive therefore became O(trades*candles)
    Python-object work and could monopolize the Render web process.  The
    oracle semantics are unchanged; only the search is vectorized and the
    timestamp bounds are made explicit.
    """
    index = pd.DatetimeIndex(frame5.index)
    if index.tz is None:
        index = index.tz_localize("UTC")
    else:
        index = index.tz_convert("UTC")
    return {
        "index": index,
        # Pandas may store UTC indexes at microsecond resolution (rather than
        # nanoseconds).  Normalize both index and bounds to the same explicit
        # unit so searchsorted remains correct across pandas versions.
        "ticks": index.to_numpy(dtype="datetime64[us]").astype("int64"),
        "high": frame5["High"].to_numpy(dtype=float, copy=False),
        "low": frame5["Low"].to_numpy(dtype=float, copy=False),
    }


def _attach_oracle_ledger(trade, frame5, settings, end, symbol, *, oracle_frame=None):
    """Attach an independent planned-fill/first-touch ledger to a trade.

    The production-parity resolver remains the strategy result.  The oracle is
    deliberately separate and reports ``unavailable`` until explicit broker
    metadata and an account balance are supplied.  It never substitutes a
    fabricated contract value or intrabar ordering.
    """
    spec, spec_reason = _oracle_spec(settings, symbol)
    balance = settings.get("starting_balance")
    risk_percent = settings.get("risk_per_trade_percent", 1.0)
    target = trade.get("tp2")
    cost_raw = settings.get("execution_costs")
    status = {
        "status": "unavailable",
        "reason": (
            spec_reason
            or ("missing_starting_balance" if balance is None else None)
            or ("missing_execution_costs" if not isinstance(cost_raw, dict) else None)
        ),
        "instrument_spec": None,
        "planned": None,
        "first_touch": None,
    }
    if spec is None or balance is None or target is None or not isinstance(cost_raw, dict):
        trade["execution_oracle"] = status
        return
    try:
        costs = CostModel(
            spread_price=float(cost_raw.get("spread_price", 0.0)),
            commission_per_unit=float(cost_raw.get("commission_per_unit", 0.0)),
            slippage_price=float(cost_raw.get("slippage_price", 0.0)),
        )
        fill = prepare_fill(
            side=trade["side"], balance=float(balance),
            risk_percent=float(risk_percent), entry=float(trade["entry"]),
            stop=float(trade["sl"]), target=float(target), spec=spec, costs=costs,
        )
        status.update({
            "status": "planned",
            "reason": None,
            "instrument_spec": {
                "symbol": spec.symbol, "point_size": spec.point_size,
                "price_decimals": spec.price_decimals,
                "value_per_price_unit": spec.value_per_price_unit,
                "volume_step": spec.volume_step,
                "min_volume": spec.min_volume,
                "max_volume": spec.max_volume,
            },
            "planned": {
                "quantity": fill.quantity, "risk_amount": fill.risk_amount,
                "planned_reward": fill.planned_reward, "costs": fill.costs,
                "planned_rr": fill.planned_reward / fill.risk_amount,
            },
        })
        oracle_frame = oracle_frame or _oracle_frame(frame5)
        entry_time = pd.Timestamp(trade["entry_timestamp"])
        if entry_time.tzinfo is None:
            entry_time = entry_time.tz_localize("UTC")
        else:
            entry_time = entry_time.tz_convert("UTC")
        end_stamp = _utc(end)
        # Existing semantics consider a candle only when its close is after
        # entry and no later than the replay end.  ``side='right'`` excludes a
        # candle whose close is exactly the entry timestamp and includes one
        # whose close is exactly the end timestamp.
        start_tick = np.datetime64((entry_time - pd.Timedelta(minutes=5)).to_datetime64(), "us").astype("int64")
        end_tick = np.datetime64((end_stamp - pd.Timedelta(minutes=5)).to_datetime64(), "us").astype("int64")
        start = int(np.searchsorted(oracle_frame["ticks"], start_tick, side="right"))
        stop = int(np.searchsorted(oracle_frame["ticks"], end_tick, side="right"))
        if stop > start:
            highs = oracle_frame["high"][start:stop]
            lows = oracle_frame["low"][start:stop]
            if fill.side == "BUY":
                stop_hit = lows <= fill.stop
                target_hit = highs >= fill.target
            else:
                stop_hit = highs >= fill.stop
                target_hit = lows <= fill.target
            hit = stop_hit | target_hit
            positions = np.flatnonzero(hit)
            if positions.size:
                offset = int(positions[0])
                first_index = start + offset
                both = bool(stop_hit[offset] and target_hit[offset])
                if both:
                    outcome = {"result": "AMBIGUOUS_INTRABAR", "exit_price": None, "realized_r": None}
                elif bool(target_hit[offset]):
                    outcome = {"result": "TP", "exit_price": fill.target, "realized_r": 1.0}
                else:
                    outcome = {"result": "SL", "exit_price": fill.stop, "realized_r": -1.0}
                close_time = oracle_frame["index"][first_index] + pd.Timedelta(minutes=5)
                status["first_touch"] = {"timestamp": close_time.isoformat(), **outcome}
    except (TypeError, ValueError, KeyError) as exc:
        status.update({"status": "unavailable", "reason": f"oracle_input_invalid:{type(exc).__name__}"})
    trade["execution_oracle"] = status


def _strategy_engine(strategy):
    if strategy == "baseline_v1":
        return candidates, evaluate_event, resolve_trade
    engines = {
        "v2_m5_quality": v2_m5_quality,
        "v2a_m5_quality_50_30": v2a_m5_quality,
        "v2b_m5_quality_45_35": v2b_m5_quality,
        "v2c_m15_quality_60_30": v2c_m15_quality,
        "v3_m5_two_close": v3_m5_two_close,
        "v3a_m5_bos_body_50": v3a_m5_bos_body_50,
        "v3b_m5_frozen_candidate": v3b_m5_frozen_candidate,
    }
    module = engines.get(strategy)
    if module is None:
        raise ValueError(f"unsupported Strategy Lab strategy: {strategy}")
    return module.candidates, module.evaluate_event, module.resolve_trade


def _strategy_parameters(strategy):
    if strategy == "v2_m5_quality":
        return {
            "m5_minimum_body_ratio": v2_m5_quality.MIN_BODY_RATIO,
            "m5_maximum_close_side_wick_ratio": v2_m5_quality.MAX_CLOSE_SIDE_WICK_RATIO,
        }
    if strategy == "v2a_m5_quality_50_30":
        return {
            "m5_minimum_body_ratio": v2a_m5_quality.MIN_BODY_RATIO,
            "m5_maximum_close_side_wick_ratio": v2a_m5_quality.MAX_CLOSE_SIDE_WICK_RATIO,
        }
    if strategy == "v2b_m5_quality_45_35":
        return {
            "m5_minimum_body_ratio": v2b_m5_quality.MIN_BODY_RATIO,
            "m5_maximum_close_side_wick_ratio": v2b_m5_quality.MAX_CLOSE_SIDE_WICK_RATIO,
        }
    if strategy == "v2c_m15_quality_60_30":
        return {
            "m15_minimum_body_ratio": v2c_m15_quality.MIN_BODY_RATIO,
            "m15_maximum_close_side_wick_ratio": v2c_m15_quality.MAX_CLOSE_SIDE_WICK_RATIO,
        }
    if strategy == "v3_m5_two_close":
        return {
            "setup_timeframe": "5m",
            "confirmation_timeframe": "5m",
            "uses_15m": False,
            "event_type": "BOS",
            "confirmation": "immediate next 5m candle closes same direction and stays beyond BOS level",
            "entry_at": "second_5m_close",
        }
    if strategy == "v3a_m5_bos_body_50":
        return {
            "setup_timeframe": "5m",
            "confirmation_timeframe": "5m",
            "uses_15m": False,
            "event_type": "BOS",
            "minimum_bos_body_ratio": v3a_m5_bos_body_50.MIN_BOS_BODY_RATIO,
            "confirmation": "immediate next 5m candle closes same direction and stays beyond BOS level",
            "entry_at": "second_5m_close",
        }
    if strategy == "v3b_m5_frozen_candidate":
        return {
            "frozen_research_candidate": True,
            "setup_timeframe": "5m",
            "confirmation_timeframe": "5m",
            "uses_15m": False,
            "event_type": "BOS",
            "minimum_bos_body_ratio": v3b_m5_frozen_candidate.MIN_BOS_BODY_RATIO,
            "sl_buffer_points": v3b_m5_frozen_candidate.SL_BUFFER_POINTS,
            "minimum_sl_points": v3b_m5_frozen_candidate.MIN_SL_POINTS,
            "target_rr": v3b_m5_frozen_candidate.TARGET_RR,
            "protection_trigger_tp2_fraction": v3b_m5_frozen_candidate.PROTECTION_TRIGGER_TP2_FRACTION,
            "protected_stop_tp2_fraction": v3b_m5_frozen_candidate.PROTECTED_STOP_TP2_FRACTION,
            "confirmation": "immediate next 5m candle closes same direction and stays beyond BOS level",
            "entry_at": "second_5m_close",
        }
    return None


def _parity_rules(strategy):
    if strategy in PURE_5M_STRATEGIES:
        rules = [
            "5m BOS only",
            "immediate next closed 5m candle must close in the BOS direction",
            "second 5m close must remain beyond the broken BOS level",
            "entry at second 5m close",
            "no 15m structure, EMA, consolidation, or confirmation dependency",
            "event-owned 5m structural SL",
            "one active position",
            "previous-position-close freshness",
        ]
        if strategy in {"v3a_m5_bos_body_50", "v3b_m5_frozen_candidate"}:
            rules.insert(1, "5m BOS candle body must cover at least 50% of candle range")
        if strategy == "v3b_m5_frozen_candidate":
            rules.extend([
                "SL buffer fixed at 50 EURUSD points with 100-point minimum stop distance",
                "TP2 fixed at 1.90R; runtime RR settings do not alter this candidate",
                "arm protection at 70% of TP2 path (1.33R)",
                "protected stop locks 60% of TP2 path (1.14R)",
                "no partial close at protection trigger",
                "ambiguous intrabar ordering is not assumed favorable",
            ])
        else:
            rules.insert(6, "opposing valid 5m swing TP2 with replay 2R fallback")
        return rules
    return [
        "EMA 9/21 permission", "ATR/floor BOS buffer", "production consolidation gate",
        "100-point structure qualification", "exact internal two-BOS exception",
        "60-minute remembered-event window", "event-owned structural SL",
        "opposing valid 15m swing TP2 with production 2R fallback",
        "one active position", "previous-position-close freshness",
    ]


def run_replay(symbol, strategy, start, end=None, *, session_factory=None, frames=None, settings=None):
    symbol = str(symbol or "").upper().replace("/", "")
    if symbol not in {"EURUSD", "XAUUSD"} or strategy not in AVAILABLE_STRATEGIES:
        raise ValueError(
            "Strategy Lab supports the baseline strategy for EURUSD and XAUUSD"
        )
    strategy_candidates, strategy_evaluate_event, strategy_resolve_trade = _strategy_engine(strategy)
    start, end = _utc(start), _utc(end or datetime.now(timezone.utc))
    if end <= start:
        raise ValueError("replay range must be positive")
    calendar_limit = start + pd.DateOffset(years=MAX_SPAN_CALENDAR_YEARS)
    if end > calendar_limit:
        raise ValueError(f"replay range must be between 1 second and {MAX_SPAN_CALENDAR_YEARS} calendar years")
    if settings is None:
        loaded = get_strategy_settings(session_factory) if session_factory else get_strategy_settings()
        settings = {**defaults(), **(loaded.get("current", loaded) if isinstance(loaded, dict) else {})}
        settings_source = "runtime_strategy_settings"
    else:
        settings = {**defaults(), **settings}
        settings_source = "explicit_replay_settings"
    # Strategy calculations use the same symbol-specific point conversion as
    # live risk math.  Keeping the symbol in the immutable replay settings also
    # makes ledgers and independent oracles auditable.
    settings = {**settings, "symbol": symbol}

    pure_5m = strategy in PURE_5M_STRATEGIES
    if frames is None:
        kwargs = {"session_factory": session_factory} if session_factory else {}
        frame15 = pd.DataFrame()
        if not pure_5m:
            frame15 = load_candles(
                symbol, "15m", start.to_pydatetime(), end.to_pydatetime(), **kwargs
            )
        frame5 = load_candles(
            symbol, "5m", start.to_pydatetime(), end.to_pydatetime(), **kwargs
        )
    else:
        frame15, frame5 = frames

    if frame5.empty or (not pure_5m and frame15.empty):
        if pure_5m:
            raise ValueError("historical EURUSD 5m indicator candles are required")
        raise ValueError("historical EURUSD 15m and 5m indicator candles are required")

    counts = {key: 0 for key in (
        "rejected_by_structure", "rejected_by_m15_buffer", "rejected_by_ema",
        "rejected_by_consolidation", "rejected_by_m5_confirmation_expired",
        "rejected_by_m5_quality", "rejected_by_m15_quality", "rejected_by_second_5m",
        "rejected_by_5m_bos_body", "rejected_by_risk_rr", "skipped_active_trade",
        "skipped_previous_position_close_freshness",
    )}
    events, trades, trace, active, previous_close = [], [], [], None, None
    oracle_frame = _oracle_frame(frame5)
    for event, timestamp, prefix, side, leg, structure_ok, exception in strategy_candidates(
        frame15, frame5, start, end, settings
    ):
        events.append(event)
        qualification = exception.get("reason")
        if strategy not in PURE_5M_STRATEGIES and leg is not None and leg >= .001:
            qualification = "external_100_point_leg"
        event_trace = {
            "event_time": timestamp.isoformat(), "event_type": event["event_type"],
            "direction": event["direction"],
            "structural_leg_points": None if leg is None else leg / production_math.point_size_for_symbol(symbol),
            "structure_qualified": bool(structure_ok),
            "structure_qualification": qualification,
            "buffered_m15": None, "ema_allowed": None,
            "consolidation_allowed": None, "m5_confirmation_time": None,
            "risk_result": None, "entry": None, "sl": None, "tp1": None,
            "tp2": None, "rr": None, "skipped_active_position": False,
            "skipped_previous_close_freshness": False, "final_action": None,
        }
        if not structure_ok:
            counts["rejected_by_structure"] += 1
            event_trace["final_action"] = "REJECT_STRUCTURE"
            trace.append(event_trace)
            continue
        event_close_minutes = int(exception.get("event_close_minutes", 15))
        event_close = timestamp + pd.Timedelta(minutes=event_close_minutes)
        active_exit = pd.Timestamp(active["exit_timestamp"]) if active and active.get("exit_timestamp") else None
        if active and (active_exit is None or active_exit > event_close):
            counts["skipped_active_trade"] += 1
            event_trace.update(skipped_active_position=True, final_action="SKIP_ACTIVE_POSITION")
            trace.append(event_trace)
            continue
        if active_exit is not None:
            previous_close = active_exit
            active = None
        trade, rejection, event_trace = strategy_evaluate_event(
            event, timestamp, prefix, frame5, side, leg, settings, end,
            previous_close=previous_close,
        )
        if rejection:
            counts[rejection] += 1
            trace.append(event_trace)
            continue
        active = trade
        strategy_resolve_trade(active, frame5, end)
        _attach_oracle_ledger(active, frame5, settings, end, symbol, oracle_frame=oracle_frame)
        trades.append(active)
        trace.append(event_trace)

    summary = {
        "total_smc_events": len(events),
        "bos_count": sum(e["event_type"] == "BOS" for e in events),
        "choch_count": sum(e["event_type"] == "CHOCH" for e in events),
        **counts,
        "total_simulated_trades": len(trades),
        "full_tp2_wins": sum(t["result"] == "FULL_TP2_WIN" for t in trades),
        "protected_wins": sum(t["result"] == "PROTECTED_WIN" for t in trades),
        "losses": sum(t["result"] == "LOSS" for t in trades),
        "ambiguous": sum(t["result"] == "AMBIGUOUS_INTRABAR" for t in trades),
        "unresolved_open": sum(t["result"] == "UNRESOLVED_OPEN" for t in trades),
        **summarize_r(trades),
    }
    return {
        "strategy_version": strategy, "symbol": symbol,
        "start": start.isoformat(), "end": end.isoformat(),
        "candle_counts": {
            "15m": 0 if frame15.empty else int(((frame15.index+pd.Timedelta(minutes=15) >= start)&(frame15.index+pd.Timedelta(minutes=15) <= end)).sum()),
            "5m": int(((frame5.index+pd.Timedelta(minutes=5) >= start)&(frame5.index+pd.Timedelta(minutes=5) <= end)).sum()),
        },
        "summary": summary, "trades": trades, "event_trace": trace,
        "diagnostics": {
            "analysis_only": True, "isolated_in_memory_state": True,
            "data_source": "indicator_candles_read_only", "spread_slippage_included": False,
            "execution_oracle": {
                "integrated": True,
                "configured_trade_count": sum(
                    t.get("execution_oracle", {}).get("status") == "planned" for t in trades
                ),
                "unavailable_trade_count": sum(
                    t.get("execution_oracle", {}).get("status") != "planned" for t in trades
                ),
                "requires_explicit_broker_spec_and_balance": True,
            },
            "symbol_point_size": production_math.point_size_for_symbol(symbol),
            "broker_metadata_observation": settings.get("broker_metadata_observation"),
            "broker_account_currency": settings.get("broker_account_currency"),
            "future_candle_access": False,
            "settings_source": settings_source,
            "settings_used": dict(settings),
            "strategy_parameters": _strategy_parameters(strategy),
            "unsupported_or_approximated": [
                "historical spread, slippage, and tick ordering are unavailable unless explicit execution_costs and lower-timeframe data are supplied",
                "net dollar P/L is unavailable when broker_instrument_spec or starting_balance is absent",
                "runtime broker position state is represented by isolated simulated trades",
            ],
            "parity_rules": _parity_rules(strategy),
        },
    }
