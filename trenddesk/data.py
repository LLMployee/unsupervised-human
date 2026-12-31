from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from trenddesk.config import CACHE_DIR, CACHE_MAX_AGE_HOURS, YAHOO_RANGE
from trenddesk.models import Bar, stabilize_bar

NY = ZoneInfo("America/New_York")
USER_AGENT = "Mozilla/5.0 (compatible; trenddesk/0.1; paper-research)"
# Cash-session holidays for the paper ETF universe. Early closes still print a daily bar.
NYSE_HOLIDAYS = frozenset(
    {
        date(2026, 1, 1),
        date(2026, 1, 19),
        date(2026, 2, 16),
        date(2026, 4, 3),
        date(2026, 5, 25),
        date(2026, 6, 19),
        date(2026, 7, 3),
        date(2026, 9, 7),
        date(2026, 11, 26),
        date(2026, 12, 25),
        date(2027, 1, 1),
        date(2027, 1, 18),
        date(2027, 2, 15),
        date(2027, 3, 26),
        date(2027, 5, 31),
        date(2027, 6, 18),
        date(2027, 7, 5),
        date(2027, 9, 6),
        date(2027, 11, 25),
        date(2027, 12, 24),
    }
)


class DataError(RuntimeError):
    pass


def _cache_path(symbol: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    safe = symbol.replace("/", "_")
    return CACHE_DIR / f"{safe}.json"


HourlyLoader = Callable[[str, date], list[Bar]]


def fetch_yahoo_chart(
    symbol: str,
    range_: str = YAHOO_RANGE,
    timeout: int = 30,
    interval: str = "1d",
    period1: int | None = None,
    period2: int | None = None,
) -> dict:
    query = f"interval={interval}&events=div%2Csplit"
    if period1 is not None and period2 is not None:
        query = f"period1={period1}&period2={period2}&{query}"
    else:
        query = f"range={range_}&{query}"
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        f"{urllib.request.quote(symbol)}?{query}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise DataError(f"Yahoo Finance request failed for {symbol}: {exc}") from exc
    chart = payload.get("chart") or {}
    if chart.get("error"):
        raise DataError(f"Yahoo Finance error for {symbol}: {chart['error']}")
    results = chart.get("result") or []
    if not results:
        raise DataError(f"Yahoo Finance returned no result for {symbol}")
    return results[0]


def exchange_tz(result: dict):
    meta = result.get("meta") or {}
    name = meta.get("exchangeTimezoneName") or "America/New_York"
    if name in {"UTC", "Etc/UTC", "GMT"}:
        return timezone.utc
    try:
        return ZoneInfo(name)
    except Exception:
        return NY


def parse_bars(result: dict) -> list[Bar]:
    timestamps = result.get("timestamp") or []
    indicators = result.get("indicators") or {}
    quote = (indicators.get("quote") or [{}])[0]
    adj_block = (indicators.get("adjclose") or [{}])[0]
    opens = quote.get("open") or []
    highs = quote.get("high") or []
    lows = quote.get("low") or []
    closes = quote.get("close") or []
    volumes = quote.get("volume") or []
    adj = adj_block.get("adjclose") or closes
    tz = exchange_tz(result)

    bars: list[Bar] = []
    for i, ts in enumerate(timestamps):
        values = [
            opens[i] if i < len(opens) else None,
            highs[i] if i < len(highs) else None,
            lows[i] if i < len(lows) else None,
            closes[i] if i < len(closes) else None,
            adj[i] if i < len(adj) else None,
        ]
        if any(v is None for v in values):
            continue
        volume = volumes[i] if i < len(volumes) and volumes[i] is not None else 0.0
        session = datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(tz).date()
        bars.append(
            stabilize_bar(
                Bar(
                    date=session,
                    open=float(values[0]),
                    high=float(values[1]),
                    low=float(values[2]),
                    close=float(values[3]),
                    volume=float(volume),
                    adj_close=float(values[4]),
                )
            )
        )
    bars.sort(key=lambda b: b.date)
    # Drop duplicate session dates, keep last print.
    deduped: dict[date, Bar] = {}
    for bar in bars:
        deduped[bar.date] = bar
    return [deduped[d] for d in sorted(deduped)]


def _is_crypto_chart(result: dict) -> bool:
    meta = result.get("meta") or {}
    instrument = str(meta.get("instrumentType") or "").upper()
    tz = exchange_tz(result)
    return instrument == "CRYPTOCURRENCY" or tz is timezone.utc


def _raw_session_values(result: dict) -> list[tuple[date, list[float | None]]]:
    timestamps = result.get("timestamp") or []
    indicators = result.get("indicators") or {}
    quote = (indicators.get("quote") or [{}])[0]
    adj_block = (indicators.get("adjclose") or [{}])[0]
    opens = quote.get("open") or []
    highs = quote.get("high") or []
    lows = quote.get("low") or []
    closes = quote.get("close") or []
    adj = adj_block.get("adjclose") or closes
    tz = exchange_tz(result)
    rows: list[tuple[date, list[float | None]]] = []
    for i, ts in enumerate(timestamps):
        session = datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(tz).date()
        values = [
            opens[i] if i < len(opens) else None,
            highs[i] if i < len(highs) else None,
            lows[i] if i < len(lows) else None,
            closes[i] if i < len(closes) else None,
            adj[i] if i < len(adj) else None,
        ]
        rows.append((session, values))
    return rows


def parse_hourly_bars(result: dict) -> list[tuple[datetime, Bar]]:
    timestamps = result.get("timestamp") or []
    indicators = result.get("indicators") or {}
    quote = (indicators.get("quote") or [{}])[0]
    adj_block = (indicators.get("adjclose") or [{}])[0]
    opens = quote.get("open") or []
    highs = quote.get("high") or []
    lows = quote.get("low") or []
    closes = quote.get("close") or []
    volumes = quote.get("volume") or []
    adj = adj_block.get("adjclose") or closes
    tz = exchange_tz(result)
    rows: list[tuple[datetime, Bar]] = []
    for i, ts in enumerate(timestamps):
        values = [
            opens[i] if i < len(opens) else None,
            highs[i] if i < len(highs) else None,
            lows[i] if i < len(lows) else None,
            closes[i] if i < len(closes) else None,
            adj[i] if i < len(adj) else None,
        ]
        if any(v is None for v in values):
            continue
        volume = volumes[i] if i < len(volumes) and volumes[i] is not None else 0.0
        stamp = datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(tz)
        rows.append(
            (
                stamp,
                stabilize_bar(
                    Bar(
                        date=stamp.date(),
                        open=float(values[0]),
                        high=float(values[1]),
                        low=float(values[2]),
                        close=float(values[3]),
                        volume=float(volume),
                        adj_close=float(values[4]),
                    )
                ),
            )
        )
    rows.sort(key=lambda item: item[0])
    return rows


def last_completed_equity_session(now: datetime | None = None) -> date:
    """Last NYSE cash session that should already have a completed daily bar."""
    now = now or datetime.now(timezone.utc)
    local = now.astimezone(NY)
    day = local.date()
    if day.weekday() >= 5 or day in NYSE_HOLIDAYS or (local.hour, local.minute) < (16, 0):
        day -= timedelta(days=1)
    while day.weekday() >= 5 or day in NYSE_HOLIDAYS:
        day -= timedelta(days=1)
    return day


def last_completed_crypto_session(now: datetime | None = None) -> date:
    now = now or datetime.now(timezone.utc)
    return now.astimezone(timezone.utc).date() - timedelta(days=1)


def fetch_hourly_bars(symbol: str, day: date) -> list[Bar]:
    start = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    result = fetch_yahoo_chart(
        symbol,
        interval="1h",
        period1=int(start.timestamp()),
        period2=int(end.timestamp()),
    )
    return [bar for stamp, bar in parse_hourly_bars(result) if stamp.date() == day]


def _hourly_range(hourly: list[Bar]) -> tuple[float, float, float] | None:
    if not hourly:
        return None
    high = max(bar.high for bar in hourly)
    low = min(bar.low for bar in hourly)
    volume = sum(bar.volume for bar in hourly)
    return high, low, volume


def repair_missing_crypto_bars(
    bars: list[Bar],
    result: dict,
    symbol: str = "BTC-USD",
    now: datetime | None = None,
    hourly_loader: HourlyLoader | None = None,
) -> list[Bar]:
    """Rebuild a completed crypto daily bar when Yahoo prints a null session.

    Yahoo BTC daily opens match the previous close, and a completed close matches
    the next session open. Hourly bars fill the high/low range when available.
    Incomplete current-session bars stay unrepaired so they can still be dropped.
    """
    if not bars or not _is_crypto_chart(result):
        return bars
    now = now or datetime.now(timezone.utc)
    utc_today = now.astimezone(timezone.utc).date()
    by_date = {bar.date: bar for bar in bars}
    raw_rows = _raw_session_values(result)
    raw_by_date = {session: values for session, values in raw_rows}
    missing = [
        session
        for session, values in raw_rows
        if session < utc_today and session not in by_date and any(v is None for v in values)
    ]
    if not missing:
        return bars

    loader = hourly_loader or fetch_hourly_bars
    repaired = dict(by_date)
    for session in missing:
        prev_days = [day for day in repaired if day < session]
        next_days = [day for day in raw_by_date if day > session]
        prev_bar = repaired[max(prev_days)] if prev_days else None
        next_values = raw_by_date[min(next_days)] if next_days else None
        next_open = None if next_values is None else next_values[0]
        hourly: list[Bar] = []
        try:
            hourly = loader(symbol, session)
        except DataError:
            hourly = []
        hourly_stats = _hourly_range(hourly)
        open_px = prev_bar.close if prev_bar is not None else (hourly[0].open if hourly else None)
        close_px = float(next_open) if next_open is not None else (hourly[-1].close if hourly else None)
        if open_px is None or close_px is None:
            continue
        high_px = max(open_px, close_px)
        low_px = min(open_px, close_px)
        volume = 0.0
        if hourly_stats is not None:
            high_px = max(high_px, hourly_stats[0])
            low_px = min(low_px, hourly_stats[1])
            volume = hourly_stats[2]
        repaired[session] = stabilize_bar(
            Bar(
                date=session,
                open=float(open_px),
                high=float(high_px),
                low=float(low_px),
                close=float(close_px),
                volume=float(volume),
                adj_close=float(close_px),
            )
        )
    return [repaired[day] for day in sorted(repaired)]


def _session_is_complete(session: date, result: dict, now: datetime) -> bool:
    tz = exchange_tz(result)
    if _is_crypto_chart(result):
        return session < now.astimezone(timezone.utc).date()
    local_now = now.astimezone(tz)
    if session < local_now.date():
        return True
    return session == local_now.date() and (local_now.hour, local_now.minute) >= (16, 0)


def _meta_close_for_session(result: dict, session: date, now: datetime) -> float | None:
    """Use Yahoo's regular-market print only when it belongs to this completed session."""
    if not _session_is_complete(session, result, now):
        return None
    meta = result.get("meta") or {}
    price = meta.get("regularMarketPrice")
    stamp = meta.get("regularMarketTime")
    if price is None or stamp is None:
        return None
    tz = exchange_tz(result)
    printed = datetime.fromtimestamp(int(stamp), tz=timezone.utc).astimezone(tz)
    if printed.date() != session:
        return None
    return float(price)


def repair_missing_etf_bars(
    bars: list[Bar],
    result: dict,
    symbol: str = "SPY",
    now: datetime | None = None,
    hourly_loader: HourlyLoader | None = None,
) -> list[Bar]:
    """Rebuild a completed ETF daily bar when Yahoo prints a null close.

    Recent Yahoo ETF holes often keep the session open/high/low and drop only the
    close. The cash close is the last hourly print, or the regular-market price
    when that print still belongs to the completed session. Next-session opens
    are not used: ETF opens are not the previous close.
    """
    if not bars or _is_crypto_chart(result):
        return bars
    now = now or datetime.now(timezone.utc)
    by_date = {bar.date: bar for bar in bars}
    raw_rows = _raw_session_values(result)
    raw_by_date = {session: values for session, values in raw_rows}
    missing = [
        session
        for session, values in raw_rows
        if session not in by_date and any(v is None for v in values) and _session_is_complete(session, result, now)
    ]
    if not missing:
        return bars

    loader = hourly_loader or fetch_hourly_bars
    repaired = dict(by_date)
    for session in missing:
        raw = raw_by_date.get(session) or [None, None, None, None, None]
        prev_days = [day for day in repaired if day < session]
        prev_bar = repaired[max(prev_days)] if prev_days else None
        hourly: list[Bar] = []
        try:
            hourly = loader(symbol, session)
        except DataError:
            hourly = []
        hourly_stats = _hourly_range(hourly)
        open_px = raw[0] if raw[0] is not None else (prev_bar.close if prev_bar is not None else None)
        if open_px is None and hourly:
            open_px = hourly[0].open
        close_px = raw[3]
        if close_px is None and hourly:
            close_px = hourly[-1].close
        if close_px is None:
            close_px = _meta_close_for_session(result, session, now)
        if open_px is None or close_px is None:
            continue
        high_px = raw[1] if raw[1] is not None else max(float(open_px), float(close_px))
        low_px = raw[2] if raw[2] is not None else min(float(open_px), float(close_px))
        volume = 0.0
        if hourly_stats is not None:
            high_px = max(float(high_px), hourly_stats[0])
            low_px = min(float(low_px), hourly_stats[1])
            volume = hourly_stats[2]
        adj_px = raw[4]
        if adj_px is None:
            if prev_bar is not None and prev_bar.close:
                adj_px = float(close_px) * (prev_bar.adj_close / prev_bar.close)
            else:
                adj_px = float(close_px)
        repaired[session] = stabilize_bar(
            Bar(
                date=session,
                open=float(open_px),
                high=float(high_px),
                low=float(low_px),
                close=float(close_px),
                volume=float(volume),
                adj_close=float(adj_px),
            )
        )
    return [repaired[day] for day in sorted(repaired)]


def repair_missing_daily_bars(
    bars: list[Bar],
    result: dict,
    symbol: str,
    now: datetime | None = None,
    hourly_loader: HourlyLoader | None = None,
) -> list[Bar]:
    if _is_crypto_chart(result):
        return repair_missing_crypto_bars(
            bars, result, symbol=symbol, now=now, hourly_loader=hourly_loader
        )
    return repair_missing_etf_bars(bars, result, symbol=symbol, now=now, hourly_loader=hourly_loader)


def _open_outside_range(bar: Bar) -> bool:
    return bar.open > bar.high + 1e-9 or bar.open < bar.low - 1e-9


def _replace_open(bar: Bar, new_open: float) -> Bar:
    open_px = float(new_open)
    return stabilize_bar(
        Bar(
            date=bar.date,
            open=open_px,
            high=max(bar.high, open_px),
            low=min(bar.low, open_px),
            close=bar.close,
            volume=bar.volume,
            adj_close=bar.adj_close,
        )
    )


def repair_stale_completed_opens(
    bars: list[Bar],
    result: dict,
    symbol: str,
    now: datetime | None = None,
    hourly_loader: HourlyLoader | None = None,
) -> list[Bar]:
    """Replace a stale completed-session open with the venue's actual open.

    Yahoo can copy the previous ETF session open onto the current daily bar.
    During the cash session that print is dropped as incomplete. After the
    close it would become the next-open fill price, so completed ETF opens
    are checked against the first hourly print. BTC-USD daily opens match
    the previous completed close.
    """
    if not bars:
        return bars
    now = now or datetime.now(timezone.utc)
    loader = hourly_loader or fetch_hourly_bars
    repaired = {bar.date: bar for bar in bars}

    if _is_crypto_chart(result):
        completed = [bar for bar in bars if _session_is_complete(bar.date, result, now)]
        if len(completed) >= 2:
            prev, last = completed[-2], completed[-1]
            if abs(last.open - prev.close) > 0.01:
                repaired[last.date] = _replace_open(last, prev.close)
        return [repaired[day] for day in sorted(repaired)]

    completed = [bar for bar in bars if _session_is_complete(bar.date, result, now)]
    last_completed = completed[-1].date if completed else None
    for bar in bars:
        if not _session_is_complete(bar.date, result, now):
            continue
        if not (_open_outside_range(bar) or bar.date == last_completed):
            continue
        hourly: list[Bar] = []
        try:
            hourly = loader(symbol, bar.date)
        except DataError:
            hourly = []
        if not hourly:
            continue
        hourly_open = float(hourly[0].open)
        if abs(bar.open - hourly_open) <= 0.01 and not _open_outside_range(bar):
            continue
        repaired[bar.date] = _replace_open(bar, hourly_open)
    return [repaired[day] for day in sorted(repaired)]


def drop_incomplete_bars(bars: list[Bar], result: dict, now: datetime | None = None) -> list[Bar]:
    """Keep only completed daily bars.

    Yahoo includes the current session while it is still printing. ETF signals
    must wait for the cash close; crypto daily bars are complete after the UTC day.
    """
    if not bars:
        return bars
    meta = result.get("meta") or {}
    tz = exchange_tz(result)
    now = now or datetime.now(tz)
    instrument = str(meta.get("instrumentType") or "").upper()
    last = bars[-1]
    if instrument == "CRYPTOCURRENCY" or tz is timezone.utc:
        utc_today = now.astimezone(timezone.utc).date()
        if last.date >= utc_today:
            return bars[:-1]
        return bars
    local_now = now.astimezone(tz)
    if last.date == local_now.date() and (local_now.hour, local_now.minute) < (16, 0):
        return bars[:-1]
    return bars


def _cached_bars_are_current(symbol: str, bars: list[Bar], now: datetime | None = None) -> bool:
    if not bars:
        return False
    now = now or datetime.now(timezone.utc)
    if symbol == "BTC-USD" or symbol.endswith("-USD"):
        return bars[-1].date >= last_completed_crypto_session(now)
    return bars[-1].date >= last_completed_equity_session(now)


def load_symbol(symbol: str, max_age_hours: float = CACHE_MAX_AGE_HOURS, use_cache: bool = True) -> list[Bar]:
    path = _cache_path(symbol)
    now = datetime.now(timezone.utc)
    if use_cache and path.exists():
        age_hours = (time.time() - path.stat().st_mtime) / 3600.0
        if age_hours <= max_age_hours:
            raw = json.loads(path.read_text())
            cached = [
                stabilize_bar(
                    Bar(
                        date=date.fromisoformat(row["date"]),
                        open=row["open"],
                        high=row["high"],
                        low=row["low"],
                        close=row["close"],
                        volume=row["volume"],
                        adj_close=row["adj_close"],
                    )
                )
                for row in raw
            ]
            if _cached_bars_are_current(symbol, cached, now=now):
                return cached
    result = fetch_yahoo_chart(symbol)
    bars = repair_missing_daily_bars(parse_bars(result), result, symbol=symbol, now=now)
    bars = drop_incomplete_bars(bars, result, now=now)
    bars = repair_stale_completed_opens(bars, result, symbol=symbol, now=now)
    if not bars:
        raise DataError(f"No usable bars for {symbol}")
    path.write_text(
        json.dumps(
            [
                {
                    "date": bar.date.isoformat(),
                    "open": bar.open,
                    "high": bar.high,
                    "low": bar.low,
                    "close": bar.close,
                    "volume": bar.volume,
                    "adj_close": bar.adj_close,
                }
                for bar in bars
            ]
        )
    )
    return bars


def load_universe(
    symbols: list[str],
    pause_s: float = 0.15,
    max_age_hours: float = CACHE_MAX_AGE_HOURS,
) -> dict[str, list[Bar]]:
    out: dict[str, list[Bar]] = {}
    errors: dict[str, str] = {}
    for i, symbol in enumerate(symbols):
        try:
            out[symbol] = load_symbol(symbol, max_age_hours=max_age_hours)
        except DataError as exc:
            errors[symbol] = str(exc)
        if i < len(symbols) - 1:
            time.sleep(pause_s)
    if errors and not out:
        raise DataError("; ".join(f"{k}: {v}" for k, v in errors.items()))
    return out
