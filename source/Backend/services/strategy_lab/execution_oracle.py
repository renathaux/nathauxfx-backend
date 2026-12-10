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


def calculate_quantity(*, balance, risk_percent, entry, stop, spec: InstrumentSpec):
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
    raw_quantity = risk_amount / (distance * float(spec.value_per_price_unit))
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
    quantity = calculate_quantity(balance=balance, risk_percent=risk_percent, entry=entry, stop=stop, spec=spec)
    risk_amount = abs(entry - stop) * quantity * spec.value_per_price_unit
    reward = abs(target - entry) * quantity * spec.value_per_price_unit
    costs_total = (abs(costs.spread_price) + abs(costs.slippage_price)) * quantity * spec.value_per_price_unit
    costs_total += abs(costs.commission_per_unit) * quantity
    return Fill(side, entry, stop, target, quantity, risk_amount, reward, costs_total)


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
