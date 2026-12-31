import unittest
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from trenddesk.data import drop_incomplete_bars, parse_bars, repair_missing_crypto_bars
from trenddesk.models import Bar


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

    def test_repair_null_completed_crypto_day_uses_neighbor_anchors(self) -> None:
        stamps = [
            int(datetime(2026, 12, 29, tzinfo=timezone.utc).timestamp()),
            int(datetime(2026, 12, 30, tzinfo=timezone.utc).timestamp()),
            int(datetime(2026, 12, 31, tzinfo=timezone.utc).timestamp()),
        ]
        result = _chart(stamps, [48033.08, 0.0, 49941.16], "UTC", "CRYPTOCURRENCY")
        result["indicators"]["quote"][0]["open"] = [48965.03, None, 49941.16]
        result["indicators"]["quote"][0]["high"] = [49233.66, None, 50667.58]
        result["indicators"]["quote"][0]["low"] = [47689.91, None, 49927.26]
        result["indicators"]["quote"][0]["close"] = [48033.08, None, 50678.76]
        result["indicators"]["quote"][0]["volume"] = [1, None, 1]
        result["indicators"]["adjclose"][0]["adjclose"] = [48033.08, None, 50678.76]
        parsed = parse_bars(result)
        self.assertEqual([bar.date.isoformat() for bar in parsed], ["2026-12-29", "2026-12-31"])

        def hourly_loader(symbol: str, day: date) -> list[Bar]:
            self.assertEqual(symbol, "BTC-USD")
            self.assertEqual(day.isoformat(), "2026-12-30")
            return [
                Bar(day, 48029.26, 49828.61, 47649.73, 49749.52, 10.0, 49749.52),
            ]

        repaired = repair_missing_crypto_bars(
            parsed,
            result,
            now=datetime(2026, 12, 31, 0, 40, tzinfo=timezone.utc),
            hourly_loader=hourly_loader,
        )
        self.assertEqual([bar.date.isoformat() for bar in repaired], ["2026-12-29", "2026-12-30", "2026-12-31"])
        day = repaired[1]
        self.assertEqual(day.open, 48033.08)
        self.assertEqual(day.close, 49941.16)
        self.assertEqual(day.adj_close, 49941.16)
        self.assertEqual(day.high, 49941.16)
        self.assertEqual(day.low, 47649.73)
        kept = drop_incomplete_bars(
            repaired,
            result,
            now=datetime(2026, 12, 31, 0, 40, tzinfo=timezone.utc),
        )
        self.assertEqual([bar.date.isoformat() for bar in kept], ["2026-12-29", "2026-12-30"])

    def test_repair_skips_incomplete_current_crypto_day(self) -> None:
        stamps = [
            int(datetime(2026, 12, 30, tzinfo=timezone.utc).timestamp()),
            int(datetime(2026, 12, 31, tzinfo=timezone.utc).timestamp()),
        ]
        result = _chart(stamps, [49941.16, 0.0], "UTC", "CRYPTOCURRENCY")
        result["indicators"]["quote"][0]["open"][1] = None
        result["indicators"]["quote"][0]["high"][1] = None
        result["indicators"]["quote"][0]["low"][1] = None
        result["indicators"]["quote"][0]["close"][1] = None
        result["indicators"]["adjclose"][0]["adjclose"][1] = None
        parsed = parse_bars(result)
        repaired = repair_missing_crypto_bars(
            parsed,
            result,
            now=datetime(2026, 12, 31, 0, 40, tzinfo=timezone.utc),
            hourly_loader=lambda symbol, day: [],
        )
        self.assertEqual([bar.date.isoformat() for bar in repaired], ["2026-12-30"])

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
