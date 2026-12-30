"""Notes from public trend-following research used to choose the paper rules.

These notes document why the desk implements the rules it does. They are not
performance claims for this account.
"""

RESEARCH_NOTES = [
    {
        "rule": "golden_cross_50_200",
        "summary": "Slow SMA trend filter. On long SPY histories the main benefit is usually a smaller crash drawdown, not extra return versus buy-and-hold. The desk uses dividend-adjusted closes. As of 29 Dec 2026 the adjusted SPY SMA50/SMA200 gap is about 1.69 points. Unadjusted broker-chart averages already show SMA50 below SMA200.",
    },
    {
        "rule": "sma200_trend",
        "summary": "Price vs 200-day SMA is a simple absolute trend gate. It trades more often than the golden cross and can whipsaw around the average. As of 29 Dec 2026 SPY's unadjusted close is below its unadjusted SMA200, while the desk's adjusted close remains slightly above SMA200.",
    },
    {
        "rule": "donchian_55_20",
        "summary": "Classic Turtle-style breakout. Recent unlevered ETF tests often trail buy-and-hold; the 20-day exit cuts winners faster than slow SMA filters. Knife-edge exits sit on the channel, so the desk rounds prices to cents before comparing closes with prior highs and lows.",
    },
    {
        "rule": "high_52w_ma200",
        "summary": "Enter on a 52-week high only when price is above SMA200; exit on loss of SMA200. On BTC-USD the 52-week window is 365 calendar days, not 252 daily bars.",
    },
    {
        "rule": "tsmom_12m",
        "summary": "Time-series momentum: stay long while the 12-month return is positive, reviewed at month-end. ETF sleeves use 252 sessions; BTC-USD uses 365 calendar days.",
    },
    {
        "rule": "dual_momentum_gem",
        "summary": "Absolute momentum gate (SPY vs SHY) plus relative choice between SPY and EFA. Public GEM trackers still hold international stocks for December 2026. As of the 29 Dec close, desk 12-month returns have SPY ahead of EFA, so the 31 Dec month-end can switch the sleeve. The 12-month gate is slow in fast crashes.",
    },
    {
        "rule": "research_context_2026",
        "summary": "2026 ETF studies of unlevered trend rules often find weaker returns than buy-and-hold after 2013, with the remaining value concentrated in drawdown control. This desk is long-only and equity-heavy, so its 10-year reconstruction can look stronger than diversified futures trend following.",
    },
]
