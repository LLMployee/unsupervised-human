import unittest

from datetime import date, timedelta

from tests.helpers import make_bars, trend_up
from trenddesk.audit import audit_sleeve
from trenddesk.backtest import run_buy_and_hold, run_per_symbol_strategy
from trenddesk.config import RISK_SYMBOLS
from trenddesk.models import Bar


class BacktestAuditTests(unittest.TestCase):
    def _market(self) -> dict:
        market = {}
        for i, symbol in enumerate(RISK_SYMBOLS + ["SHY"]):
            market[symbol] = make_bars(trend_up(420, start_px=80 + i * 5, step=0.15))
        return market

    def test_golden_cross_backtest_audits_clean(self) -> None:
        market = self._market()
        result = run_per_symbol_strategy("golden_cross_50_200", market, RISK_SYMBOLS, starting_cash=20_000)
        self.assertGreater(result.metrics["trades"], 0)
        issues = audit_sleeve(result, market)
        errors = [i for i in issues if i.severity == "error"]
        self.assertEqual(errors, [], msg=[e.message for e in errors])
        self.assertGreater(result.ending_equity, 0)

    def test_fills_are_next_session(self) -> None:
        market = self._market()
        result = run_per_symbol_strategy("sma200_trend", market, RISK_SYMBOLS, starting_cash=20_000)
        for trade in result.trades:
            self.assertGreater(trade.fill_date, trade.signal_date)

    def test_btc_friday_signal_fills_saturday_open(self) -> None:
        market = self._market()
        start = date(2020, 1, 1)
        closes = [100.0] * 60 + [80.0] * 200 + [80.0 + i for i in range(80)]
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
        market["BTC-USD"] = bars
        result = run_per_symbol_strategy("sma200_trend", market, RISK_SYMBOLS, starting_cash=20_000)
        btc_trades = [trade for trade in result.trades if trade.symbol == "BTC-USD"]
        self.assertTrue(btc_trades)
        friday_signals = [trade for trade in btc_trades if trade.signal_date.weekday() == 4]
        self.assertTrue(friday_signals)
        for trade in friday_signals:
            self.assertEqual(trade.fill_date, trade.signal_date + timedelta(days=1))
            self.assertEqual(trade.fill_date.weekday(), 5)
        issues = audit_sleeve(result, market)
        errors = [issue for issue in issues if issue.severity == "error"]
        self.assertEqual(errors, [], msg=[issue.message for issue in errors])

    def test_buy_and_hold_audits_clean(self) -> None:
        market = self._market()
        result = run_buy_and_hold(market["SPY"], "SPY", starting_cash=20_000)
        issues = audit_sleeve(result, market)
        errors = [i for i in issues if i.severity == "error"]
        self.assertEqual(errors, [], msg=[e.message for e in errors])


if __name__ == "__main__":
    unittest.main()
