"""Bounded resumable cTrader research archive downloader.

Usage is intentionally explicit; this tool is not imported by the trading
runtime and cannot place orders.  A failed chunk leaves prior completed chunks
and their checksums intact.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

from services.research_historical_archive import (
    MAX_HISTORY_DAYS,
    chunk_ranges,
    download_chunk,
    normalize_symbol,
    normalize_timeframe,
)


def _timestamp(value):
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc)


def main():
    parser = argparse.ArgumentParser(description="Download immutable cTrader research chunks")
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--timeframe", required=True, choices=("5m", "15m", "1h"))
    parser.add_argument("--start", required=True, help="UTC ISO timestamp")
    parser.add_argument("--end", required=True, help="UTC ISO timestamp")
    parser.add_argument("--root", required=True, help="durable archive root")
    parser.add_argument("--chunk-days", type=int, default=31)
    parser.add_argument("--max-chunks", type=int, default=0, help="0 means all remaining chunks")
    args = parser.parse_args()
    symbol = normalize_symbol(args.symbol)
    timeframe = normalize_timeframe(args.timeframe)
    start, end = _timestamp(args.start), _timestamp(args.end)
    if (end - start).days > MAX_HISTORY_DAYS:
        parser.error(f"range cannot exceed {MAX_HISTORY_DAYS} days")
    output = []
    for index, (chunk_start, chunk_end) in enumerate(chunk_ranges(start, end, chunk_days=args.chunk_days), start=1):
        if args.max_chunks and index > args.max_chunks:
            break
        result = download_chunk(symbol, timeframe, chunk_start, chunk_end, archive_root=args.root)
        output.append({"chunk": index, "start": chunk_start.isoformat(), "end": chunk_end.isoformat(), "status": result["status"]})
        print(json.dumps(output[-1], sort_keys=True), flush=True)
    print(json.dumps({"ok": True, "symbol": symbol, "timeframe": timeframe, "chunks": len(output)}, sort_keys=True))


if __name__ == "__main__":
    main()
