from __future__ import annotations

import pandas as pd

from services.strategy_lab.execution_oracle import (
    InstrumentSpec,
    CostModel,
    prepare_fill,
    resolve_trade_path,
)


def _candle(ts, *, open_price, high, low):
    return {
        "timestamp": ts,
        "close_time": ts,
        "open": open_price,
        "high": high,
        "low": low,
    }


def test_tp2_oracle_reports_strategy_two_r_not_hardcoded_one_r():
    trade = {
        "side": "BUY", "entry": 1.11950, "sl": 1.11798,
        "tp1": 1.12193, "tp2": 1.12254, "protected_sl": 1.12102,
    }
    outcome = resolve_trade_path(trade, [
        _candle("2026-01-01T00:00:00Z", open_price=1.1211, high=1.12195, low=1.12105),
        _candle("2026-01-01T00:05:00Z", open_price=1.12195, high=1.12254, low=1.1218),
    ])
    assert outcome["result"] == "FULL_TP2_WIN"
    assert abs(outcome["realized_r"] - 2.0) < 1e-9


def test_tp1_then_protected_stop_and_same_candle_are_handled():
    trade = {
        "side": "BUY", "entry": 1.1000, "sl": 1.0990,
        "tp1": 1.1010, "tp2": 1.1020, "protected_sl": 1.1005,
    }
    outcome = resolve_trade_path(trade, [
        _candle("2026-01-01T00:00:00Z", open_price=1.1006, high=1.1010, low=1.1006),
        _candle("2026-01-01T00:05:00Z", open_price=1.1010, high=1.1012, low=1.1000),
    ])
    assert outcome["result"] == "PROTECTED_WIN"
    assert abs(outcome["realized_r"] - 0.5) < 1e-9

    ambiguous = resolve_trade_path(trade, [
        _candle("2026-01-01T00:00:00Z", open_price=1.1000, high=1.1011, low=1.0990),
    ])
    assert ambiguous["result"] == "AMBIGUOUS_INTRABAR"
    assert ambiguous["realized_r"] is None


def test_costs_reduce_quantity_and_stay_inside_risk_budget():
    spec = InstrumentSpec("EURUSD", 0.00001, 5, 100000, volume_step=0.01)
    no_cost = prepare_fill(
        side="BUY", balance=10000, risk_percent=1, entry=1.1,
        stop=1.095, target=1.11, spec=spec, costs=CostModel(),
    )
    stressed = prepare_fill(
        side="BUY", balance=10000, risk_percent=1, entry=1.1,
        stop=1.095, target=1.11, spec=spec,
        costs=CostModel(spread_price=0.00020, commission_per_unit=0.25),
    )
    assert stressed.quantity < no_cost.quantity
    assert stressed.risk_amount + stressed.costs <= stressed.risk_budget + 1e-9
