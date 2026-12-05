"""Pure opt-in decoder for read-only cTrader trendbar fixtures/research.

Intentionally separate from ctrader_connector.normalize_ctrader_candles and all
live ingestion. Wire prices use 1/100000 units; symbol digits only round prices.
Invalid rows fail the batch instead of silently repairing or dropping evidence.
"""
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd


def _integer(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"INVALID_TRENDBAR_{name.upper()}")
    return value


def decode_historical_trendbars(raw, *, digits):
    """Decode explicit raw integer trendbars into a UTC OHLCV DataFrame.

    Input is a list of wire-shape dictionaries with utcTimestampInMinutes, low,
    deltaOpen, deltaHigh and deltaClose. Caller supplies verified symbol digits.
    Duplicate timestamps are rejected; returned rows are in chronological order.
    """
    if isinstance(digits, bool) or not isinstance(digits, int) or not 0 <= digits <= 10:
        raise ValueError("INVALID_SYMBOL_DIGITS")
    if not isinstance(raw, list):
        raise ValueError("INVALID_TRENDBAR_BATCH")
    quantum = Decimal(1).scaleb(-digits)
    rows = []
    seen = set()
    for row in raw:
        if not isinstance(row, dict):
            raise ValueError("INVALID_TRENDBAR_ROW")
        minute = _integer(row.get("utcTimestampInMinutes"), "timestamp")
        if minute in seen:
            raise ValueError("DUPLICATE_TRENDBAR_TIMESTAMP")
        seen.add(minute)
        low = _integer(row.get("low"), "low")
        op = _integer(row.get("deltaOpen"), "deltaOpen")
        hi = _integer(row.get("deltaHigh"), "deltaHigh")
        cl = _integer(row.get("deltaClose"), "deltaClose")
        if max(op, cl) > hi:
            raise ValueError("INVALID_TRENDBAR_OHLC")
        volume = _integer(row.get("volume", 0), "volume")
        try:
            timestamp = pd.to_datetime(minute, unit="m", utc=True)
        except (ValueError, OverflowError) as exc:
            raise ValueError("INVALID_TRENDBAR_TIMESTAMP") from exc
        prices = [float((Decimal(low + delta) / Decimal(100000)).quantize(quantum, rounding=ROUND_HALF_UP))
                  for delta in (op, hi, 0, cl)]
        if any(price <= 0 for price in prices):
            raise ValueError("INVALID_TRENDBAR_PRICE")
        rows.append(dict(Datetime=timestamp, Open=prices[0], High=prices[1],
                         Low=prices[2], Close=prices[3], Volume=volume))
    return pd.DataFrame(rows, columns=["Datetime", "Open", "High", "Low", "Close", "Volume"]).set_index("Datetime").sort_index()
