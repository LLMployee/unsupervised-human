"""Notes from public trend-following research used to choose the paper rules.

These notes document why the desk implements the rules it does. They are not
performance claims for this account.
"""

from __future__ import annotations

from trenddesk.indicators import sma
from trenddesk.models import Bar, round_price
from trenddesk.strategies import _month_end_year_ago, is_completed_month_end

RESEARCH_NOTES = [
    {
        "rule": "golden_cross_50_200",
        "summary": "Slow SMA trend filter. On long SPY histories the main benefit is usually a smaller crash drawdown, not extra return versus buy-and-hold. The desk uses dividend-adjusted closes.",
    },
    {
        "rule": "sma200_trend",
        "summary": "Price vs 200-day SMA is a simple absolute trend gate. It trades more often than the golden cross and can whipsaw around the average.",
    },
    {
        "rule": "donchian_55_20",
        "summary": "Classic Turtle-style breakout. Recent unlevered ETF tests often trail buy-and-hold; the 20-day exit cuts winners faster than slow SMA filters. Knife-edge exits sit on the channel, so the desk rounds prices to cents and keeps the previous report's adjusted cent when Yahoo only moves by 1 cent.",
    },
    {
        "rule": "high_52w_ma200",
        "summary": "Enter on a 52-week high only when price is above SMA200; exit on loss of SMA200. On BTC-USD the 52-week window is 365 calendar days, not 252 daily bars.",
    },
    {
        "rule": "tsmom_12m",
        "summary": "Time-series momentum: stay long while the 12-month return is positive, reviewed at month-end. ETF sleeves use 252 sessions; BTC-USD uses 365 calendar days. A finished month-end close is acted on even if the next session has not printed yet.",
    },
    {
        "rule": "dual_momentum_gem",
        "summary": "Absolute momentum gate (SPY vs SHY) plus relative choice between SPY and EFA. Published GEM uses month-end to month-end 12-month returns. Classic GEM Calculator switched from VEU to SPY for January 2027 after the 31 Dec 2026 close (SPY +7.3% vs VEU +3.7%). The desk uses EFA rather than VEU and decided SPY on that same close. The 12-month gate is slow in fast crashes. Month-end decisions are taken on the completed month-end close so the next-open fill is not delayed a session.",
    },
    {
        "rule": "research_context_2026",
        "summary": "2026 ETF studies of unlevered trend rules often find weaker returns than buy-and-hold after 2013, with the remaining value concentrated in drawdown control. This desk is long-only and equity-heavy, so its 10-year reconstruction can look stronger than diversified futures trend following. As of 25 Dec 2026 the SG Trend Index was about +11.97% YTD and the TTU Trend Barometer weekly reading was 43% Neutral; the live Barometer page was 48% Neutral as of 29 Dec 2026. Long-only 12-month TSMOM replicas still show better Sharpe than long-short ETF versions.",
    },
]


def live_research_notes(market: dict[str, list[Bar]]) -> list[dict[str, str]]:
    notes = [dict(note) for note in RESEARCH_NOTES]
    spy = market.get("SPY") or []
    efa = market.get("EFA") or []
    shy = market.get("SHY") or []
    if len(spy) >= 200:
        adj = [round_price(bar.adj_close) for bar in spy]
        raw = [round_price(bar.close) for bar in spy]
        adj50 = sma(adj, 50)[-1]
        adj200 = sma(adj, 200)[-1]
        raw50 = sma(raw, 50)[-1]
        raw200 = sma(raw, 200)[-1]
        asof = spy[-1].date.isoformat()
        if adj50 is not None and adj200 is not None:
            notes[0]["summary"] += (
                f" As of {asof} the adjusted SPY SMA50/SMA200 gap is {adj50 - adj200:.2f} points."
            )
        if raw50 is not None and raw200 is not None:
            raw_cross = "below" if raw50 < raw200 else "above"
            notes[0]["summary"] += f" Unadjusted SMA50 is {raw_cross} SMA200."
            raw_gate = "below" if raw[-1] < raw200 else "above"
            adj_gate = "below" if adj[-1] < adj200 else "above"
            notes[1]["summary"] += (
                f" As of {asof} SPY's unadjusted close is {raw_gate} its unadjusted SMA200, "
                f"while the desk's adjusted close is {adj_gate} SMA200."
            )
    if spy and efa and shy:
        spy_map = {bar.date: round_price(bar.adj_close) for bar in spy}
        efa_map = {bar.date: round_price(bar.adj_close) for bar in efa}
        shy_map = {bar.date: round_price(bar.adj_close) for bar in shy}
        day = spy[-1].date
        spy_prior = _month_end_year_ago(spy_map, day)
        efa_prior = _month_end_year_ago(efa_map, day)
        shy_prior = _month_end_year_ago(shy_map, day)
        if spy_prior and efa_prior and shy_prior:
            spy_ret = spy_map[day] / spy_prior - 1.0
            efa_ret = efa_map[day] / efa_prior - 1.0
            shy_ret = shy_map[day] / shy_prior - 1.0
            leader = "SPY" if spy_ret >= efa_ret else "EFA"
            month_end = is_completed_month_end(spy, len(spy) - 1)
            if month_end:
                notes[5]["summary"] += (
                    f" Official 12-month returns as of {day.isoformat()}: "
                    f"SPY {spy_ret:.2%}, EFA {efa_ret:.2%}, SHY {shy_ret:.2%}. "
                    f"GEM holds {leader}."
                )
            else:
                notes[5]["summary"] += (
                    f" Preview 12-month returns as of {day.isoformat()}: "
                    f"SPY {spy_ret:.2%}, EFA {efa_ret:.2%}, SHY {shy_ret:.2%}. "
                    f"If that ranking holds at month-end, GEM would hold {leader}."
                )
    return notes
