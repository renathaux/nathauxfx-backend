"""Owner-only, staging-only V38.12 execution mathematics certification runner.

This module is deliberately separate from execution and broker order code.  It
only reads the selected cTrader account, admitted historical candles, and the
independent replay oracle.  The in-memory report store is temporary by design;
it prevents a research report from becoming a production data dependency.
"""
from __future__ import annotations

import hashlib
import html
import json
import math
import os
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


_REPORT_LOCK = threading.Lock()
_REPORTS: dict[str, dict] = {}
_MAX_REPORTS = 4
_WINDOW_DAYS = None
_ARCHIVE_CHUNK_DAYS = 31
_SYMBOLS = ("EURUSD", "XAUUSD")
_TIMEFRAMES = ("5m", "15m")
EXECUTION_ENGINE_VERSION = "v38.12-execution-mathematics-v1"


class CertificationUnavailable(RuntimeError):
    pass


def enabled() -> bool:
    """Require an explicit staging flag; production defaults to disabled."""
    return (
        os.getenv("PERSONAL_CERTIFICATION_ENABLED", "").strip().lower() == "true"
        and os.getenv("PERSONAL_CERTIFICATION_STAGE", "").strip().lower() == "staging"
        and os.getenv("ENVIRONMENT", "staging").strip().lower() not in {"prod", "production"}
    )


def _json_safe(value):
    if value is None or isinstance(value, (str, int, bool)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(v) for v in value]
    item = getattr(value, "item", None)
    if callable(item):
        try:
            return _json_safe(item())
        except Exception:
            pass
    tolist = getattr(value, "tolist", None)
    if callable(tolist):
        try:
            return _json_safe(tolist())
        except Exception:
            pass
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def _digest(value) -> str:
    material = json.dumps(_json_safe(value), sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def _source_hashes():
    """Hash the exact execution modules used by this certification build."""
    root = Path(__file__).resolve().parents[1]
    paths = {
        "certification": Path(__file__).resolve(),
        "replay_engine": root / "services" / "strategy_lab" / "replay_engine.py",
        "execution_oracle": root / "services" / "strategy_lab" / "execution_oracle.py",
        "baseline_v1": root / "services" / "strategy_lab" / "baseline_v1.py",
    }
    result = {}
    for name, path in paths.items():
        try:
            result[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            result[name] = None
    return result


def certification_identity():
    """Return the immutable identity used to deduplicate certification jobs."""
    source_hashes = _source_hashes()
    configuration = {
        "scope": "complete_admitted_archive",
        "symbols": list(_SYMBOLS),
        "timeframes": list(_TIMEFRAMES),
        "strategy": "baseline_v1",
        "archive_chunk_days": _ARCHIVE_CHUNK_DAYS,
        "risk_per_trade_percent": 1.0,
        "cost_scenarios": ["zero_cost", "observed_quote_cost", "stress_quote_cost"],
        "stress_spread_factor": 1.5,
        "gap_policy": "quarantine_unknown_intervals_no_bridging",
        "intrabar_policy": "ambiguous_same_candle_not_assumed_favorable",
        "oracle": "tp1_tp2_protected_stop_gap_aware_v1",
    }
    config_hash = _digest(configuration)
    return {
        "execution_engine_version": EXECUTION_ENGINE_VERSION,
        "execution_source_sha256": source_hashes,
        "configuration": configuration,
        "configuration_sha256": config_hash,
    }


def _timestamp(value) -> pd.Timestamp:
    stamp = pd.Timestamp(value)
    return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")


def _field(record: dict, name: str):
    try:
        return (record.get("broker_metadata") or {}).get("fields", {}).get(name, {}).get("value")
    except AttributeError:
        return None


def _quote_observations():
    from ctrader_connector import fetch_ctrader_spot_snapshot, get_live_prices

    # Prefer a fresh authenticated spot request.  The background cache can be
    # useful for the dashboard, but it must not be relabeled as an observed
    # spread when its timestamp is stale.
    result = fetch_ctrader_spot_snapshot() or {}
    source = result.get("source") if isinstance(result, dict) else None
    prices = result.get("live_prices") if isinstance(result, dict) else None
    if not isinstance(prices, dict) or not prices:
        result = get_live_prices() or {}
        source = result.get("source") if isinstance(result, dict) else source
        prices = result.get("live_prices") if isinstance(result, dict) else {}
    observations = {}
    for symbol in _SYMBOLS:
        quote = (prices or {}).get(symbol) or {}
        try:
            bid, ask = float(quote["bid"]), float(quote["ask"])
            spread = ask - bid
            if bid <= 0 or ask <= bid:
                raise ValueError("invalid quote geometry")
            observed_at = quote.get("timestamp") or result.get("live_price_last_update")
            if observed_at is not None and float(observed_at) < time.time() - 30.0:
                raise ValueError("quote is stale")
            observations[symbol] = {
                "available": True,
                "bid": bid,
                "ask": ask,
                "mid": (bid + ask) / 2.0,
                "spread_price": spread,
                "observed_at": observed_at,
                "server_timestamp": quote.get("server_timestamp"),
                "source": source,
            }
        except (KeyError, TypeError, ValueError):
            observations[symbol] = {
                "available": False,
                "reason": "fresh_bid_ask_unavailable",
                "source": source,
            }
    return observations


def _commission_observation():
    """Record broker-observed commission evidence without inventing a tariff."""
    try:
        from ctrader_connector import get_closed_deals_for_current_week
        deals = get_closed_deals_for_current_week(max_rows=100) or []
    except Exception as exc:
        return {"available": False, "reason": f"read_failed:{type(exc).__name__}", "deals": 0}
    observed = []
    for deal in deals:
        raw = deal.get("raw") if isinstance(deal, dict) else None
        detail = raw.get("closePositionDetail") if isinstance(raw, dict) else None
        if not isinstance(detail, dict) or detail.get("commission") is None:
            continue
        try:
            from ctrader_connector import parse_ctrader_money
            amount = parse_ctrader_money(detail.get("commission"), detail.get("moneyDigits") or raw.get("moneyDigits") or 2)
        except Exception:
            amount = None
        volume = deal.get("volume_units")
        try:
            per_unit = abs(float(amount)) / abs(float(volume)) if amount is not None and float(volume) > 0 else None
        except (TypeError, ValueError, ZeroDivisionError):
            per_unit = None
        observed.append({
            "symbol": deal.get("symbol"),
            "commission_raw_present": True,
            "volume_units": volume,
            "commission_amount": amount,
            "commission_per_unit": per_unit,
            "money_digits": detail.get("moneyDigits") or raw.get("moneyDigits"),
        })
    rates = [float(item["commission_per_unit"]) for item in observed if item.get("commission_per_unit") is not None]
    return {
        "available": bool(observed),
        "reason": None if observed else "no_recent_closed_deal_commission_observation",
        "deals": len(deals),
        "observations": observed[:100],
        "historical_tariff_available": False,
        "observed_commission_per_unit": (sum(rates) / len(rates)) if rates else None,
        "commission_rate_observation_count": len(rates),
        "note": "cTrader commission is observed per closed deal; no account tariff is inferred for historical candles.",
    }


def _gaps(frame: pd.DataFrame, minutes: int):
    if frame is None or frame.empty:
        return {"count": None, "examples": [], "status": "no_data"}
    index = pd.DatetimeIndex(frame.index)
    if index.tz is None:
        index = index.tz_localize("UTC")
    else:
        index = index.tz_convert("UTC")
    diffs = index.to_series().diff().dt.total_seconds().div(60)
    gaps = []
    for stamp, diff in diffs.items():
        if pd.isna(diff) or diff <= minutes * 1.5:
            continue
        previous = stamp - pd.Timedelta(minutes=float(diff))
        # A gap containing Saturday/Sunday is a normal FX/gold closure.  Do
        # not call it missing data; the archive's explicit quarantine remains
        # the authority for unresolved weekday/session gaps.
        days = pd.date_range(previous.normalize(), stamp.normalize(), freq="D", tz="UTC")
        if any(day.weekday() >= 5 for day in days):
            continue
        gaps.append({"from": previous.isoformat(), "to": stamp.isoformat(), "minutes": float(diff)})
    return {"count": len(gaps), "examples": gaps[:50], "status": "checked"}


def _derived_timeframe_comparison(frame5: pd.DataFrame, native: pd.DataFrame, timeframe: str):
    """Compare native admitted higher-timeframe candles to complete M5 derivation."""
    from services.research_historical_archive import derive_from_m5
    try:
        derived, diagnostics = derive_from_m5(frame5, timeframe)
    except Exception as exc:
        return {"status": "error", "reason": f"{type(exc).__name__}:{exc}"}
    if derived.empty or native.empty:
        return {
            "status": "no_overlap",
            "derived_rows": int(len(derived)),
            "native_rows": int(len(native)),
            "incomplete_groups": int(len(diagnostics.get("incomplete_groups", []))),
        }
    common = native.index.intersection(derived.index)
    mismatch = 0
    max_delta = 0.0
    for field in ("Open", "High", "Low", "Close"):
        if field not in native or field not in derived:
            continue
        delta = (native.loc[common, field].astype(float) - derived.loc[common, field].astype(float)).abs()
        mismatch += int((delta > 1e-10).sum())
        if len(delta):
            max_delta = max(max_delta, float(delta.max()))
    return {
        "status": "checked",
        "native_rows": int(len(native)),
        "derived_rows": int(len(derived)),
        "overlap_rows": int(len(common)),
        "mismatch_field_count": mismatch,
        "max_ohlc_delta": max_delta,
        "incomplete_groups": int(len(diagnostics.get("incomplete_groups", []))),
    }


def _archive_window(symbol: str):
    from services.research_archive_database import db_archive_coverage, load_db_archive

    coverage = db_archive_coverage(symbol, "15m") or {}
    coverage5 = db_archive_coverage(symbol, "5m") or {}
    if not coverage.get("first") or not coverage.get("last") or not coverage5.get("first"):
        raise CertificationUnavailable(f"admitted archive unavailable for {symbol}")
    start = max(_timestamp(coverage["first"]), _timestamp(coverage5["first"]))
    end = max(_timestamp(coverage["last"]) + pd.Timedelta(minutes=15), _timestamp(coverage5["last"]) + pd.Timedelta(minutes=5))

    def load_batched(timeframe):
        frames = []
        cursor = start
        batches = 0
        while cursor <= end:
            chunk_end = min(cursor + pd.Timedelta(days=_ARCHIVE_CHUNK_DAYS) - pd.Timedelta(nanoseconds=1), end)
            frame = load_db_archive(symbol, timeframe, cursor.to_pydatetime(), chunk_end.to_pydatetime())
            if frame is not None and not frame.empty:
                frames.append(frame)
            batches += 1
            cursor = chunk_end + pd.Timedelta(nanoseconds=1)
        if not frames:
            return pd.DataFrame(), batches
        merged = pd.concat(frames).sort_index()
        return merged.loc[~merged.index.duplicated(keep="first")], batches

    frame15, batches15 = load_batched("15m")
    frame5, batches5 = load_batched("5m")
    if frame15 is None or frame5 is None or frame15.empty or frame5.empty:
        raise CertificationUnavailable(f"admitted archive window has no usable candles for {symbol}")
    return start, end, frame15, frame5, {
        "15m": coverage,
        "5m": coverage5,
        "processing_batches": {"15m": batches15, "5m": batches5},
        "continuous_state": True,
    }


def _broker_observations():
    from ctrader_connector import (
        get_ctrader_account_snapshot,
        get_ctrader_symbol_risk_metadata,
        load_ctrader_account_settings,
    )

    account = get_ctrader_account_snapshot() or {}
    selected = load_ctrader_account_settings() or {}
    symbols = {}
    for symbol in _SYMBOLS:
        try:
            metadata = get_ctrader_symbol_risk_metadata(symbol, for_new_entry=True) or {}
        except Exception as exc:
            metadata = {"ok": False, "reason": type(exc).__name__, "symbol": symbol}
        symbols[symbol] = {
            "ok": bool(metadata.get("ok")),
            "symbol": symbol,
            "metadata_source": metadata.get("metadata_source"),
            "reason": metadata.get("reason"),
            "symbol_id": metadata.get("symbol_id"),
            "currency": account.get("currency"),
            "account_id": account.get("account_id") or selected.get("active_account_id"),
            "environment": account.get("mode") or selected.get("active_account_env"),
            "pip_size": metadata.get("pip_size") or _field(metadata, "pip_size"),
            "tick_size": metadata.get("tick_size") or _field(metadata, "tick_size"),
            "pip_value_per_lot": metadata.get("pip_value_per_lot") or _field(metadata, "pip_value_per_lot"),
            "tick_value": metadata.get("tick_value") or _field(metadata, "tick_value_per_lot"),
            "lot_size": metadata.get("lot_size") or _field(metadata, "lot_size"),
            "min_volume_units": metadata.get("min_volume_units") or _field(metadata, "min_volume_units"),
            "max_volume_units": metadata.get("max_volume_units") or _field(metadata, "max_volume_units"),
            "volume_step_units": metadata.get("volume_step_units") or _field(metadata, "volume_step_units"),
            "metadata_hash": (metadata.get("broker_metadata") or {}).get("metadata_hash"),
        }
    return {
        "selected_account": {
            "account_id": account.get("account_id") or selected.get("active_account_id"),
            "environment": account.get("mode") or selected.get("active_account_env"),
            "currency": account.get("currency"),
            "balance": account.get("balance"),
            "equity": account.get("equity"),
            "balance_verified": account.get("balance_verified"),
            "equity_verified": account.get("equity_verified"),
        },
        "authorized_account_ids": [str(row.get("account_id")) for row in selected.get("accounts", []) if row.get("account_id")],
        "symbols": symbols,
    }


def _settings_for_symbol(observation: dict, quote: dict, account: dict, *, spread_factor=1.0, commission_per_unit=0.0, slippage_price=0.0):
    from services.strategy_settings_service import defaults
    metadata = observation
    tick = float(metadata.get("tick_size") or 0)
    value_per_price = float(metadata.get("pip_value_per_lot") or 0) / float(metadata.get("pip_size") or 1)
    spec = {
        "symbol": metadata.get("symbol"),
        "point_size": tick,
        "price_decimals": max(0, int(round(-math.log10(tick)))) if tick > 0 else 0,
        "value_per_price_unit": value_per_price,
        "volume_step": None,
        "min_volume": None,
        "max_volume": None,
    }
    # The validated projection reports broker units; convert to lots only when
    # the broker metadata projection supplied explicit lot fields.
    lot_size = float(metadata.get("lot_size") or 0)
    if lot_size > 0:
        for target, source in (("volume_step", "volume_step_units"), ("min_volume", "min_volume_units"), ("max_volume", "max_volume_units")):
            if metadata.get(source) is not None:
                spec[target] = float(metadata[source]) / lot_size
    spread_price = float((quote or {}).get("spread_price") or 0.0) * spread_factor
    settings = {
        **defaults(),
        "risk_per_trade_percent": 1.0,
        "starting_balance": account.get("balance"),
        "broker_instrument_spec": spec,
        "execution_costs": {
            "spread_price": spread_price,
            "commission_per_unit": float(commission_per_unit),
            "slippage_price": float(slippage_price),
        },
    }
    return settings


def _canonical_replay(result: dict):
    return {
        "summary": result.get("summary"),
        "candle_counts": result.get("candle_counts"),
        "trades": result.get("trades"),
        "event_trace": result.get("event_trace"),
    }


def _run_symbol(symbol: str, broker: dict, quote: dict, progress=None, *, progress_start=25, progress_end=60, commission=None):
    from services.strategy_lab import run_replay

    start, end, frame15, frame5, coverage = _archive_window(symbol)
    account = broker["selected_account"]
    observation = broker["symbols"][symbol]
    if not observation.get("ok"):
        raise CertificationUnavailable(f"validated broker metadata unavailable for {symbol}: {observation.get('reason')}")
    if not account.get("balance_verified") or account.get("balance") is None:
        raise CertificationUnavailable("authenticated broker balance is unavailable")
    observed_commission = float((commission or {}).get("observed_commission_per_unit") or 0.0)
    # Historical bid/ask and slippage are not present in the candle archive.
    # The zero and observed scenarios are therefore explicit conditional
    # calculations; the stress scenario doubles every available cost input.
    scenarios = {
        "zero_cost": {"spread_factor": 0.0, "commission_per_unit": 0.0, "slippage_price": 0.0},
        "observed_quote_cost": {"spread_factor": 1.0, "commission_per_unit": observed_commission, "slippage_price": 0.0},
        "stress_quote_cost": {"spread_factor": 1.5, "commission_per_unit": observed_commission * 2.0, "slippage_price": 0.0},
    }
    scenario_results = {}
    scenario_items = list(scenarios.items())
    for scenario_index, (name, cost) in enumerate(scenario_items):
        scenario_start = progress_start + int((progress_end - progress_start) * scenario_index / len(scenario_items))
        scenario_end = progress_start + int((progress_end - progress_start) * (scenario_index + 1) / len(scenario_items))
        if callable(progress):
            progress(scenario_start, f"{symbol}_{name}_starting")
        settings = _settings_for_symbol(
            observation, quote, account,
            spread_factor=cost["spread_factor"],
            commission_per_unit=cost["commission_per_unit"],
            slippage_price=cost.get("slippage_price", 0.0),
        )
        first = run_replay(symbol, "baseline_v1", start, end, frames=(frame15, frame5), settings=settings)
        if callable(progress):
            progress(max(scenario_start, scenario_end - 2), f"{symbol}_{name}_first_replay_complete")
        second = run_replay(symbol, "baseline_v1", start, end, frames=(frame15, frame5), settings=settings)
        if callable(progress):
            progress(scenario_end, f"{symbol}_{name}_reproducibility_complete")
        first_hash, second_hash = _digest(_canonical_replay(first)), _digest(_canonical_replay(second))
        trades = first.get("trades") or []
        oracle_status = [str((trade.get("execution_oracle") or {}).get("status")) for trade in trades]
        reconciliations = [
            (trade.get("execution_oracle") or {}).get("reconciliation")
            for trade in trades
        ]
        scenario_results[name] = {
            "settings": {
                "risk_per_trade_percent": 1.0,
                "starting_balance": account.get("balance"),
                    "execution_costs": settings["execution_costs"],
                    "cost_scenario": name,
            },
            "summary": first.get("summary"),
            "candle_counts": first.get("candle_counts"),
            "trades": trades,
            "event_trace": first.get("event_trace"),
            "reproducibility": {
                "first_ledger_sha256": first_hash,
                "second_ledger_sha256": second_hash,
                "identical": first_hash == second_hash,
            },
            "oracle": {
                "planned_trade_count": sum(status == "planned" for status in oracle_status),
                "unavailable_trade_count": sum(status != "planned" for status in oracle_status),
                "all_trades_have_oracle": all(status == "planned" for status in oracle_status),
                "reconciled_trade_count": sum(bool(item and item.get("matches")) for item in reconciliations),
                "reconciliation_mismatch_count": sum(bool(item and not item.get("matches")) for item in reconciliations),
            },
        }
    net_by_scenario = {
        name: ((item.get("summary") or {}).get("monetary") or {}).get("net_pnl")
        for name, item in scenario_results.items()
    }
    return {
        "symbol": symbol,
        "window": {"start": start.isoformat(), "end": end.isoformat(), "days": (end - start).total_seconds() / 86400.0},
        "coverage": coverage,
        "gaps": {"5m": _gaps(frame5, 5), "15m": _gaps(frame15, 15)},
        "native_vs_derived": {
            "15m": _derived_timeframe_comparison(frame5, frame15, "15m"),
        },
        "cost_sensitivity": {
            "net_pnl_by_scenario": net_by_scenario,
            "scenarios_change_net": len({value for value in net_by_scenario.values() if value is not None}) > 1,
        },
        "scenarios": scenario_results,
    }


def run_certification(progress=None, job_identity=None) -> dict:
    if not enabled():
        raise CertificationUnavailable("staging certification control is disabled")
    # The certification surface is read-only.  Refuse to run if a caller has
    # accidentally enabled automatic execution in the same process.
    try:
        import api
        if bool(getattr(api, "LIVE_AUTO_TRADE_ENABLED", {}).get("enabled", False)):
            raise CertificationUnavailable("automatic trading must remain disabled")
    except CertificationUnavailable:
        raise
    except Exception:
        pass
    if callable(progress):
        progress(8, "broker_observations")
    broker = _broker_observations()
    if callable(progress):
        progress(18, "fresh_quotes_and_commission")
    quotes = _quote_observations()
    commission = _commission_observation()
    results = {}
    errors = {}
    for symbol in _SYMBOLS:
        if callable(progress):
            progress(25 if symbol == "EURUSD" else 62, f"replay_{symbol}_starting")
        try:
            if symbol == "EURUSD":
                bounds = (25, 60)
            else:
                bounds = (62, 94)
            results[symbol] = _run_symbol(
                symbol, broker, quotes.get(symbol) or {}, progress,
                progress_start=bounds[0], progress_end=bounds[1],
                commission=commission,
            )
        except CertificationUnavailable as exc:
            errors[symbol] = str(exc)
        except Exception as exc:
            errors[symbol] = f"{type(exc).__name__}: {exc}"
    reproducible = all(
        scenario.get("reproducibility", {}).get("identical")
        for result in results.values()
        for scenario in result.get("scenarios", {}).values()
    ) if results else False
    oracle_complete = all(
        scenario.get("oracle", {}).get("all_trades_have_oracle")
        and scenario.get("oracle", {}).get("reconciliation_mismatch_count", 0) == 0
        for result in results.values()
        for scenario in result.get("scenarios", {}).values()
    ) if results else False
    metadata_complete = all(item.get("ok") for item in broker.get("symbols", {}).values())
    account_complete = bool(broker.get("selected_account", {}).get("balance_verified"))
    # Current quote spread and recent observed commission are conditional
    # assumptions; no historical bid/ask or tariff is inferred.
    historical_execution_costs_verified = False
    status = "PASS" if (
        results and not errors and reproducible and oracle_complete
        and metadata_complete and account_complete and historical_execution_costs_verified
    ) else "CONDITIONAL"
    report = {
        "report_version": "v38.12-execution-mathematics-certification-v1",
        "report_id": str(uuid.uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "certification_status": status,
        "scope": {
            "environment": "staging",
            "owner_authenticated": True,
            "read_only": True,
            "auto_trading": False,
            "broker_orders_submitted": False,
            "strategy": "baseline_v1",
            "window_days_per_symbol": "complete_admitted_archive",
            "archive_source": "neon_admitted_research_archive",
            "historical_cost_limitation": "Current quote spread and recent closed-deal commission are conditional sensitivities; historical bid/ask, slippage and a tariff are not inferred from candles.",
            "execution_identity": job_identity or certification_identity(),
        },
        "broker": broker,
        "quotes": quotes,
        "commission": commission,
        "symbols": results,
        "errors": errors,
        "verification": {
            "reproducible_ledgers": reproducible,
            "independent_oracle_complete": oracle_complete,
            "broker_metadata_complete": metadata_complete,
            "account_balance_verified": account_complete,
            "historical_execution_costs_verified": historical_execution_costs_verified,
            "no_order_submission_path": True,
            "execution_source_sha256": _source_hashes(),
        },
    }
    if callable(progress):
        progress(94, "finalizing_report")
    report = _json_safe(report)
    report["report_sha256"] = _digest(report)
    report["report_id"] = report["report_id"]
    with _REPORT_LOCK:
        _REPORTS[report["report_id"]] = report
        while len(_REPORTS) > _MAX_REPORTS:
            _REPORTS.pop(next(iter(_REPORTS)))
    return report


def latest_report():
    with _REPORT_LOCK:
        report = next(reversed(_REPORTS.values())) if _REPORTS else None
    if report is not None:
        if report.get("report_version") == "v38.12-execution-mathematics-certification-v1":
            return report
        report = None
    try:
        from personal_edition.jobs import latest_result
        candidate = latest_result("certification")
        if isinstance(candidate, dict) and candidate.get("report_version") == "v38.12-execution-mathematics-certification-v1":
            return candidate
        return None
    except Exception:
        return None


def get_report(report_id: str):
    with _REPORT_LOCK:
        report = _REPORTS.get(str(report_id))
    if report is not None:
        return report
    try:
        from personal_edition.jobs import find_result
        row = find_result(str(report_id))
        return (row or {}).get("result")
    except Exception:
        return None


def html_report(report: dict) -> str:
    payload = json.dumps(report, indent=2, sort_keys=True, allow_nan=False)
    status = html.escape(str(report.get("certification_status")))
    report_id = html.escape(str(report.get("report_id")))
    return f"""<!doctype html><html><head><meta charset='utf-8'><title>NathauxFX V38.12 Execution Mathematics Certification</title>
<style>body{{background:#07111f;color:#e7eef8;font:15px system-ui,sans-serif;max-width:1100px;margin:30px auto;padding:0 18px}}h1{{color:#57d68d}}.status{{font-size:1.5em;font-weight:700}}pre{{background:#0d1a2c;border:1px solid #20324b;border-radius:10px;padding:16px;overflow:auto;white-space:pre-wrap}}</style></head>
    <body><h1>NathauxFX V38.12 execution mathematics certification</h1><p class='status'>Status: {status}</p><p>Report ID: {report_id}</p><p>Read-only staging report. Auto Trading is OFF and no broker order path is used.</p><p>The report includes the independent TP1/TP2/protected-stop oracle, zero/observed/stressed cost scenarios, sequential equity ledger, and archive gap quarantine.</p><pre>{html.escape(payload)}</pre></body></html>"""
