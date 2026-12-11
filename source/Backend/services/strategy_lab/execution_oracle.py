"""Independent, deterministic execution oracle for research replays.

This module is intentionally independent of the live broker submission stack.
It consumes closed candle records and explicit instrument specifications.  It
never invents a contract size, spread, commission or intrabar ordering.  If a
same-candle stop and target are both touched, the result is explicitly
``AMBIGUOUS_INTRABAR`` unless the caller supplies a lower-timeframe ordering.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import floor, isfinite


@dataclass(frozen=True)
class InstrumentSpec:
    symbol: str
    point_size: float
    price_decimals: int
    value_per_price_unit: float
    volume_step: float | None = None
    min_volume: float | None = None
    max_volume: float | None = None


@dataclass(frozen=True)
class CostModel:
    spread_price: float = 0.0
    commission_per_unit: float = 0.0
    slippage_price: float = 0.0


@dataclass(frozen=True)
class Fill:
    side: str
    entry: float
    stop: float
    target: float
    quantity: float
    risk_amount: float
    planned_reward: float
    costs: float
    risk_budget: float = 0.0
    spread_cost: float = 0.0
    slippage_cost: float = 0.0
    commission_cost: float = 0.0


def calculate_quantity(*, balance, risk_percent, entry, stop, spec: InstrumentSpec, costs=CostModel()):
    """Return quantity for a price-distance risk budget.

    ``value_per_price_unit`` must come from the broker's instrument
    specification; there is no unsafe EUR/XAU default here.
    """
    balance = float(balance)
    risk_percent = float(risk_percent)
    entry = float(entry)
    stop = float(stop)
    if balance <= 0 or risk_percent <= 0 or not isfinite(balance * risk_percent):
        raise ValueError("balance and risk percent must be positive")
    distance = abs(entry - stop)
    if distance <= 0 or spec.value_per_price_unit <= 0:
        raise ValueError("stop distance and broker value_per_price_unit are required")
    risk_amount = balance * risk_percent / 100.0
    # A risk budget includes the modeled round-trip execution costs.  This
    # keeps the rounded quantity from exceeding the configured percentage.
    per_unit_cost = (
        abs(float(costs.spread_price)) + 2.0 * abs(float(costs.slippage_price))
    ) * float(spec.value_per_price_unit) + abs(float(costs.commission_per_unit))
    raw_quantity = risk_amount / (distance * float(spec.value_per_price_unit) + per_unit_cost)
    if spec.volume_step is not None and float(spec.volume_step) > 0:
        step = float(spec.volume_step)
        # Tolerate binary representation noise at an exact broker step while
        # still rounding down for genuinely larger risk.
        raw_quantity = floor((raw_quantity / step) + 1e-9) * step
    if raw_quantity <= 0:
        raise ValueError("risk budget is below the broker volume step")
    if spec.min_volume is not None and raw_quantity < float(spec.min_volume):
        raise ValueError("calculated quantity is below broker minimum volume")
    if spec.max_volume is not None and raw_quantity > float(spec.max_volume):
        raise ValueError("calculated quantity exceeds broker maximum volume")
    return raw_quantity


def prepare_fill(*, side, balance, risk_percent, entry, stop, target, spec: InstrumentSpec, costs=CostModel()):
    side = str(side).upper()
    if side not in {"BUY", "SELL"}:
        raise ValueError("side must be BUY or SELL")
    entry, stop, target = float(entry), float(stop), float(target)
    if side == "BUY" and not (stop < entry < target):
        raise ValueError("invalid BUY geometry")
    if side == "SELL" and not (target < entry < stop):
        raise ValueError("invalid SELL geometry")
    quantity = calculate_quantity(
        balance=balance, risk_percent=risk_percent, entry=entry, stop=stop,
        spec=spec, costs=costs,
    )
    risk_amount = abs(entry - stop) * quantity * spec.value_per_price_unit
    reward = abs(target - entry) * quantity * spec.value_per_price_unit
    spread_cost = abs(costs.spread_price) * quantity * spec.value_per_price_unit
    slippage_cost = 2.0 * abs(costs.slippage_price) * quantity * spec.value_per_price_unit
    commission_cost = abs(costs.commission_per_unit) * quantity
    costs_total = spread_cost + slippage_cost + commission_cost
    risk_budget = balance * risk_percent / 100.0
    return Fill(
        side, entry, stop, target, quantity, risk_amount, reward, costs_total,
        risk_budget, spread_cost, slippage_cost, commission_cost,
    )


def execution_prices(*, side, entry, exit_price, costs=CostModel()):
    """Return conservative executable entry/exit prices.

    ``spread_price`` is the round-trip bid/ask differential and slippage is
    modeled per side.  Candle OHLC remains the trigger source; these prices
    are used only for the monetary ledger and never invent intrabar order.
    """
    side = str(side).upper()
    half_spread = abs(float(costs.spread_price)) / 2.0
    slip = abs(float(costs.slippage_price))
    if side == "BUY":
        return float(entry) + half_spread + slip, float(exit_price) - half_spread - slip
    if side == "SELL":
        return float(entry) - half_spread - slip, float(exit_price) + half_spread + slip
    raise ValueError("side must be BUY or SELL")


def resolve_trade_path(trade, candles):
    """Resolve the strategy's staged TP1/TP2/protected-stop state.

    ``candles`` is an iterable of mappings with timestamp/open/high/low.  A
    trade without TP1/protected-stop fields uses the simple TP/SL contract
    retained by the original oracle tests.  Same-candle opposing touches are
    explicitly ambiguous.  If the candle opens beyond an active level, its
    open is returned as a gap-through execution price.
    """
    side = str(trade["side"]).upper()
    entry = float(trade["entry"])
    original_stop = float(trade.get("sl", trade.get("original_sl")))
    tp1 = trade.get("tp1")
    tp2 = trade.get("tp2", trade.get("target"))
    protected = trade.get("protected_sl", trade.get("protected_sl_price"))
    staged = tp1 is not None and protected is not None and tp2 is not None
    armed = False

    def touch(candle, level, kind):
        high, low = float(candle["high"]), float(candle["low"])
        opening = candle.get("open")
        open_price = float(opening) if opening is not None else None
        if side == "BUY":
            hit = low <= float(level) if kind == "stop" else high >= float(level)
            gap = open_price is not None and (
                (kind == "stop" and open_price <= float(level))
                or (kind == "target" and open_price >= float(level))
            )
        else:
            hit = high >= float(level) if kind == "stop" else low <= float(level)
            gap = open_price is not None and (
                (kind == "stop" and open_price >= float(level))
                or (kind == "target" and open_price <= float(level))
            )
        return bool(hit), (open_price if gap else float(level)), bool(gap)

    def result(result_name, price, candle, *, gap=False):
        risk = abs(entry - original_stop)
        if result_name in {"AMBIGUOUS_INTRABAR", "UNRESOLVED_OPEN"}:
            realized = None
        elif side == "BUY":
            realized = (float(price) - entry) / risk if risk else None
        else:
            realized = (entry - float(price)) / risk if risk else None
        timestamp = candle.get("close_time") or candle.get("timestamp")
        return {
            "result": result_name,
            "exit_price": None if price is None else float(price),
            "realized_r": realized,
            "timestamp": timestamp,
            "gap_through": bool(gap),
        }

    for candle in candles:
        stop_level = float(protected if armed else original_stop)
        stop_hit, stop_price, stop_gap = touch(candle, stop_level, "stop")
        if staged:
            tp1_hit, tp1_price, tp1_gap = touch(candle, tp1, "target")
            tp2_hit, tp2_price, tp2_gap = touch(candle, tp2, "target")
            protected_hit, protected_price, protected_gap = touch(candle, protected, "stop")
            if (stop_hit and (tp2_hit or (tp1_hit and not armed))) or (
                not armed and protected_hit and (tp1_hit or tp2_hit)
            ):
                return result("AMBIGUOUS_INTRABAR", None, candle)
            if tp2_hit:
                return result("FULL_TP2_WIN", tp2_price, candle, gap=tp2_gap)
            if stop_hit:
                return result("PROTECTED_WIN" if armed else "LOSS", stop_price, candle, gap=stop_gap)
            if tp1_hit:
                armed = True
                continue
        else:
            target_hit, target_price, target_gap = touch(candle, tp2, "target")
            if stop_hit and target_hit:
                return result("AMBIGUOUS_INTRABAR", None, candle)
            if target_hit:
                return result("TP", target_price, candle, gap=target_gap)
            if stop_hit:
                return result("SL", stop_price, candle, gap=stop_gap)
    return result("UNRESOLVED_OPEN", None, {"timestamp": None})


def resolve_ohlc_candle(fill: Fill, candle: dict):
    """Resolve one OHLC candle conservatively without inventing tick order."""
    high, low = float(candle["high"]), float(candle["low"])
    if fill.side == "BUY":
        stop_hit, target_hit = low <= fill.stop, high >= fill.target
    else:
        stop_hit, target_hit = high >= fill.stop, low <= fill.target
    if stop_hit and target_hit:
        return {"result": "AMBIGUOUS_INTRABAR", "exit_price": None, "realized_r": None}
    if target_hit:
        return {"result": "TP", "exit_price": fill.target, "realized_r": 1.0}
    if stop_hit:
        return {"result": "SL", "exit_price": fill.stop, "realized_r": -1.0}
    return {"result": "OPEN", "exit_price": None, "realized_r": None}


def account_curve(results, *, starting_balance):
    balance = float(starting_balance)
    peak = balance
    max_drawdown_cash = 0.0
    curve = [{"balance": balance, "drawdown_cash": 0.0}]
    for result in results:
        if result.get("realized_r") is not None:
            balance += float(result["realized_r"]) * float(result.get("risk_amount", 0.0)) - float(result.get("costs", 0.0))
        peak = max(peak, balance)
        drawdown = peak - balance
        max_drawdown_cash = max(max_drawdown_cash, drawdown)
        curve.append({"balance": balance, "drawdown_cash": drawdown})
    return {"final_balance": balance, "max_drawdown_cash": max_drawdown_cash, "curve": curve}
