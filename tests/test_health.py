import unittest
from datetime import date, timedelta

from tests.helpers import make_bars, trend_up
from trenddesk.config import ALL_SYMBOLS
from trenddesk.health import check_live_trading_disabled, check_market_data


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


if __name__ == "__main__":
    unittest.main()
