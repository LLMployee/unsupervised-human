import unittest
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from trenddesk.data import (
    drop_incomplete_bars,
    last_completed_equity_session,
    parse_bars,
    repair_missing_crypto_bars,
    repair_missing_etf_bars,
    repair_stale_completed_opens,
)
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

    def test_repair_null_completed_etf_close_uses_hourly_print(self) -> None:
        stamps = [
            int(datetime(2026, 12, 29, 14, 30, tzinfo=timezone.utc).timestamp()),
            int(datetime(2026, 12, 30, 14, 30, tzinfo=timezone.utc).timestamp()),
        ]
        result = _chart(stamps, [736.27, 0.0], "America/New_York", "ETF")
        result["indicators"]["quote"][0]["open"] = [737.67, 736.42]
        result["indicators"]["quote"][0]["high"] = [738.67, 736.98]
        result["indicators"]["quote"][0]["low"] = [734.55, 726.93]
        result["indicators"]["quote"][0]["close"] = [736.27, None]
        result["indicators"]["quote"][0]["volume"] = [1, 1]
        result["indicators"]["adjclose"][0]["adjclose"] = [736.27, None]
        result["meta"]["regularMarketPrice"] = 729.61
        result["meta"]["regularMarketTime"] = int(datetime(2026, 12, 30, 21, 0, tzinfo=timezone.utc).timestamp())
        parsed = parse_bars(result)
        self.assertEqual([bar.date.isoformat() for bar in parsed], ["2026-12-29"])

        def hourly_loader(symbol: str, day: date) -> list[Bar]:
            self.assertEqual(symbol, "SPY")
            self.assertEqual(day.isoformat(), "2026-12-30")
            return [
                Bar(day, 736.42, 736.98, 726.93, 729.61, 10.0, 729.61),
            ]

        repaired = repair_missing_etf_bars(
            parsed,
            result,
            symbol="SPY",
            now=datetime(2026, 12, 31, 1, 40, tzinfo=timezone.utc),
            hourly_loader=hourly_loader,
        )
        self.assertEqual([bar.date.isoformat() for bar in repaired], ["2026-12-29", "2026-12-30"])
        day = repaired[1]
        self.assertEqual(day.open, 736.42)
        self.assertEqual(day.high, 736.98)
        self.assertEqual(day.low, 726.93)
        self.assertEqual(day.close, 729.61)
        self.assertEqual(day.adj_close, 729.61)

    def test_repair_skips_incomplete_current_etf_session(self) -> None:
        stamps = [
            int(datetime(2026, 12, 29, 14, 30, tzinfo=timezone.utc).timestamp()),
            int(datetime(2026, 12, 30, 14, 30, tzinfo=timezone.utc).timestamp()),
        ]
        result = _chart(stamps, [736.27, 0.0], "America/New_York", "ETF")
        result["indicators"]["quote"][0]["close"][1] = None
        result["indicators"]["adjclose"][0]["adjclose"][1] = None
        parsed = parse_bars(result)
        repaired = repair_missing_etf_bars(
            parsed,
            result,
            symbol="SPY",
            now=datetime(2026, 12, 30, 15, 0, tzinfo=NY),
            hourly_loader=lambda symbol, day: [],
        )
        self.assertEqual([bar.date.isoformat() for bar in repaired], ["2026-12-29"])

    def test_last_completed_equity_session_after_cash_close(self) -> None:
        self.assertEqual(
            last_completed_equity_session(datetime(2026, 12, 31, 1, 40, tzinfo=timezone.utc)).isoformat(),
            "2026-12-30",
        )
        self.assertEqual(
            last_completed_equity_session(datetime(2026, 12, 30, 15, 0, tzinfo=NY)).isoformat(),
            "2026-12-29",
        )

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

    def test_repair_stale_completed_etf_open_uses_hourly_print(self) -> None:
        stamps = [
            int(datetime(2026, 12, 30, 14, 30, tzinfo=timezone.utc).timestamp()),
            int(datetime(2026, 12, 31, 14, 30, tzinfo=timezone.utc).timestamp()),
        ]
        result = _chart(stamps, [729.61, 726.16], "America/New_York", "ETF")
        result["indicators"]["quote"][0]["open"] = [736.42, 736.42]
        result["indicators"]["quote"][0]["high"] = [736.98, 729.18]
        result["indicators"]["quote"][0]["low"] = [726.93, 725.89]
        result["indicators"]["quote"][0]["close"] = [729.61, 726.16]
        result["indicators"]["adjclose"][0]["adjclose"] = [729.61, 726.16]
        bars = parse_bars(result)
        self.assertEqual(bars[-1].open, 736.42)

        def hourly_loader(symbol: str, day: date) -> list[Bar]:
            self.assertEqual(symbol, "SPY")
            self.assertEqual(day.isoformat(), "2026-12-31")
            return [Bar(day, 728.33, 729.18, 725.89, 726.16, 10.0, 726.16)]

        repaired = repair_stale_completed_opens(
            bars,
            result,
            symbol="SPY",
            now=datetime(2026, 12, 31, 16, 5, tzinfo=NY),
            hourly_loader=hourly_loader,
        )
        self.assertEqual(repaired[-1].open, 728.33)
        self.assertEqual(repaired[-1].high, 729.18)
        self.assertEqual(repaired[-1].low, 725.89)
        self.assertEqual(repaired[0].open, 736.42)

    def test_repair_skips_incomplete_current_etf_open(self) -> None:
        stamps = [
            int(datetime(2026, 12, 30, 14, 30, tzinfo=timezone.utc).timestamp()),
            int(datetime(2026, 12, 31, 14, 30, tzinfo=timezone.utc).timestamp()),
        ]
        result = _chart(stamps, [729.61, 726.16], "America/New_York", "ETF")
        result["indicators"]["quote"][0]["open"] = [736.42, 736.42]
        result["indicators"]["quote"][0]["high"] = [736.98, 729.18]
        result["indicators"]["quote"][0]["low"] = [726.93, 725.89]
        bars = parse_bars(result)
        kept = drop_incomplete_bars(
            bars,
            result,
            now=datetime(2026, 12, 31, 11, 0, tzinfo=NY),
        )
        repaired = repair_stale_completed_opens(
            kept,
            result,
            symbol="SPY",
            now=datetime(2026, 12, 31, 11, 0, tzinfo=NY),
            hourly_loader=lambda symbol, day: [Bar(day, 736.42, 736.98, 726.93, 729.61, 10.0, 729.61)],
        )
        self.assertEqual([bar.date.isoformat() for bar in repaired], ["2026-12-30"])
        self.assertEqual(repaired[-1].open, 736.42)

    def test_repair_stale_completed_btc_open_uses_previous_close(self) -> None:
        stamps = [
            int(datetime(2026, 12, 30, tzinfo=timezone.utc).timestamp()),
            int(datetime(2026, 12, 31, tzinfo=timezone.utc).timestamp()),
        ]
        result = _chart(stamps, [49938.20, 51000.00], "UTC", "CRYPTOCURRENCY")
        result["indicators"]["quote"][0]["open"] = [48033.08, 49941.16]
        result["indicators"]["quote"][0]["high"] = [50090.23, 51566.57]
        result["indicators"]["quote"][0]["low"] = [47660.60, 49927.26]
        bars = parse_bars(result)
        repaired = repair_stale_completed_opens(
            bars,
            result,
            symbol="BTC-USD",
            now=datetime(2027, 1, 1, 0, 40, tzinfo=timezone.utc),
            hourly_loader=lambda symbol, day: [],
        )
        self.assertEqual(repaired[-1].open, 49938.20)
        self.assertEqual(repaired[0].open, 48033.08)


if __name__ == "__main__":
    unittest.main()
