import unittest

from tests.helpers import make_bars, trend_up
from trenddesk.audit import audit_sleeve
from trenddesk.backtest import run_buy_and_hold, run_per_symbol_strategy
from trenddesk.config import RISK_SYMBOLS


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

    def test_buy_and_hold_audits_clean(self) -> None:
        market = self._market()
        result = run_buy_and_hold(market["SPY"], "SPY", starting_cash=20_000)
        issues = audit_sleeve(result, market)
        errors = [i for i in issues if i.severity == "error"]
        self.assertEqual(errors, [], msg=[e.message for e in errors])


if __name__ == "__main__":
    unittest.main()
