import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from trenddesk.data import drop_incomplete_bars, parse_bars


NY = ZoneInfo("America/New_York")


def _chart(timestamps, closes, tz_name, instrument):
    n = len(timestamps)
    return {
        "meta": {"exchangeTimezoneName": tz_name, "instrumentType": instrument},
        "timestamp": timestamps,
        "indicators": {
            "quote": [
                {
                    "open": closes,
                    "high": [c + 1 for c in closes],
                    "low": [c - 1 for c in closes],
                    "close": closes,
                    "volume": [1000] * n,
                }
            ],
            "adjclose": [{"adjclose": closes}],
        },
    }


class DataTests(unittest.TestCase):
    def test_btc_utc_midnight_keeps_utc_session_date(self) -> None:
        # 2026-12-30 00:00 UTC is still 2026-12-29 evening in New York.
        ts = int(datetime(2026, 12, 30, tzinfo=timezone.utc).timestamp())
        bars = parse_bars(_chart([ts], [48000.0], "UTC", "CRYPTOCURRENCY"))
        self.assertEqual(bars[0].date.isoformat(), "2026-12-30")

    def test_spy_session_uses_new_york_date(self) -> None:
        ts = int(datetime(2026, 12, 29, 14, 30, tzinfo=timezone.utc).timestamp())
        bars = parse_bars(_chart([ts], [736.27], "America/New_York", "ETF"))
        self.assertEqual(bars[0].date.isoformat(), "2026-12-29")

    def test_drop_incomplete_crypto_day(self) -> None:
        stamps = [
            int(datetime(2026, 12, 29, tzinfo=timezone.utc).timestamp()),
            int(datetime(2026, 12, 30, tzinfo=timezone.utc).timestamp()),
        ]
        result = _chart(stamps, [48033.0, 48683.0], "UTC", "CRYPTOCURRENCY")
        bars = parse_bars(result)
        kept = drop_incomplete_bars(
            bars,
            result,
            now=datetime(2026, 12, 30, 8, 42, tzinfo=timezone.utc),
        )
        self.assertEqual([b.date.isoformat() for b in kept], ["2026-12-29"])

    def test_drop_incomplete_etf_before_close(self) -> None:
        stamps = [
            int(datetime(2026, 12, 29, 14, 30, tzinfo=timezone.utc).timestamp()),
            int(datetime(2026, 12, 30, 14, 30, tzinfo=timezone.utc).timestamp()),
        ]
        result = _chart(stamps, [736.27, 737.0], "America/New_York", "ETF")
        bars = parse_bars(result)
        kept = drop_incomplete_bars(
            bars,
            result,
            now=datetime(2026, 12, 30, 11, 0, tzinfo=NY),
        )
        self.assertEqual([b.date.isoformat() for b in kept], ["2026-12-29"])

    def test_parse_bars_rounds_yahoo_prices_to_cents(self) -> None:
        ts = int(datetime(2026, 12, 29, 14, 30, tzinfo=timezone.utc).timestamp())
        result = _chart([ts], [736.27001953125], "America/New_York", "ETF")
        result["indicators"]["adjclose"][0]["adjclose"] = [191.39474487304688]
        bars = parse_bars(result)
        self.assertEqual(bars[0].close, 736.27)
        self.assertEqual(bars[0].adj_close, 191.39)
        self.assertEqual(bars[0].open, 736.27)

    def test_keep_etf_bar_after_close(self) -> None:
        stamps = [int(datetime(2026, 12, 30, 14, 30, tzinfo=timezone.utc).timestamp())]
        result = _chart(stamps, [737.0], "America/New_York", "ETF")
        bars = parse_bars(result)
        kept = drop_incomplete_bars(
            bars,
            result,
            now=datetime(2026, 12, 30, 16, 5, tzinfo=NY),
        )
        self.assertEqual(len(kept), 1)


if __name__ == "__main__":
    unittest.main()
