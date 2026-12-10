"""Durable Neon-backed V38.10 research archive reader.

The archive is written once by the staging admission job and read without
mutation by charts and replay.  M15/H1 are derived only from complete M5
groups, using the same gap-quarantine rules as the file archive.
"""
from __future__ import annotations

from datetime import datetime

import pandas as pd
from sqlalchemy import text

from db import SessionLocal
from services.research_historical_archive import derive_from_m5, normalize_symbol, normalize_timeframe


def _empty_frame():
    frame = pd.DataFrame(columns=["Open", "High", "Low", "Close", "Volume"])
    frame.index = pd.DatetimeIndex([], tz="UTC", name="Datetime")
    return frame


def load_db_archive(symbol: str, timeframe: str, start: datetime, end: datetime, *, session_factory=SessionLocal):
    """Read a bounded admitted archive slice from Neon; never fills gaps."""
    symbol = normalize_symbol(symbol)
    timeframe = normalize_timeframe(timeframe)
    query_timeframe = "5m" if timeframe != "5m" else timeframe
    sql = text(
        """
        SELECT candle_timestamp, open_price, high_price, low_price, close_price,
               COALESCE(volume, 0.0) AS volume
        FROM research_archive_candles_v389
        WHERE symbol = :symbol AND timeframe = :timeframe
          AND candle_timestamp >= :start_ts AND candle_timestamp <= :end_ts
        ORDER BY candle_timestamp
        """
    )
    with session_factory() as session:
        rows = session.execute(
            sql,
            {"symbol": symbol, "timeframe": query_timeframe, "start_ts": start, "end_ts": end},
        ).mappings().all()
    if not rows:
        return _empty_frame()
    frame = pd.DataFrame(
        {
            "Open": [float(row["open_price"]) for row in rows],
            "High": [float(row["high_price"]) for row in rows],
            "Low": [float(row["low_price"]) for row in rows],
            "Close": [float(row["close_price"]) for row in rows],
            "Volume": [float(row["volume"]) for row in rows],
        },
        index=pd.to_datetime([row["candle_timestamp"] for row in rows], utc=True),
    )
    frame.index.name = "Datetime"
    if timeframe == "5m":
        return frame
    derived, _ = derive_from_m5(frame, timeframe)
    return derived


def db_archive_coverage(symbol: str, timeframe: str, *, session_factory=SessionLocal):
    """Return durable coverage metadata without treating gaps as continuity."""
    symbol = normalize_symbol(symbol)
    timeframe = normalize_timeframe(timeframe)
    sql = text(
        """
        SELECT count(*) AS rows, min(candle_timestamp) AS first_ts,
               max(candle_timestamp) AS last_ts
        FROM research_archive_candles_v389
        WHERE symbol = :symbol AND timeframe = '5m'
        """
    )
    with session_factory() as session:
        row = session.execute(sql, {"symbol": symbol}).mappings().one()
    if timeframe == "5m":
        return {
            "rows": int(row["rows"] or 0),
            "first": row["first_ts"].isoformat() if row["first_ts"] else None,
            "last": row["last_ts"].isoformat() if row["last_ts"] else None,
            "derived_from_m5": False,
        }
    # Count complete derived groups in the requested timeframe.  The full
    # archive is bounded and this diagnostic is intentionally read-only.
    start, end = row["first_ts"], row["last_ts"]
    derived = load_db_archive(symbol, timeframe, start, end, session_factory=session_factory)
    return {
        "rows": int(len(derived)),
        "first": derived.index[0].isoformat() if not derived.empty else None,
        "last": derived.index[-1].isoformat() if not derived.empty else None,
        "derived_from_m5": True,
    }
