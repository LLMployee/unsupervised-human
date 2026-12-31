import unittest
from datetime import date

from tests.helpers import make_bars, trend_up
from trenddesk.research import live_research_notes
from trenddesk.strategies import is_completed_month_end


def _universe(n: int = 400) -> dict[str, list]:
    start = date(2025, 1, 2)
    return {
        "SPY": make_bars(trend_up(n), start=start),
        "EFA": make_bars(trend_up(n, start_px=80.0, step=0.05), start=start),
        "SHY": make_bars(trend_up(n, start_px=80.0, step=0.01), start=start),
    }


def _slice(market: dict[str, list], end: int) -> dict[str, list]:
    return {symbol: bars[:end] for symbol, bars in market.items()}


class ResearchNoteTests(unittest.TestCase):
    def test_preview_wording_before_month_end(self) -> None:
        market = _universe()
        spy = market["SPY"]
        end = len(spy)
        while end > 260 and is_completed_month_end(spy[:end], end - 1):
            end -= 1
        notes = live_research_notes(_slice(market, end))
        gem = next(note["summary"] for note in notes if note["rule"] == "dual_momentum_gem")
        self.assertIn("Preview 12-month returns", gem)
        self.assertIn("If that ranking holds at month-end", gem)
        self.assertNotIn("Official 12-month returns", gem)

    def test_official_wording_on_completed_month_end(self) -> None:
        market = _universe()
        spy = market["SPY"]
        month_ends = [
            i
            for i in range(len(spy))
            if is_completed_month_end(spy[: i + 1], i)
        ]
        self.assertTrue(month_ends)
        end = month_ends[-1] + 1
        notes = live_research_notes(_slice(market, end))
        gem = next(note["summary"] for note in notes if note["rule"] == "dual_momentum_gem")
        self.assertIn("Official 12-month returns", gem)
        self.assertIn("GEM holds", gem)
        self.assertNotIn("Preview 12-month returns", gem)
        self.assertNotIn("If that ranking holds at month-end", gem)
