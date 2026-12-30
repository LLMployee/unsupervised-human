import unittest

from trenddesk.indicators import cagr, lookback_close, max_drawdown, rolling_max, sma
from tests.helpers import make_bars, trend_up


class IndicatorTests(unittest.TestCase):
    def test_sma_window(self) -> None:
        values = [1, 2, 3, 4, 5]
        out = sma(values, 3)
        self.assertEqual(out[:2], [None, None])
        self.assertAlmostEqual(out[2], 2.0)
        self.assertAlmostEqual(out[4], 4.0)

    def test_rolling_max_exclude_current(self) -> None:
        values = [1, 5, 3, 4]
        out = rolling_max(values, 2, exclude_current=True)
        self.assertIsNone(out[0])
        self.assertIsNone(out[1])
        self.assertEqual(out[2], 5)
        self.assertEqual(out[3], 5)

    def test_max_drawdown(self) -> None:
        self.assertAlmostEqual(max_drawdown([100, 120, 90, 95]), 90 / 120 - 1)

    def test_cagr_one_year_double(self) -> None:
        self.assertAlmostEqual(cagr(100, 200, 365), 1.0, places=2)

    def test_session_lookback_on_weekday_bars(self) -> None:
        bars = make_bars(trend_up(300))
        prior = lookback_close(bars, 260, sessions=252, calendar_days=365)
        self.assertAlmostEqual(prior, bars[8].adj_close)


if __name__ == "__main__":
    unittest.main()
