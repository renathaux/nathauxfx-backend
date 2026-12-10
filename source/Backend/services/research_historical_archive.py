"""Resumable, read-only historical research archive utilities.

The live dashboard keeps a small account-scoped cache.  Research downloads
need a different lifecycle: bounded broker pages, immutable chunk manifests,
deduplication and explicit gap reporting.  This module deliberately never
fills a gap or turns a broker-closed interval into a synthetic candle.

The archive root is supplied by the caller (or ``RESEARCH_ARCHIVE_ROOT`` in
the optional HTTP worker).  Render's ephemeral filesystem is not considered a
durable archive; callers must use a persistent disk or an approved database
adapter before claiming an online five-year archive.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import math
import os
import tempfile
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterable

import pandas as pd


ARCHIVE_VERSION = "v38.8"
MAX_HISTORY_DAYS = 1825
DEFAULT_CHUNK_DAYS = 31
TIMEFRAME_MINUTES = {"5m": 5, "15m": 15, "1h": 60}
REQUIRED_COLUMNS = ("Open", "High", "Low", "Close")


def _utc(value) -> pd.Timestamp:
    stamp = pd.Timestamp(value)
    return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")


def _json_default(value):
    if isinstance(value, (datetime, pd.Timestamp)):
        return _utc(value).isoformat()
    return str(value)


def normalize_symbol(symbol: str) -> str:
    value = str(symbol or "").strip().upper().replace("/", "")
    if value not in {"EURUSD", "XAUUSD"}:
        raise ValueError("research archive supports EURUSD and XAUUSD")
    return value


def normalize_timeframe(timeframe: str) -> str:
    value = str(timeframe or "").strip().lower()
    if value not in TIMEFRAME_MINUTES:
        raise ValueError("research archive supports 5m, 15m and 1h")
    return value


def chunk_ranges(start, end, *, chunk_days: int = DEFAULT_CHUNK_DAYS):
    start = _utc(start)
    end = _utc(end)
    if end <= start:
        raise ValueError("archive end must be after start")
    if (end - start).days > MAX_HISTORY_DAYS:
        raise ValueError(f"archive range cannot exceed {MAX_HISTORY_DAYS} days")
    if not 1 <= int(chunk_days) <= 31:
        raise ValueError("chunk_days must be between 1 and 31")
    cursor = start
    span = timedelta(days=int(chunk_days))
    while cursor < end:
        boundary = min(cursor + span, end)
        yield cursor, boundary
        cursor = boundary


def _empty_frame():
    frame = pd.DataFrame(columns=[*REQUIRED_COLUMNS, "Volume"])
    frame.index = pd.DatetimeIndex([], tz="UTC", name="Datetime")
    return frame


def validate_candles(frame: pd.DataFrame, timeframe: str, *, start=None, end=None):
    """Return a clean frame and diagnostics; never interpolate missing rows."""
    timeframe = normalize_timeframe(timeframe)
    if frame is None or frame.empty:
        return _empty_frame(), {"rows": 0, "gaps": [], "unresolved_gaps": [], "duplicates": 0}
    data = frame.copy()
    missing = [column for column in REQUIRED_COLUMNS if column not in data.columns]
    if missing:
        raise ValueError(f"broker frame missing columns: {', '.join(missing)}")
    data.index = pd.to_datetime(data.index, errors="coerce", utc=True)
    if data.index.isna().any():
        raise ValueError("broker frame contains invalid timestamps")
    data = data.sort_index()
    data = data.loc[:, [column for column in [*REQUIRED_COLUMNS, "Volume"] if column in data.columns]]
    for column in REQUIRED_COLUMNS:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    if "Volume" in data.columns:
        data["Volume"] = pd.to_numeric(data["Volume"], errors="coerce").fillna(0.0)
    if data[list(REQUIRED_COLUMNS)].isna().any().any():
        raise ValueError("broker frame contains non-numeric OHLC")
    if not all(math.isfinite(float(value)) for value in data[list(REQUIRED_COLUMNS)].to_numpy().ravel()):
        raise ValueError("broker frame contains non-finite OHLC")
    invalid = (
        (data.Low > data.Open) | (data.Low > data.Close)
        | (data.High < data.Open) | (data.High < data.Close)
        | (data.Low > data.High)
    )
    if bool(invalid.any()):
        raise ValueError("broker frame contains invalid OHLC ordering")
    duplicate_count = int(data.index.duplicated(keep=False).sum())
    if duplicate_count:
        duplicate_times = data.index[data.index.duplicated(keep=False)]
        grouped = data.loc[duplicate_times].groupby(level=0)
        for timestamp, rows in grouped:
            if rows[list(REQUIRED_COLUMNS)].nunique().max() > 1:
                raise ValueError(f"conflicting duplicate candle at {timestamp.isoformat()}")
        data = data[~data.index.duplicated(keep="last")]
    minutes = TIMEFRAME_MINUTES[timeframe]
    off_grid = [stamp.isoformat() for stamp in data.index if stamp.minute % minutes or stamp.second or stamp.microsecond]
    if off_grid:
        raise ValueError(f"off-grid candle timestamp: {off_grid[0]}")
    if start is not None:
        data = data.loc[data.index >= _utc(start)]
    if end is not None:
        data = data.loc[data.index <= _utc(end)]
    gaps = []
    if len(data) > 1:
        expected = timedelta(minutes=minutes)
        for left, right in zip(data.index[:-1], data.index[1:]):
            if right - left > expected:
                gaps.append({
                    "start": left.isoformat(),
                    "end": right.isoformat(),
                    "minutes": int((right - left).total_seconds() / 60),
                })
    # The provider's weekend/session closures are not silently treated as
    # missing.  They remain unresolved until a broker calendar is supplied.
    diagnostics = {
        "rows": int(len(data)),
        "duplicates": duplicate_count,
        "gaps": gaps,
        "unresolved_gaps": gaps.copy(),
        "first": data.index[0].isoformat() if len(data) else None,
        "last": data.index[-1].isoformat() if len(data) else None,
    }
    data.index.name = "Datetime"
    return data, diagnostics


def archive_paths(root, symbol: str, timeframe: str):
    root = Path(root)
    symbol = normalize_symbol(symbol)
    timeframe = normalize_timeframe(timeframe)
    directory = root / symbol / timeframe
    return directory, directory / "candles.csv.gz", directory / "manifest.json"


def _read_manifest(path: Path):
    if not path.exists():
        return {
            "archive_version": ARCHIVE_VERSION,
            "symbol": None,
            "timeframe": None,
            "completed_chunks": {},
            "unresolved_gaps": [],
        }
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _atomic_write(path: Path, content: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _write_archive(path: Path, frame: pd.DataFrame):
    output = frame.reset_index()
    output["Datetime"] = pd.to_datetime(output["Datetime"], utc=True).dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    raw = output.to_csv(index=False, quoting=csv.QUOTE_MINIMAL).encode("utf-8")
    _atomic_write(path, gzip.compress(raw, compresslevel=6))


def _read_archive(path: Path):
    if not path.exists():
        return _empty_frame()
    frame = pd.read_csv(path, compression="gzip")
    if frame.empty:
        return _empty_frame()
    frame["Datetime"] = pd.to_datetime(frame["Datetime"], utc=True)
    return frame.set_index("Datetime").sort_index()


def save_chunk(root, symbol: str, timeframe: str, chunk_start, chunk_end, frame: pd.DataFrame, diagnostics: dict):
    directory, data_path, manifest_path = archive_paths(root, symbol, timeframe)
    existing = _read_archive(data_path)
    merged = pd.concat([existing, frame]).sort_index()
    if not merged.empty:
        merged = merged[~merged.index.duplicated(keep="last")]
    _write_archive(data_path, merged)
    digest = hashlib.sha256(data_path.read_bytes()).hexdigest()
    manifest = _read_manifest(manifest_path)
    manifest.update({"archive_version": ARCHIVE_VERSION, "symbol": normalize_symbol(symbol), "timeframe": normalize_timeframe(timeframe)})
    key = f"{_utc(chunk_start).isoformat()}__{_utc(chunk_end).isoformat()}"
    manifest.setdefault("completed_chunks", {})[key] = {
        "start": _utc(chunk_start).isoformat(),
        "end": _utc(chunk_end).isoformat(),
        "rows": int(len(frame)),
        "diagnostics": diagnostics,
        "archive_sha256": digest,
    }
    all_gaps = []
    for chunk in manifest["completed_chunks"].values():
        all_gaps.extend(chunk.get("diagnostics", {}).get("unresolved_gaps", []))
    manifest["unresolved_gaps"] = all_gaps
    manifest["rows"] = int(len(merged))
    manifest["first"] = merged.index[0].isoformat() if len(merged) else None
    manifest["last"] = merged.index[-1].isoformat() if len(merged) else None
    manifest_bytes = json.dumps(manifest, indent=2, sort_keys=True, default=_json_default).encode("utf-8")
    _atomic_write(manifest_path, manifest_bytes)
    return manifest


def download_chunk(symbol, timeframe, chunk_start, chunk_end, *, archive_root, fetcher: Callable | None = None):
    """Fetch and persist one bounded chunk; repeated completed chunks are skipped."""
    symbol = normalize_symbol(symbol)
    timeframe = normalize_timeframe(timeframe)
    directory, data_path, manifest_path = archive_paths(archive_root, symbol, timeframe)
    manifest = _read_manifest(manifest_path)
    key = f"{_utc(chunk_start).isoformat()}__{_utc(chunk_end).isoformat()}"
    if key in manifest.get("completed_chunks", {}):
        return {"status": "already_complete", "manifest": manifest}
    if fetcher is None:
        from ctrader_connector import fetch_ctrader_historical_candles
        fetcher = fetch_ctrader_historical_candles
    raw = fetcher(symbol, timeframe, _utc(chunk_start), _utc(chunk_end), strict_raw=True)
    frame, diagnostics = validate_candles(raw, timeframe, start=chunk_start, end=chunk_end)
    if frame.empty:
        raise RuntimeError(f"broker returned no candles for {symbol} {timeframe} {key}")
    manifest = save_chunk(archive_root, symbol, timeframe, chunk_start, chunk_end, frame, diagnostics)
    return {"status": "completed", "manifest": manifest}


def coverage(root, symbol: str, timeframe: str):
    directory, data_path, manifest_path = archive_paths(root, symbol, timeframe)
    manifest = _read_manifest(manifest_path)
    derived_from_m5 = False
    derived_frame = None
    if not data_path.exists() and normalize_timeframe(timeframe) != "5m":
        _, m5_path, _ = archive_paths(root, symbol, "5m")
        if m5_path.exists():
            derived_frame, _ = derive_from_m5(_read_archive(m5_path), timeframe)
            derived_from_m5 = not derived_frame.empty
    return {
        "symbol": normalize_symbol(symbol), "timeframe": normalize_timeframe(timeframe),
        "archive_exists": data_path.exists() or derived_from_m5, "manifest_exists": manifest_path.exists(),
        "derived_from_m5": derived_from_m5,
        "rows": manifest.get("rows", 0) if not derived_from_m5 else int(len(derived_frame)),
        "first": manifest.get("first") if not derived_from_m5 else derived_frame.index[0].isoformat(),
        "last": manifest.get("last") if not derived_from_m5 else derived_frame.index[-1].isoformat(),
        "completed_chunks": len(manifest.get("completed_chunks", {})),
        "unresolved_gaps": manifest.get("unresolved_gaps", []),
        "archive_sha256": hashlib.sha256(data_path.read_bytes()).hexdigest() if data_path.exists() else None,
    }


def load_archive(root, symbol: str, timeframe: str, start, end):
    """Load an admitted archive slice, or return an empty frame if unavailable."""
    _, data_path, _ = archive_paths(root, symbol, timeframe)
    if data_path.exists():
        frame = _read_archive(data_path)
    else:
        if normalize_timeframe(timeframe) == "5m":
            return _empty_frame()
        _, m5_path, _ = archive_paths(root, symbol, "5m")
        if not m5_path.exists():
            return _empty_frame()
        frame, _ = derive_from_m5(_read_archive(m5_path), timeframe)
    return frame.loc[(_utc(start) <= frame.index) & (frame.index <= _utc(end))]


def derive_from_m5(m5_frame: pd.DataFrame, target_timeframe: str):
    """Derive 15m/H1 only from complete consecutive M5 groups.

    A group with missing sub-bars is omitted and reported; this prevents a
    resampler from fabricating an OHLC candle across a session or data gap.
    """
    target_timeframe = normalize_timeframe(target_timeframe)
    if target_timeframe == "5m":
        return validate_candles(m5_frame, "5m")
    factor = {"15m": 3, "1h": 12}[target_timeframe]
    m5, _ = validate_candles(m5_frame, "5m")
    if m5.empty:
        return _empty_frame(), {"rows": 0, "incomplete_groups": []}
    # The public label is ``15m`` but pandas 3.x interprets ``m`` as a
    # month-end offset in floor(); use an explicit minute alias.
    floor_frequency = {"15m": "15min", "1h": "1h"}[target_timeframe]
    bucket = m5.index.floor(floor_frequency)
    rows = []
    incomplete = []
    for stamp, group in m5.groupby(bucket):
        group = group.sort_index()
        expected = pd.date_range(stamp, periods=factor, freq="5min", tz="UTC")
        if len(group) != factor or not group.index.equals(expected):
            incomplete.append({"timestamp": stamp.isoformat(), "observed": len(group), "expected": factor})
            continue
        rows.append({
            "Datetime": stamp,
            "Open": float(group.Open.iloc[0]),
            "High": float(group.High.max()),
            "Low": float(group.Low.min()),
            "Close": float(group.Close.iloc[-1]),
            "Volume": float(group.Volume.sum()) if "Volume" in group.columns else 0.0,
        })
    derived = pd.DataFrame(rows)
    if derived.empty:
        derived = _empty_frame()
    else:
        derived["Datetime"] = pd.to_datetime(derived["Datetime"], utc=True)
        derived = derived.set_index("Datetime").sort_index()
    return derived, {"rows": int(len(derived)), "incomplete_groups": incomplete}
