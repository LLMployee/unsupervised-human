from __future__ import annotations

from collections.abc import Callable
from datetime import date, timedelta

from trenddesk.indicators import is_seven_day_market, lookback_close, rolling_max, rolling_min, sma, window_high_close
from trenddesk.models import Bar, Signal, round_price

SignalFn = Callable[..., list[Signal]]


def _closes(bars: list[Bar]) -> list[float]:
    return [round_price(bar.adj_close) for bar in bars]


def golden_cross(symbol: str, bars: list[Bar]) -> list[Signal]:
    closes = _closes(bars)
    fast = sma(closes, 50)
    slow = sma(closes, 200)
    signals: list[Signal] = []
    for i, bar in enumerate(bars):
        if fast[i] is None or slow[i] is None:
            target = 0.0
            reason = "warmup: need 200 sessions for SMA50/SMA200"
        elif fast[i] > slow[i]:
            target = 1.0
            reason = f"SMA50 {fast[i]:.4f} > SMA200 {slow[i]:.4f}"
        else:
            target = 0.0
            reason = f"SMA50 {fast[i]:.4f} <= SMA200 {slow[i]:.4f}"
        signals.append(Signal("golden_cross_50_200", symbol, bar.date, target, reason))
    return signals


def sma200_trend(symbol: str, bars: list[Bar]) -> list[Signal]:
    closes = _closes(bars)
    slow = sma(closes, 200)
    signals: list[Signal] = []
    for i, bar in enumerate(bars):
        if slow[i] is None:
            target = 0.0
            reason = "warmup: need 200 sessions for SMA200"
        elif closes[i] > slow[i]:
            target = 1.0
            reason = f"close {closes[i]:.4f} > SMA200 {slow[i]:.4f}"
        else:
            target = 0.0
            reason = f"close {closes[i]:.4f} <= SMA200 {slow[i]:.4f}"
        signals.append(Signal("sma200_trend", symbol, bar.date, target, reason))
    return signals


def donchian_55_20(symbol: str, bars: list[Bar]) -> list[Signal]:
    highs = [bar.adj_high for bar in bars]
    lows = [bar.adj_low for bar in bars]
    closes = _closes(bars)
    prior_high = rolling_max(highs, 55, exclude_current=True)
    prior_low = rolling_min(lows, 20, exclude_current=True)
    in_pos = False
    signals: list[Signal] = []
    for i, bar in enumerate(bars):
        if prior_high[i] is None:
            target = 0.0
            reason = "warmup: need 55 prior sessions for Donchian entry"
        else:
            if not in_pos and closes[i] > prior_high[i]:
                in_pos = True
                reason = f"close {closes[i]:.4f} broke 55-day high {prior_high[i]:.4f}"
            elif in_pos and prior_low[i] is not None and closes[i] < prior_low[i]:
                in_pos = False
                reason = f"close {closes[i]:.4f} broke 20-day low {prior_low[i]:.4f}"
            elif in_pos:
                reason = "hold: Donchian long still open"
            else:
                reason = "flat: no 55-day breakout"
            target = 1.0 if in_pos else 0.0
        signals.append(Signal("donchian_55_20", symbol, bar.date, target, reason))
    return signals


def high_52w(symbol: str, bars: list[Bar]) -> list[Signal]:
    closes = _closes(bars)
    slow = sma(closes, 200)
    in_pos = False
    signals: list[Signal] = []
    for i, bar in enumerate(bars):
        window_high = window_high_close(bars, i, sessions=252, calendar_days=365)
        if slow[i] is None or window_high is None:
            target = 0.0
            reason = "warmup: need a 52-week window and SMA200"
        else:
            at_high = closes[i] >= window_high - 1e-12
            if not in_pos and at_high and closes[i] > slow[i]:
                in_pos = True
                reason = f"52-week high {closes[i]:.4f} with close > SMA200 {slow[i]:.4f}"
            elif in_pos and closes[i] < slow[i]:
                in_pos = False
                reason = f"exit: close {closes[i]:.4f} < SMA200 {slow[i]:.4f}"
            elif in_pos:
                reason = "hold: 52-week trend still above SMA200"
            else:
                reason = "flat: not at 52-week high or below SMA200"
            target = 1.0 if in_pos else 0.0
        signals.append(Signal("high_52w_ma200", symbol, bar.date, target, reason))
    return signals


def _next_weekday(day: date) -> date:
    nxt = day + timedelta(days=1)
    while nxt.weekday() >= 5:
        nxt += timedelta(days=1)
    return nxt


def _last_calendar_day(day: date) -> bool:
    return (day + timedelta(days=1)).month != day.month


def is_completed_month_end(bars: list[Bar], index: int, asof: date | None = None) -> bool:
    """True when this bar is a finished month-end decision session.

    A later bar in the next month is enough. On the live edge the next bar may
    not exist yet, so a Friday close still counts when the next weekday is next
    month, a BTC bar counts on the last calendar day, and any last bar counts
    once the as-of date has entered the following month.
    """
    if index < 0 or index >= len(bars):
        return False
    bar = bars[index]
    if index < len(bars) - 1:
        nxt = bars[index + 1].date
        return (nxt.year, nxt.month) != (bar.date.year, bar.date.month)
    asof = asof or bar.date
    if (asof.year, asof.month) > (bar.date.year, bar.date.month):
        return True
    if is_seven_day_market(bars):
        return _last_calendar_day(bar.date)
    return (_next_weekday(bar.date).year, _next_weekday(bar.date).month) != (bar.date.year, bar.date.month)


def tsmom_12m(symbol: str, bars: list[Bar], asof: date | None = None) -> list[Signal]:
    closes = _closes(bars)
    signals: list[Signal] = []
    last_target = 0.0
    last_reason = "warmup: need a 12-month lookback for time-series momentum"
    for i, bar in enumerate(bars):
        # Only a completed month-end counts. The latest bar may be mid-month.
        month_end = is_completed_month_end(bars, i, asof=asof)
        prior = lookback_close(bars, i, sessions=252, calendar_days=365)
        if prior is None or prior == 0:
            target = 0.0
            reason = last_reason
        elif month_end:
            mom = closes[i] / prior - 1.0
            last_target = 1.0 if mom > 0 else 0.0
            last_reason = f"12-month return {mom:.2%} {'>' if mom > 0 else '<='} 0"
            target = last_target
            reason = last_reason
        else:
            target = last_target
            reason = f"hold monthly TSMOM: {last_reason}"
        signals.append(Signal("tsmom_12m", symbol, bar.date, target, reason))
    return signals


PER_SYMBOL_STRATEGIES: dict[str, SignalFn] = {
    "golden_cross_50_200": golden_cross,
    "sma200_trend": sma200_trend,
    "donchian_55_20": donchian_55_20,
    "high_52w_ma200": high_52w,
    "tsmom_12m": tsmom_12m,
}


def month_end_indices(bars: list[Bar]) -> list[int]:
    idx: list[int] = []
    for i, bar in enumerate(bars):
        if i == len(bars) - 1 or bars[i + 1].date.month != bar.date.month:
            idx.append(i)
    return idx


def dual_momentum_weights(
    spy: list[Bar],
    efa: list[Bar],
    shy: list[Bar],
    lookback: int = 252,
    asof: date | None = None,
) -> dict[date, dict[str, float]]:
    """Antonacci-style GEM without claiming live tradability.

    Absolute gate: SPY 12-month return vs SHY. If SPY wins, hold the stronger of
    SPY and EFA; otherwise hold SHY. Weights are decided on month-end closes.
    Twelve-month returns use the last session of the same month one year earlier.
    `lookback` is kept for call compatibility with the older 252-session form.
    """
    spy_map = {b.date: round_price(b.adj_close) for b in spy}
    efa_map = {b.date: round_price(b.adj_close) for b in efa}
    shy_map = {b.date: round_price(b.adj_close) for b in shy}
    common = sorted(set(spy_map) & set(efa_map) & set(shy_map))
    if not common:
        return {}

    weights: dict[date, dict[str, float]] = {}
    last = {"SPY": 0.0, "EFA": 0.0, "SHY": 1.0}
    calendar_bars = [Bar(day, 1.0, 1.0, 1.0, 1.0, 0.0, 1.0) for day in common]
    for i, day in enumerate(common):
        # Only a completed month-end counts. The latest bar may be mid-month.
        is_month_end = is_completed_month_end(calendar_bars, i, asof=asof)
        spy_prior = _month_end_year_ago(spy_map, day)
        efa_prior = _month_end_year_ago(efa_map, day)
        shy_prior = _month_end_year_ago(shy_map, day)
        if is_month_end and spy_prior and efa_prior and shy_prior:
            spy_ret = spy_map[day] / spy_prior - 1.0
            shy_ret = shy_map[day] / shy_prior - 1.0
            efa_ret = efa_map[day] / efa_prior - 1.0
            if spy_ret > shy_ret:
                if spy_ret >= efa_ret:
                    last = {"SPY": 1.0, "EFA": 0.0, "SHY": 0.0}
                else:
                    last = {"SPY": 0.0, "EFA": 1.0, "SHY": 0.0}
            else:
                last = {"SPY": 0.0, "EFA": 0.0, "SHY": 1.0}
        weights[day] = dict(last)
    return weights


def _month_end_year_ago(price_map: dict[date, float], day: date) -> float | None:
    """Last session of the same month one year earlier, matching published GEM."""
    year = day.year - 1
    month = day.month
    candidates = [session for session in price_map if session.year == year and session.month == month]
    if not candidates:
        return None
    prior = price_map[max(candidates)]
    if prior == 0:
        return None
    return prior
