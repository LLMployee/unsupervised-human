from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "data" / "cache" / "v3"
REPORT_DIR = ROOT / "reports"
STATE_DIR = ROOT / "state"
CACHE_MAX_AGE_HOURS = 0.25

# Liquid, trend-friendly paper universe. No live broker is configured.
RISK_SYMBOLS = ["SPY", "QQQ", "IWM", "EFA", "TLT", "GLD", "BTC-USD"]
CASH_SYMBOL = "SHY"
ALL_SYMBOLS = RISK_SYMBOLS + [CASH_SYMBOL]

STARTING_CASH = 100_000.0
SLEEVE_CASH = 20_000.0
COST_BPS = 5.0  # one-way paper commission + slippage
MAX_BAR_AGE_DAYS = 5
MIN_BARS = 260
YAHOO_RANGE = "10y"
LOOKBACK_YEARS_NOTE = "Yahoo Finance daily bars, range=10y"

# Paper trading only. Live order routing is intentionally absent.
LIVE_TRADING_ENABLED = False
