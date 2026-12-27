from __future__ import annotations

from datetime import date, timedelta

from trenddesk.models import Bar


def make_bars(closes: list[float], start: date = date(2020, 1, 1), symbol_scale: float = 1.0) -> list[Bar]:
    bars: list[Bar] = []
    day = start
    prev = closes[0] * symbol_scale
    for close in closes:
        px = close * symbol_scale
        high = max(prev, px) * 1.01
        low = min(prev, px) * 0.99
        bars.append(
            Bar(
                date=day,
                open=prev,
                high=high,
                low=low,
                close=px,
                volume=1_000_000,
                adj_close=px,
            )
        )
        prev = px
        day += timedelta(days=1)
        while day.weekday() >= 5:
            day += timedelta(days=1)
    return bars


def trend_up(n: int = 400, start_px: float = 100.0, step: float = 0.2) -> list[float]:
    return [start_px + i * step for i in range(n)]


def trend_down(n: int = 400, start_px: float = 200.0, step: float = 0.2) -> list[float]:
    return [start_px - i * step for i in range(n)]
