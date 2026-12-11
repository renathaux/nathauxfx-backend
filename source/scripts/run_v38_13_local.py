#!/usr/bin/env python3
"""Run the frozen V38.12 certification locally and recover one existing job.

This is the V38.13 local-research wrapper.  It does not implement a second
execution engine: it imports the exact V38.12 certification/replay/oracle
modules, caches the admitted Neon archive in compressed files, and writes the
same result back to the owner-scoped research job.  Render remains a small,
independent dashboard and never needs to execute the five-year replay.

Typical use on the Mac (from this repository):

  export DATABASE_URL='postgresql://...staging...'
  python source/scripts/run_v38_13_local.py \
    --job-id 04eec74a-6646-4def-b292-c4896a9189ae \
    --cache-dir "$HOME/Library/Caches/nathauxfx/v38-archive" \
    --output-dir "$HOME/Documents/nathauxfx-v38-reports" \
    --broker-json /path/to/owner-broker-observation.json

The broker JSON is read-only evidence captured from the authenticated staging
runtime; it must contain the selected account, EURUSD/XAUUSD specifications,
and an explicit ``quotes``/``commission`` object.  No secrets are accepted.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "Backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

CHUNK_DAYS = 31
TABLE = "research_archive_candles_v389"
TIMEFRAMES = ("5m", "15m")
SYMBOLS = ("EURUSD", "XAUUSD")


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def atomic_pickle(frame: pd.DataFrame, path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        frame.to_pickle(tmp_path, compression="gzip", protocol=5)
        os.replace(tmp_path, path)
    finally:
        tmp_path.unlink(missing_ok=True)
    return digest(path)


def fetch_archive(database_url: str, cache_dir: Path, *, refresh: bool = False) -> dict:
    engine = create_engine(database_url, pool_pre_ping=True, pool_recycle=300)
    cache_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = cache_dir / "archive-manifest.json"
    manifest = read_json(manifest_path) if manifest_path.exists() and not refresh else {
        "schema": "nathauxfx-v38.13-archive-cache-v1", "created_at": datetime.now(timezone.utc).isoformat(), "files": {}
    }
    select_sql = text(f"""
        SELECT candle_timestamp, open_price, high_price, low_price, close_price,
               COALESCE(volume, 0.0) AS volume
        FROM {TABLE}
        WHERE symbol=:symbol AND timeframe=:timeframe
          AND candle_timestamp >= :start_ts AND candle_timestamp <= :end_ts
        ORDER BY candle_timestamp
    """)
    coverage_sql = text(f"""
        SELECT count(*) AS rows, min(candle_timestamp) AS first_ts,
               max(candle_timestamp) AS last_ts
        FROM {TABLE} WHERE symbol=:symbol AND timeframe=:timeframe
    """)
    for symbol in SYMBOLS:
        for timeframe in TIMEFRAMES:
            key = f"{symbol}/{timeframe}"
            target = cache_dir / f"{symbol}_{timeframe}.pkl.gz"
            with engine.begin() as conn:
                coverage = conn.execute(coverage_sql, {"symbol": symbol, "timeframe": timeframe}).mappings().one()
            if not coverage["rows"]:
                raise RuntimeError(f"archive has no {key} rows")
            expected_rows = int(coverage["rows"])
            if not refresh and target.exists() and manifest.get("files", {}).get(key, {}).get("sha256"):
                entry = manifest["files"][key]
                if int(entry.get("rows", -1)) == expected_rows and digest(target) == entry.get("sha256"):
                    continue
            start = pd.Timestamp(coverage["first_ts"])
            end = pd.Timestamp(coverage["last_ts"])
            start = start.tz_localize("UTC") if start.tzinfo is None else start.tz_convert("UTC")
            end = end.tz_localize("UTC") if end.tzinfo is None else end.tz_convert("UTC")
            cursor = start
            chunks: list[pd.DataFrame] = []
            while cursor <= end:
                chunk_end = min(cursor + pd.Timedelta(days=CHUNK_DAYS) - pd.Timedelta(nanoseconds=1), end)
                with engine.begin() as conn:
                    rows = conn.execute(select_sql, {
                        "symbol": symbol, "timeframe": timeframe,
                        "start_ts": cursor.to_pydatetime(), "end_ts": chunk_end.to_pydatetime(),
                    }).mappings().all()
                if rows:
                    chunks.append(pd.DataFrame({
                        "Open": [float(row["open_price"]) for row in rows],
                        "High": [float(row["high_price"]) for row in rows],
                        "Low": [float(row["low_price"]) for row in rows],
                        "Close": [float(row["close_price"]) for row in rows],
                        "Volume": [float(row["volume"]) for row in rows],
                    }, index=pd.to_datetime([row["candle_timestamp"] for row in rows], utc=True)))
                cursor = chunk_end + pd.Timedelta(nanoseconds=1)
            frame = pd.concat(chunks).sort_index()
            frame = frame.loc[~frame.index.duplicated(keep="first")]
            if len(frame) != expected_rows:
                raise RuntimeError(f"row-count mismatch for {key}: {len(frame)} != {expected_rows}")
            frame.index.name = "Datetime"
            checksum = atomic_pickle(frame, target)
            manifest.setdefault("files", {})[key] = {
                "path": str(target), "rows": len(frame), "first": frame.index[0].isoformat(),
                "last": frame.index[-1].isoformat(), "sha256": checksum,
            }
            manifest["updated_at"] = datetime.now(timezone.utc).isoformat()
            manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    manifest["manifest_sha256"] = hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    engine.dispose()
    return manifest


def local_archive_loader(cache_dir: Path, symbol: str):
    frames = {}
    for timeframe in TIMEFRAMES:
        path = cache_dir / f"{symbol}_{timeframe}.pkl.gz"
        if not path.exists():
            raise FileNotFoundError(path)
        with gzip.open(path, "rb") as handle:
            frames[timeframe] = pd.read_pickle(handle)
    start = max(frames["5m"].index[0], frames["15m"].index[0])
    end = max(frames["5m"].index[-1] + pd.Timedelta(minutes=5), frames["15m"].index[-1] + pd.Timedelta(minutes=15))
    return start, end, frames["15m"], frames["5m"], {
        "5m": {"rows": len(frames["5m"]), "first": frames["5m"].index[0].isoformat(), "last": frames["5m"].index[-1].isoformat()},
        "15m": {"rows": len(frames["15m"]), "first": frames["15m"].index[0].isoformat(), "last": frames["15m"].index[-1].isoformat()},
        "processing_batches": {"5m": "local-cache", "15m": "local-cache"},
        "continuous_state": True,
        "cache_manifest": "archive-manifest.json",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--job-id", required=True)
    parser.add_argument("--cache-dir", type=Path, default=Path.home() / "Library/Caches/nathauxfx/v38-archive")
    parser.add_argument("--output-dir", type=Path, default=Path.home() / "Documents/nathauxfx-v38-reports")
    parser.add_argument("--database-url", default=os.getenv("DATABASE_URL"))
    parser.add_argument("--broker-json", type=Path, required=True)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    if not args.database_url:
        raise SystemExit("DATABASE_URL is required; copy the staging Neon direct connection string into the shell, never into Git.")
    if not args.broker_json.exists():
        raise SystemExit(f"broker evidence JSON not found: {args.broker_json}")

    # These flags enable only the owner-authenticated staging certification
    # module in this local process; they do not enable trading.
    os.environ.setdefault("PERSONAL_CERTIFICATION_ENABLED", "true")
    os.environ.setdefault("PERSONAL_CERTIFICATION_STAGE", "staging")
    os.environ.setdefault("ENVIRONMENT", "staging")

    from personal_edition import certification, jobs
    current = jobs.get(args.job_id)
    if not current:
        raise SystemExit("job ID was not found in the staging research registry")
    payload = current.get("payload") or {}
    identity = certification.certification_identity()
    if payload.get("execution_engine_version") != identity["execution_engine_version"] or payload.get("configuration_sha256") != identity["configuration_sha256"] or payload.get("execution_source_sha256") != identity["execution_source_sha256"]:
        raise SystemExit("job identity does not match the frozen V38.12 execution engine; refusing to overwrite it")
    if current.get("status") == "completed":
        print(json.dumps({"status": "already_completed", "job_id": args.job_id, "result_id": current.get("result_id")}))
        return 0

    manifest = fetch_archive(args.database_url, args.cache_dir, refresh=args.refresh)
    evidence = read_json(args.broker_json)
    certification._archive_window = lambda symbol: local_archive_loader(args.cache_dir, symbol)
    certification._broker_observations = lambda: evidence["broker"]
    certification._quote_observations = lambda: evidence.get("quotes", {})
    certification._commission_observation = lambda: evidence.get("commission", {"available": False, "historical_tariff_available": False})

    if current.get("status") == "failed":
        if not jobs.resume_stopped_local(args.job_id):
            raise SystemExit("job is failed for a reason other than the approved Render OOM stop marker")
    elif not jobs.claim(args.job_id):
        raise SystemExit(f"job is not resumable (status={current.get('status')})")
    def progress(value, stage):
        jobs.progress(args.job_id, value, f"local_{stage}")
        print(json.dumps({"job_id": args.job_id, "progress": value, "stage": stage}), flush=True)
    report = certification.run_certification(progress=progress, job_identity=payload)
    report.setdefault("local_research", {}).update({"cache_manifest": manifest, "runner": "v38.13-local-mac", "host": "Apple Silicon or compatible macOS"})
    # The certification function hashes the report before returning.  Adding
    # local provenance must be included in the final digest stored in Neon.
    report.pop("report_sha256", None)
    report["report_sha256"] = certification._digest(report)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    report_path = args.output_dir / f"nathauxfx-v38.13-{args.job_id}.json"
    html_path = args.output_dir / f"nathauxfx-v38.13-{args.job_id}.html"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), encoding="utf-8")
    html_path.write_text(certification.html_report(report), encoding="utf-8")
    jobs.complete(args.job_id, report, result_id=report.get("report_id"))
    print(json.dumps({"status": "completed", "job_id": args.job_id, "report_id": report.get("report_id"), "report_sha256": report.get("report_sha256"), "json": str(report_path), "html": str(html_path), "cache_manifest": str(args.cache_dir / "archive-manifest.json")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
