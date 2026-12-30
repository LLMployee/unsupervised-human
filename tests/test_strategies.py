import unittest

from tests.helpers import make_bars, trend_down, trend_up
from trenddesk.models import Bar
from trenddesk.strategies import donchian_55_20, dual_momentum_weights, golden_cross, sma200_trend, tsmom_12m


class StrategyTests(unittest.TestCase):
    def test_golden_cross_goes_long_in_uptrend(self) -> None:
        bars = make_bars(trend_up())
        signals = golden_cross("SPY", bars)
        self.assertEqual(signals[-1].target, 1.0)
        self.assertTrue(all(s.target == 0.0 for s in signals[:199]))

    def test_sma200_flat_in_downtrend(self) -> None:
        bars = make_bars(trend_down())
        signals = sma200_trend("SPY", bars)
        self.assertEqual(signals[-1].target, 0.0)

    def test_donchian_enters_on_breakout(self) -> None:
        closes = [100.0] * 60 + [110.0 + i for i in range(40)]
        bars = make_bars(closes)
        signals = donchian_55_20("SPY", bars)
        self.assertEqual(signals[-1].target, 1.0)

    def test_tsmom_long_when_year_is_up(self) -> None:
        bars = make_bars(trend_up(400))
        signals = tsmom_12m("SPY", bars)
        self.assertEqual(signals[-1].target, 1.0)

    def test_tsmom_does_not_treat_latest_bar_as_month_end(self) -> None:
        bars = make_bars(trend_up(400))
        signals = tsmom_12m("SPY", bars)
        last = signals[-1]
        prev = signals[-2]
        if last.date.month == prev.date.month:
            self.assertEqual(last.target, prev.target)
            self.assertIn("hold monthly TSMOM", last.reason)

    def test_donchian_ignores_subcent_adjusted_price_jitter(self) -> None:
        closes = [100.0] * 60 + [110.0 + i for i in range(40)]
        bars = make_bars(closes)
        jittered = [
            Bar(
                date=bar.date,
                open=bar.open,
                high=bar.high,
                low=bar.low,
                close=bar.close,
                volume=bar.volume,
                adj_close=bar.adj_close + (0.0002 if i % 2 == 0 else -0.0002),
            )
            for i, bar in enumerate(bars)
        ]
        base = donchian_55_20("SPY", bars)
        noisy = donchian_55_20("SPY", jittered)
        self.assertEqual([s.target for s in base], [s.target for s in noisy])

    def test_dual_momentum_uses_month_end_year_ago_return(self) -> None:
        spy = make_bars(trend_up(400, start_px=100, step=0.3))
        efa = make_bars(trend_up(400, start_px=80, step=0.1))
        shy = make_bars(trend_up(400, start_px=50, step=0.01))
        weights = dual_momentum_weights(spy, efa, shy)
        days = sorted(weights)
        month_ends = [day for i, day in enumerate(days) if i < len(days) - 1 and days[i + 1].month != day.month]
        last_end = month_ends[-1]
        spy_map = {bar.date: bar.adj_close for bar in spy}
        prior_month = [day for day in spy_map if day.year == last_end.year - 1 and day.month == last_end.month]
        self.assertTrue(prior_month)
        self.assertGreater(spy_map[last_end] / spy_map[max(prior_month)] - 1.0, 0.0)
        self.assertEqual(weights[last_end]["SPY"], 1.0)

    def test_dual_momentum_holds_prior_month_until_month_completes(self) -> None:
        spy = make_bars(trend_up(400, start_px=100, step=0.3))
        efa = make_bars(trend_up(400, start_px=80, step=0.1))
        shy = make_bars(trend_up(400, start_px=50, step=0.01))
        weights = dual_momentum_weights(spy, efa, shy)
        days = sorted(weights)
        last = days[-1]
        prev = days[-2]
        if last.month == prev.month:
            self.assertEqual(weights[last], weights[prev])


if __name__ == "__main__":
    unittest.main()
