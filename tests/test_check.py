import unittest
from datetime import date

from trenddesk.check import compare_with_previous, market_fingerprint
from trenddesk.models import Bar, SleeveResult


def _bar(day: date, close: float, adj_close: float | None = None) -> Bar:
    adj = close if adj_close is None else adj_close
    return Bar(
        date=day,
        open=close,
        high=close,
        low=close,
        close=close,
        volume=1_000,
        adj_close=adj,
    )


def _sleeve() -> SleeveResult:
    return SleeveResult(
        strategy="golden_cross_50_200",
        starting_cash=20_000,
        ending_equity=20_000,
        cash=20_000,
        positions=[],
        trades=[],
        equity_curve=[],
        signals_today=[],
        pending=[],
    )


class FingerprintTests(unittest.TestCase):
    def test_yahoo_float_jitter_does_not_trigger_revision(self) -> None:
        day = date(2026, 12, 29)
        previous = {
            "data_fingerprint": market_fingerprint({"SPY": [_bar(day, 736.27, 191.39474487304688)]}),
            "sleeves": [],
        }
        current = market_fingerprint({"SPY": [_bar(day, 736.27, 191.3947296142578)]})
        issues = compare_with_previous(previous, current, [_sleeve()])
        self.assertFalse(any(i.code == "DATA_REVISION" for i in issues))

    def test_real_adjusted_price_revision_warns(self) -> None:
        day = date(2026, 12, 29)
        previous = {
            "data_fingerprint": market_fingerprint({"SPY": [_bar(day, 736.27, 736.27)]}),
            "sleeves": [],
        }
        current = market_fingerprint({"SPY": [_bar(day, 736.27, 734.01)]})
        issues = compare_with_previous(previous, current, [_sleeve()])
        self.assertTrue(any(i.code == "DATA_REVISION" for i in issues))

    def test_trade_count_change_warns_when_bars_are_unchanged(self) -> None:
        day = date(2026, 12, 29)
        previous = {
            "data_fingerprint": market_fingerprint({"SPY": [_bar(day, 736.27)]}),
            "sleeves": [{"strategy": "golden_cross_50_200", "positions": [], "signals_today": [], "trade_count": 10}],
        }
        current = market_fingerprint({"SPY": [_bar(day, 736.27)]})
        sleeve = _sleeve()
        sleeve.trades = [object()] * 12  # type: ignore[list-item]
        issues = compare_with_previous(previous, current, [sleeve])
        self.assertTrue(any(i.code == "TRADE_COUNT_CHANGE" for i in issues))

    def test_legacy_fingerprint_skips_revision_warning(self) -> None:
        current = market_fingerprint({"SPY": [_bar(date(2026, 12, 29), 736.27)]})
        previous = {
            "data_fingerprint": {
                "SPY": {
                    "bars": 1,
                    "first": "2026-12-29",
                    "last": "2026-12-29",
                    "sha256": "legacyhash00000",
                }
            },
            "sleeves": [],
        }
        issues = compare_with_previous(previous, current, [_sleeve()])
        self.assertFalse(any(i.code == "DATA_REVISION" for i in issues))
        self.assertTrue(any(i.code == "FINGERPRINT_FORMAT" for i in issues))


if __name__ == "__main__":
    unittest.main()
