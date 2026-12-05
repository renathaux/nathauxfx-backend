"""Opt-in numerical integrity contracts; legacy strategy execution stays unchanged."""
import pandas as pd
import pytest
from services.strategy_simulator import VirtualTrade, resolve_virtual_trade, simulation_metrics


def make_trade(side="BUY", **kwargs):
    return VirtualTrade("integrity", pd.Timestamp("2026-01-01T00:00Z"), 100,
                        90 if side == "BUY" else 110, None,
                        120 if side == "BUY" else 80, side, 100, **kwargs)


def candle(open_, high, low, close):
    return dict(timestamp="2026-01-02T00:00Z", open=open_, high=high, low=low, close=close)


def test_drawdown_uses_each_contemporaneous_peak():
    rows = [dict(resolved=True, pnl_dollars=x) for x in [-20, 120]]
    assert simulation_metrics(100, rows)["max_drawdown_percent"] == 20
    # Largest dollar drawdown and largest percentage drawdown may differ.
    rows += [dict(resolved=True, pnl_dollars=-30)]
    metrics = simulation_metrics(100, rows)
    assert metrics["max_drawdown_dollars"] == 30
    assert metrics["max_drawdown_percent"] == 20


@pytest.mark.parametrize("side,bar", [("BUY", candle(80, 125, 75, 100)),
                                      ("SELL", candle(120, 125, 75, 100))])
def test_stop_gap_fills_at_open_before_later_target_touch(side, bar):
    result = resolve_virtual_trade(make_trade(side), bar, execution_model="integrity_v2")
    assert result["r"] == -2
    assert result["exit_price"] == bar["open"]
    assert result["outcome"] == "SL"


def test_legacy_gap_semantics_preserved():
    result = resolve_virtual_trade(make_trade(), candle(80, 85, 75, 82))
    assert result["r"] == -1


@pytest.mark.parametrize("side,bar", [("BUY", candle(125, 130, 85, 100)),
                                      ("SELL", candle(75, 115, 70, 100))])
def test_target_at_open_precedes_later_stop_touch(side, bar):
    result = resolve_virtual_trade(make_trade(side), bar, execution_model="integrity_v2")
    assert result["r"] == 2  # conservative limit fill, no favorable gap windfall
    assert result["outcome"] == "TP2"


def test_intrabar_unknown_path_stays_ambiguous():
    result = resolve_virtual_trade(make_trade(), candle(100, 125, 85, 100), execution_model="integrity_v2")
    assert result["resolved"] is False
    assert result["outcome"] == "AMBIGUOUS_INTRABAR"


@pytest.mark.parametrize("side,protected,bar", [("BUY", 104, candle(95, 125, 90, 100)),
                                               ("SELL", 96, candle(105, 110, 75, 100))])
def test_gap_through_existing_protection_preserves_partial_realization(side, protected, bar):
    trade = make_trade(side, tp1_hit=True, protected_sl=protected,
                       remaining_fraction=.5, realized_r=.5)
    result = resolve_virtual_trade(trade, bar, execution_model="integrity_v2")
    assert result["outcome"] == "PROTECTED_SL"
    assert result["r"] == .25


def test_unknown_execution_version_rejected():
    with pytest.raises(ValueError, match="EXECUTION_MODEL"):
        resolve_virtual_trade(make_trade(), candle(100, 105, 95, 101), execution_model="typo")


def test_historical_decoder_fixed_wire_scale_and_rounding():
    from services.ctrader_historical_decoder import decode_historical_trendbars
    raw = [dict(utcTimestampInMinutes=28928160, low=195012345,
                deltaOpen=106, deltaHigh=2000, deltaClose=904, volume=5)]
    frame = decode_historical_trendbars(raw, digits=2)
    assert frame.iloc[0].to_dict() == dict(Open=1950.12, High=1950.14, Low=1950.12, Close=1950.13, Volume=5)
    assert frame.index[0] == pd.to_datetime(28928160, unit="m", utc=True)
    forex = [dict(utcTimestampInMinutes=28928160, low=110000,
                  deltaOpen=10, deltaHigh=20, deltaClose=15)]
    assert decode_historical_trendbars(forex, digits=4).iloc[0].Low == 1.1
    assert decode_historical_trendbars(raw, digits=3).iloc[0].Low == 1950.123


@pytest.mark.parametrize("patch", [dict(low=-1), dict(low=1.2), dict(deltaOpen=-1),
    dict(deltaHigh=1), dict(deltaClose=float("nan")), dict(utcTimestampInMinutes="oops"), dict(volume=-1)])
def test_historical_decoder_rejects_invalid_raw(patch):
    from services.ctrader_historical_decoder import decode_historical_trendbars
    row = dict(utcTimestampInMinutes=28928160, low=110000, deltaOpen=10, deltaHigh=20, deltaClose=15)
    row.update(patch)
    with pytest.raises(ValueError):
        decode_historical_trendbars([row], digits=5)


def test_new_fixed_protection_same_bar_reversal_is_unknown():
    trade = make_trade(tp1_close_fraction=.5, protection_r=.4)
    trade.tp1 = 110
    result = resolve_virtual_trade(trade, candle(100, 115, 99, 112), execution_model="integrity_v2")
    assert result["outcome"] == "AMBIGUOUS_INTRABAR"


def test_tp1_known_at_open_then_protected_stop_is_resolved():
    trade = make_trade(tp1_close_fraction=.5, protection_r=.4)
    trade.tp1 = 110
    result = resolve_virtual_trade(trade, candle(111, 115, 99, 102), execution_model="integrity_v2")
    assert result["outcome"] == "PROTECTED_SL"
    assert result["r"] == pytest.approx(.7)


def test_open_gap_across_full_tp1_reports_first_limit_exit():
    trade = make_trade(tp1_close_fraction=1)
    trade.tp1 = 110
    result = resolve_virtual_trade(trade, candle(125, 130, 99, 120), execution_model="integrity_v2")
    assert result["outcome"] == "TP1_FULL"
    assert result["exit_price"] == 110
    assert result["r"] == 1

def test_historical_decoder_rejects_nonpositive_prices_after_rounding():
    from services.ctrader_historical_decoder import decode_historical_trendbars
    with pytest.raises(ValueError, match='PRICE'):
        decode_historical_trendbars([dict(utcTimestampInMinutes=29000000,low=0,deltaOpen=0,deltaHigh=0,deltaClose=0)],digits=5)
