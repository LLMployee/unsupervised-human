from __future__ import annotations

from collections.abc import Sequence


def sma(values: Sequence[float], window: int) -> list[float | None]:
    if window <= 0:
        raise ValueError("window must be positive")
    out: list[float | None] = [None] * len(values)
    running = 0.0
    for i, value in enumerate(values):
        running += value
        if i >= window:
            running -= values[i - window]
        if i >= window - 1:
            out[i] = running / window
    return out


def rolling_max(values: Sequence[float], window: int, exclude_current: bool = False) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    for i in range(len(values)):
        end = i if exclude_current else i + 1
        start = end - window
        if start < 0 or end <= 0:
            continue
        out[i] = max(values[start:end])
    return out


def rolling_min(values: Sequence[float], window: int, exclude_current: bool = False) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    for i in range(len(values)):
        end = i if exclude_current else i + 1
        start = end - window
        if start < 0 or end <= 0:
            continue
        out[i] = min(values[start:end])
    return out


def returns(values: Sequence[float], lookback: int) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    for i in range(lookback, len(values)):
        prev = values[i - lookback]
        if prev == 0:
            continue
        out[i] = values[i] / prev - 1.0
    return out


def max_drawdown(equity: Sequence[float]) -> float:
    peak = float("-inf")
    worst = 0.0
    for value in equity:
        peak = max(peak, value)
        if peak > 0:
            worst = min(worst, value / peak - 1.0)
    return worst


def cagr(start: float, end: float, days: int) -> float:
    if start <= 0 or days <= 0:
        return 0.0
    years = days / 365.25
    if years <= 0:
        return 0.0
    return (end / start) ** (1.0 / years) - 1.0


def sharpe(daily_returns: Sequence[float], periods: int = 252) -> float:
    if len(daily_returns) < 2:
        return 0.0
    mean = sum(daily_returns) / len(daily_returns)
    var = sum((r - mean) ** 2 for r in daily_returns) / (len(daily_returns) - 1)
    if var <= 0:
        return 0.0
    return (mean / var**0.5) * (periods**0.5)


def daily_returns(equity: Sequence[float]) -> list[float]:
    out: list[float] = []
    for i in range(1, len(equity)):
        prev = equity[i - 1]
        out.append(0.0 if prev == 0 else equity[i] / prev - 1.0)
    return out
