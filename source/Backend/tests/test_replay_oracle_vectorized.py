from __future__ import annotations

import numpy as np
import pandas as pd

from services.strategy_lab.execution_oracle import InstrumentSpec, resolve_ohlc_candle, prepare_fill
from services.strategy_lab.replay_engine import _attach_oracle_ledger, _oracle_frame


def test_vectorized_oracle_matches_closed_candle_first_touch_for_both_sides():
    index = pd.date_range("2026-01-01", periods=100, freq="5min", tz="UTC")
    frame = pd.DataFrame(
        {
            "Open": 1.1,
            "High": np.linspace(1.101, 1.11, len(index)),
            "Low": np.linspace(1.099, 1.09, len(index)),
            "Close": 1.1,
        },
        index=index,
    )
    spec = InstrumentSpec("EURUSD", 0.00001, 5, 100000, volume_step=0.01)
    settings = {
        "broker_instrument_spec": spec.__dict__,
        "starting_balance": 10000,
        "risk_per_trade_percent": 1,
        "execution_costs": {},
    }
    end = index[-1] + pd.Timedelta(minutes=5)
    oracle = _oracle_frame(frame)
    for side, stop, target in (("BUY", 1.095, 1.105), ("SELL", 1.105, 1.095)):
        fill = prepare_fill(
            side=side, balance=10000, risk_percent=1, entry=1.1,
            stop=stop, target=target, spec=spec,
        )
        expected = None
        entry_time = pd.Timestamp("2026-01-01 00:17:00", tz="UTC")
        for stamp, candle in frame.iterrows():
            close_time = stamp + pd.Timedelta(minutes=5)
            if close_time <= entry_time or close_time > end:
                continue
            outcome = resolve_ohlc_candle(fill, {"high": candle.High, "low": candle.Low})
            if outcome["result"] != "OPEN":
                expected = (close_time.isoformat(), outcome["result"])
                break
        trade = {
            "entry_timestamp": entry_time.isoformat(),
            "entry": 1.1, "sl": stop, "tp2": target, "side": side,
        }
        _attach_oracle_ledger(trade, frame, settings, end, "EURUSD", oracle_frame=oracle)
        first = trade["execution_oracle"]["first_touch"]
        assert (first["timestamp"], first["result"]) == expected

