"""Notes from public trend-following research used to choose the paper rules.

These notes document why the desk implements the rules it does. They are not
performance claims for this account.
"""

RESEARCH_NOTES = [
    {
        "rule": "golden_cross_50_200",
        "summary": "Slow SMA trend filter. Recent ETF comparisons found 50/200 slower exits held winners longer than tight Donchian exits.",
    },
    {
        "rule": "sma200_trend",
        "summary": "Price vs 200-day SMA is a simple absolute trend gate; it trades more often and can whipsaw.",
    },
    {
        "rule": "donchian_55_20",
        "summary": "Classic Turtle-style breakout. Tends to cut winners faster via the 20-day exit.",
    },
    {
        "rule": "high_52w_ma200",
        "summary": "Enter on a 52-week high only when price is above SMA200; exit on loss of SMA200. Historically tighter drawdowns in some ETF tests.",
    },
    {
        "rule": "tsmom_12m",
        "summary": "Time-series momentum: stay long while the 12-month return is positive, reviewed at month-end.",
    },
    {
        "rule": "dual_momentum_gem",
        "summary": "Absolute momentum gate (SPY vs SHY) plus relative choice between SPY and EFA. The absolute gate is the drawdown-control piece.",
    },
]
