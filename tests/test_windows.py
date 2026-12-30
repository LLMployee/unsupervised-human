import unittest
from datetime import date, timedelta

from trenddesk.indicators import is_seven_day_market, lookback_close, window_high_close
from trenddesk.models import Bar
from trenddesk.strategies import high_52w, tsmom_12m
from tests.helpers import make_bars, trend_up


def make_daily_bars(closes: list[float], start: date = date(2024, 1, 1)) -> list[Bar]:
    bars: list[Bar] = []
    day = start
    prev = closes[0]
    for close in closes:
        bars.append(
            Bar(
                date=day,
                open=prev,
                high=max(prev, close) * 1.01,
                low=min(prev, close) * 0.99,
                close=close,
                volume=1_000_000,
                adj_close=close,
            )
        )
        prev = close
        day += timedelta(days=1)
    return bars


class WindowTests(unittest.TestCase):
    def test_weekday_bars_are_not_seven_day(self) -> None:
        bars = make_bars(trend_up(80))
        self.assertFalse(is_seven_day_market(bars))

    def test_daily_bars_are_seven_day(self) -> None:
        bars = make_daily_bars(trend_up(80))
        self.assertTrue(is_seven_day_market(bars))

    def test_crypto_lookback_uses_calendar_year(self) -> None:
        # 365-day return negative, 252-bar return positive: the two windows disagree.
        closes = [200.0] * 120 + [200.0 - i * 2.0 for i in range(60)] + [82.0 + i * 0.4 for i in range(220)]
        bars = make_daily_bars(closes)
        last = len(bars) - 1
        session_prior = bars[last - 252].adj_close
        calendar_prior = lookback_close(bars, last, sessions=252, calendar_days=365)
        self.assertIsNotNone(calendar_prior)
        self.assertNotAlmostEqual(session_prior, calendar_prior)
        self.assertLess(bars[last].adj_close / calendar_prior - 1.0, 0.0)
        self.assertGreater(bars[last].adj_close / session_prior - 1.0, 0.0)

    def test_tsmom_crypto_month_end_uses_calendar_return(self) -> None:
        closes = [100.0 + i * 0.4 for i in range(300)] + [220.0 - i * 1.1 for i in range(120)]
        bars = make_daily_bars(closes, start=date(2024, 1, 1))
        signals = tsmom_12m("BTC-USD", bars)
        month_ends = [s for s in signals if "12-month return" in s.reason and "hold monthly" not in s.reason]
        self.assertTrue(month_ends)
        last = month_ends[-1]
        prior = lookback_close(bars, next(i for i, b in enumerate(bars) if b.date == last.date), 252, 365)
        expected = bars[next(i for i, b in enumerate(bars) if b.date == last.date)].adj_close / prior - 1.0
        self.assertIn(f"{expected:.2%}", last.reason)

    def test_52w_high_crypto_needs_calendar_year(self) -> None:
        bars = make_daily_bars(trend_up(200))
        self.assertIsNone(window_high_close(bars, len(bars) - 1, sessions=252, calendar_days=365))
        signals = high_52w("BTC-USD", bars)
        self.assertEqual(signals[-1].target, 0.0)
        self.assertIn("warmup", signals[-1].reason)


if __name__ == "__main__":
    unittest.main()
