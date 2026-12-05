"""Bounded research-only bridge to the hash-verified canonical JavaScript core.

No pricing, fills, sizing or performance calculations are implemented in Python.
No caller can select an executable, module, source directory, code or file path.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import re
import selectors
import signal
import subprocess
import threading
import time
from datetime import datetime

CORE_DIR = Path(__file__).resolve().parents[1] / 'research_core'
SOURCE_FILES = ('research-rational.js','research-eligibility.js','research-controlled.js','research-execution.js', 'historical-integrity.js', 'manual-replay-indicator.js',
                'integrity-backtest.js', 'research-strategies.js')
NODE_BINARY = os.environ.get('RESEARCH_NODE_BINARY', 'node')
MAX_REQUEST_BYTES = 1 * 1024 * 1024
MAX_CANDLES = 4000
MAX_OUTPUT_BYTES = 8 * 1024 * 1024
MAX_STDERR_BYTES = 16 * 1024
MAX_CONFIG_BYTES = 32 * 1024
NODE_HEAP_MIB = 64
MAX_SAMPLED_RSS_BYTES = 128 * 1024 * 1024
TIMEOUT_SECONDS = 30
_SLOT = threading.Lock()


class ResearchRunnerError(Exception):
    def __init__(self, code, status=422):
        super().__init__(code)
        self.code, self.status = code, status


def _error(code, status=422):
    raise ResearchRunnerError(code, status)


def encode_request(request):
    try:
        payload = json.dumps(request, separators=(',', ':'), allow_nan=False).encode('utf-8')
    except (TypeError, ValueError, OverflowError, RecursionError):
        _error('RESEARCH_REQUEST_INVALID')
    if len(payload) > MAX_REQUEST_BYTES:
        _error('RESEARCH_REQUEST_TOO_LARGE', 413)
    return payload


def validate_request(request):
    if not isinstance(request, dict) or set(request) - {'strategyId', 'candles', 'config', 'dataset', 'calendar', 'symbol'}:
        _error('RESEARCH_REQUEST_INVALID')
    if request.get('symbol') is not None and request['symbol'] not in {'EURUSD', 'XAUUSD'}:
        _error('RESEARCH_SYMBOL_INVALID')
    strategy = request.get('strategyId')
    if not isinstance(strategy, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:/-]{0,79}', strategy) or '..' in strategy:
        _error('RESEARCH_STRATEGY_INVALID')
    candles = request.get('candles')
    if not isinstance(candles, list) or not candles:
        _error('RESEARCH_CANDLES_REQUIRED')
    if len(candles) > MAX_CANDLES:
        _error('RESEARCH_CANDLE_LIMIT', 413)
    if not isinstance(request.get('config'), dict):
        _error('RESEARCH_CONFIG_INVALID')
    for key in ('dataset', 'calendar'):
        if request.get(key) is not None and not isinstance(request[key], dict):
            _error('RESEARCH_METADATA_INVALID')
    if len(encode_request(request['config'])) > MAX_CONFIG_BYTES:
        _error('RESEARCH_CONFIG_TOO_LARGE', 413)
    # Bound all nesting before JSON serialization / forwarding arbitrary metadata.
    stack = [(request, 0)]
    while stack:
        item, depth = stack.pop()
        if depth > 16:
            _error('RESEARCH_NESTING_LIMIT')
        if isinstance(item, dict):
            if any(not isinstance(k, str) for k in item):
                _error('RESEARCH_REQUEST_INVALID')
            stack.extend((v, depth + 1) for v in item.values() if isinstance(v, (list, dict)))
        elif isinstance(item, list):
            stack.extend((v, depth + 1) for v in item if isinstance(v, (list, dict)))
    previous = None
    for candle in candles:
        if not isinstance(candle, dict):
            _error('RESEARCH_CANDLE_INVALID')
        stamp = candle.get('timestamp')
        if not isinstance(stamp, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.000)?Z', stamp):
            _error('RESEARCH_CANDLE_TIMESTAMP_INVALID')
        try:
            dt = datetime.fromisoformat(stamp.replace('Z', '+00:00'))
            millis = int(dt.timestamp() * 1000)
        except (ValueError, OverflowError, OSError):
            _error('RESEARCH_CANDLE_TIMESTAMP_INVALID')
        if millis % 300000 or (previous is not None and millis <= previous):
            _error('RESEARCH_CANDLE_CHRONOLOGY_INVALID')
        previous = millis
        values = [candle.get(k) for k in ('open', 'high', 'low', 'close')]
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0 for v in values):
            _error('RESEARCH_CANDLE_OHLC_INVALID')
        op, hi, lo, cl = values
        if hi < max(op, lo, cl) or lo > min(op, cl):
            _error('RESEARCH_CANDLE_OHLC_INVALID')


def verify_sources():
    try:
        manifest = json.loads((CORE_DIR / 'manifest.json').read_text())
        if set(manifest['files']) != set(SOURCE_FILES) or not isinstance(manifest['sourceCommit'], str) or not manifest['sourceCommit']:
            raise ValueError('manifest shape')
        for name in SOURCE_FILES:
            if hashlib.sha256((CORE_DIR / name).read_bytes()).hexdigest() != manifest['files'][name]:
                raise ValueError('source mismatch')
    except (OSError, ValueError, TypeError, KeyError):
        _error('RESEARCH_SOURCE_INTEGRITY_FAILED', 503)
    return manifest


def _rss_bytes(pid):
    """Sample resident memory; a sampled guard is not a strict OS memory ceiling."""
    try:
        status = Path(f'/proc/{pid}/status')
        if status.exists():
            for line in status.read_text().splitlines():
                if line.startswith('VmRSS:'):
                    return int(line.split()[1]) * 1024
        else:
            raw = subprocess.run(['/bin/ps', '-o', 'rss=', '-p', str(pid)], capture_output=True, timeout=.5, check=False).stdout
            return int(raw.strip() or 0) * 1024
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return 0


def _kill(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait()


def _invoke(payload):
    started = time.monotonic()
    try:
        process = subprocess.Popen([NODE_BINARY, f'--max-old-space-size={NODE_HEAP_MIB}', '--disable-proto=throw', str(CORE_DIR / 'runner.cjs')],
            cwd=CORE_DIR, env={'PATH': os.defpath, 'TZ': 'UTC', 'LANG': 'C.UTF-8'},
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            start_new_session=True, shell=False)
    except OSError:
        _error('RESEARCH_RUNTIME_UNAVAILABLE', 503)
    output, errors, offset, peak = bytearray(), bytearray(), 0, 0
    selector = selectors.DefaultSelector()
    for pipe, event, role in ((process.stdin, selectors.EVENT_WRITE, 'input'), (process.stdout, selectors.EVENT_READ, 'output'), (process.stderr, selectors.EVENT_READ, 'error')):
        os.set_blocking(pipe.fileno(), False)
        selector.register(pipe, event, role)
    try:
        while selector.get_map() or process.poll() is None:
            if time.monotonic() - started >= TIMEOUT_SECONDS:
                _error('RESEARCH_TIMEOUT', 504)
            peak = max(peak, _rss_bytes(process.pid))
            if peak > MAX_SAMPLED_RSS_BYTES:
                _error('RESEARCH_MEMORY_LIMIT', 503)
            for key, _ in selector.select(.02):
                pipe, role = key.fileobj, key.data
                if role == 'input':
                    try:
                        offset += os.write(pipe.fileno(), payload[offset:offset + 65536])
                    except BrokenPipeError:
                        offset = len(payload)
                    if offset >= len(payload):
                        selector.unregister(pipe); pipe.close()
                else:
                    chunk = os.read(pipe.fileno(), 65536)
                    if not chunk:
                        selector.unregister(pipe); pipe.close(); continue
                    target, limit = (output, MAX_OUTPUT_BYTES) if role == 'output' else (errors, MAX_STDERR_BYTES)
                    if len(target) + len(chunk) > limit:
                        _error('RESEARCH_OUTPUT_LIMIT', 413)
                    target.extend(chunk)
        if process.wait() != 0:
            # Only the bootstrap's bounded, stack-free contract message is exposed.
            detail = ''
            try:
                envelope = json.loads(output)
                error = envelope.get('error', {}) if isinstance(envelope, dict) else {}
                if error.get('code') == 'RESEARCH_CORE_REJECTED' and isinstance(error.get('message'), str):
                    detail = ': ' + error['message'][:240]
            except (ValueError, UnicodeDecodeError):
                pass
            _error('RESEARCH_EXECUTION_FAILED' + detail, 422)
        try:
            result = json.loads(output, parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
            if not isinstance(result, dict):
                raise ValueError('result must be object')
        except (ValueError, UnicodeDecodeError):
            _error('RESEARCH_OUTPUT_INVALID', 503)
        return result, {'resultSha256':hashlib.sha256(output).hexdigest(), 'wallTimeMs': round((time.monotonic() - started) * 1000, 3), 'sampledPeakRSSBytes': peak}
    finally:
        selector.close()
        if process.poll() is None:
            _kill(process)
        for pipe in (process.stdin, process.stdout, process.stderr):
            if not pipe.closed:
                pipe.close()


def run_research(request):
    validate_request(request)
    payload = encode_request(request)
    if not _SLOT.acquire(blocking=False):
        _error('RESEARCH_BUSY', 409)
    try:
        manifest = verify_sources()
        result, resources = _invoke(payload)
        return {'result': result, 'runner': {**resources, 'sourceCommit': manifest['sourceCommit'],
            'sourceHashes': manifest['files'], 'heapLimitMiB': NODE_HEAP_MIB,
            'sampledRSSLimitBytes': MAX_SAMPLED_RSS_BYTES, 'timeoutSeconds': TIMEOUT_SECONDS,
            'rssPolicy': 'sampled resident-memory guard; transient peaks between samples may exceed limit',
            'requestBytes': len(payload), 'candleCount': len(request['candles'])}}
    finally:
        _SLOT.release()
