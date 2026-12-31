import unittest
from datetime import date, datetime, timedelta, timezone

from tests.helpers import make_bars, trend_up
from tests.test_windows import make_daily_bars
from trenddesk.config import ALL_SYMBOLS
from trenddesk.health import check_live_trading_disabled, check_market_data
from trenddesk.models import Bar


class HealthTests(unittest.TestCase):
    def test_paper_only(self) -> None:
        issue = check_live_trading_disabled()
        self.assertEqual(issue.code, "PAPER_ONLY")
        self.assertEqual(issue.severity, "info")

    def test_fresh_universe_passes(self) -> None:
        today = date(2024, 6, 3)
        market = {}
        for i, symbol in enumerate(ALL_SYMBOLS):
            bars = make_bars(trend_up(300), start=today - timedelta(days=450))
            # Force last bar onto a recent weekday.
            market[symbol] = bars
        last_day = market["SPY"][-1].date
        issues = check_market_data(market, today=last_day)
        errors = [i for i in issues if i.severity == "error"]
        self.assertEqual(errors, [], msg=[e.message for e in errors])

    def test_stale_data_fails(self) -> None:
        bars = make_bars(trend_up(300), start=date(2020, 1, 1))
        market = {symbol: bars for symbol in ALL_SYMBOLS}
        issues = check_market_data(market, today=date(2026, 12, 27))
        self.assertTrue(any(i.code == "STALE_DATA" for i in issues))

    def test_missing_crypto_session_warns(self) -> None:
        today = date(2026, 12, 31)
        market = {}
        for i, symbol in enumerate(ALL_SYMBOLS):
            if symbol == "BTC-USD":
                bars = make_daily_bars(trend_up(300), start=today - timedelta(days=301))
                market[symbol] = bars[:-1]
            else:
                market[symbol] = make_bars(trend_up(300), start=today - timedelta(days=450))
        issues = check_market_data(market, today=today)
        self.assertTrue(any(i.code == "MISSING_CRYPTO_SESSION" for i in issues))
        gapped = list(market["BTC-USD"])
        gapped[-1] = Bar(
            date=gapped[-1].date + timedelta(days=2),
            open=gapped[-1].open,
            high=gapped[-1].high,
            low=gapped[-1].low,
            close=gapped[-1].close,
            volume=gapped[-1].volume,
            adj_close=gapped[-1].adj_close,
        )
        market["BTC-USD"] = gapped
        issues = check_market_data(market, today=today)
        self.assertTrue(any(i.code == "CRYPTO_GAP" for i in issues))

    def test_missing_etf_session_warns(self) -> None:
        today = date(2026, 12, 31)
        now = datetime(2026, 12, 31, 1, 40, tzinfo=timezone.utc)
        market = {}
        for symbol in ALL_SYMBOLS:
            if symbol == "BTC-USD":
                market[symbol] = make_daily_bars(trend_up(300), start=today - timedelta(days=300))
            else:
                bars = make_bars(trend_up(320), start=date(2025, 10, 27))
                market[symbol] = [bar for bar in bars if bar.date <= date(2026, 12, 29)]
                self.assertEqual(market[symbol][-1].date, date(2026, 12, 29))
        issues = check_market_data(market, today=today, now=now)
        self.assertTrue(any(i.code == "MISSING_ETF_SESSION" for i in issues))

    def test_open_outside_range_warns(self) -> None:
        today = date(2026, 12, 31)
        now = datetime(2026, 12, 31, 21, 40, tzinfo=timezone.utc)
        market = {}
        for symbol in ALL_SYMBOLS:
            if symbol == "BTC-USD":
                market[symbol] = make_daily_bars(trend_up(300), start=today - timedelta(days=300))
            else:
                bars = make_bars(trend_up(320), start=date(2025, 10, 27))
                market[symbol] = [bar for bar in bars if bar.date <= date(2026, 12, 31)]
        last = market["SPY"][-1]
        market["SPY"][-1] = Bar(
            date=last.date,
            open=last.high + 5.0,
            high=last.high,
            low=last.low,
            close=last.close,
            volume=last.volume,
            adj_close=last.adj_close,
        )
        issues = check_market_data(market, today=today, now=now)
        self.assertTrue(any(i.code == "BAD_OPEN" for i in issues))


if __name__ == "__main__":
    unittest.main()
