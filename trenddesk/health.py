from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from trenddesk.config import ALL_SYMBOLS, LIVE_TRADING_ENABLED, MAX_BAR_AGE_DAYS, MIN_BARS
from trenddesk.data import DataError, last_completed_equity_session, load_universe
from trenddesk.indicators import is_seven_day_market
from trenddesk.models import Bar, CheckIssue


def check_live_trading_disabled() -> CheckIssue:
    if LIVE_TRADING_ENABLED:
        return CheckIssue("error", "LIVE_TRADING_ON", "Live trading flag is enabled; this desk is paper-only")
    return CheckIssue("info", "PAPER_ONLY", "Live trading is disabled; all fills are simulated")


def check_market_data(
    market: dict[str, list[Bar]],
    today: date | None = None,
    now: datetime | None = None,
) -> list[CheckIssue]:
    if now is None:
        if today is not None:
            now = datetime(today.year, today.month, today.day, 21, 0, tzinfo=timezone.utc)
        else:
            now = datetime.now(timezone.utc)
    today = today or now.astimezone(timezone.utc).date()
    issues: list[CheckIssue] = []
    missing = [symbol for symbol in ALL_SYMBOLS if symbol not in market]
    for symbol in missing:
        issues.append(CheckIssue("error", "MISSING_SYMBOL", f"No bars loaded for {symbol}"))

    for symbol, bars in market.items():
        if len(bars) < MIN_BARS:
            issues.append(
                CheckIssue("error", "SHORT_HISTORY", f"{symbol} has {len(bars)} bars; need at least {MIN_BARS}")
            )
        if not bars:
            continue
        last = bars[-1]
        age = (today - last.date).days
        weekend_gap = today.weekday() >= 5 and last.date.weekday() <= 4 and age <= 4
        if age > MAX_BAR_AGE_DAYS:
            issues.append(
                CheckIssue(
                    "error",
                    "STALE_DATA",
                    f"{symbol} last bar {last.date.isoformat()} is {age} days old",
                )
            )
        elif weekend_gap:
            issues.append(
                CheckIssue(
                    "info",
                    "WEEKEND_CLOSE",
                    f"{symbol} last bar {last.date.isoformat()} is the last session before the weekend/holiday",
                )
            )
        elif age > 4:
            issues.append(
                CheckIssue(
                    "warning",
                    "WEEKEND_OR_HOLIDAY",
                    f"{symbol} last bar {last.date.isoformat()} is {age} days old (weekend/holiday possible)",
                )
            )
        if symbol != "BTC-USD" and not is_seven_day_market(bars):
            expected_equity = last_completed_equity_session(now)
            if last.date < expected_equity and age <= MAX_BAR_AGE_DAYS:
                issues.append(
                    CheckIssue(
                        "warning",
                        "MISSING_ETF_SESSION",
                        f"{symbol} last completed bar {last.date.isoformat()} is behind {expected_equity.isoformat()}",
                    )
                )
        if last.close <= 0 or last.adj_close <= 0 or last.open <= 0:
            issues.append(CheckIssue("error", "BAD_PRICE", f"{symbol} last bar has a non-positive price"))
        if last.high < last.low:
            issues.append(CheckIssue("error", "BAD_RANGE", f"{symbol} last bar high < low"))
        if last.open > last.high + 1e-9 or last.open < last.low - 1e-9:
            issues.append(
                CheckIssue(
                    "warning",
                    "BAD_OPEN",
                    f"{symbol} last bar open {last.open:.4f} is outside high/low {last.low:.4f}-{last.high:.4f}",
                )
            )
        dates = [bar.date for bar in bars]
        if dates != sorted(dates):
            issues.append(CheckIssue("error", "UNSORTED_BARS", f"{symbol} bars are not sorted by date"))
        if len(dates) != len(set(dates)):
            issues.append(CheckIssue("error", "DUPLICATE_BARS", f"{symbol} has duplicate session dates"))
        none_like = [bar for bar in bars[-10:] if bar.close != bar.close]
        if none_like:
            issues.append(CheckIssue("error", "NAN_CLOSE", f"{symbol} has NaN closes in the last 10 bars"))
        if symbol == "BTC-USD" or is_seven_day_market(bars):
            expected_last = today - timedelta(days=1)
            if last.date < expected_last:
                issues.append(
                    CheckIssue(
                        "warning",
                        "MISSING_CRYPTO_SESSION",
                        f"{symbol} last completed bar {last.date.isoformat()} is behind {expected_last.isoformat()}",
                    )
                )
            recent = bars[-15:] if len(bars) >= 15 else bars
            for prev, nxt in zip(recent, recent[1:]):
                gap = (nxt.date - prev.date).days
                if gap > 1:
                    issues.append(
                        CheckIssue(
                            "warning",
                            "CRYPTO_GAP",
                            f"{symbol} missing {gap - 1} completed session(s) between {prev.date.isoformat()} and {nxt.date.isoformat()}",
                        )
                    )

    if not any(issue.severity == "error" for issue in issues):
        issues.append(CheckIssue("info", "DATA_OK", f"Loaded {len(market)} symbols with usable daily bars"))
    return issues


def load_and_check(today: date | None = None) -> tuple[dict[str, list[Bar]], list[CheckIssue]]:
    issues = [check_live_trading_disabled()]
    try:
        market = load_universe(ALL_SYMBOLS)
    except DataError as exc:
        issues.append(CheckIssue("error", "DATA_FETCH", str(exc)))
        return {}, issues
    issues.extend(check_market_data(market, today=today, now=datetime.now(timezone.utc)))
    return market, issues
