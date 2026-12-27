from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from trenddesk.config import CACHE_DIR, YAHOO_RANGE
from trenddesk.models import Bar

NY = ZoneInfo("America/New_York")
USER_AGENT = "Mozilla/5.0 (compatible; trenddesk/0.1; paper-research)"


class DataError(RuntimeError):
    pass


def _cache_path(symbol: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    safe = symbol.replace("/", "_")
    return CACHE_DIR / f"{safe}.json"


def fetch_yahoo_chart(symbol: str, range_: str = YAHOO_RANGE, timeout: int = 30) -> dict:
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        f"{urllib.request.quote(symbol)}?range={range_}&interval=1d&events=div%2Csplit"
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
        session = datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(NY).date()
        bars.append(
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
    bars.sort(key=lambda b: b.date)
    # Drop duplicate session dates, keep last print.
    deduped: dict[date, Bar] = {}
    for bar in bars:
        deduped[bar.date] = bar
    return [deduped[d] for d in sorted(deduped)]


def load_symbol(symbol: str, max_age_hours: float = 6.0, use_cache: bool = True) -> list[Bar]:
    path = _cache_path(symbol)
    if use_cache and path.exists():
        age_hours = (time.time() - path.stat().st_mtime) / 3600.0
        if age_hours <= max_age_hours:
            raw = json.loads(path.read_text())
            return [
                Bar(
                    date=date.fromisoformat(row["date"]),
                    open=row["open"],
                    high=row["high"],
                    low=row["low"],
                    close=row["close"],
                    volume=row["volume"],
                    adj_close=row["adj_close"],
                )
                for row in raw
            ]
    result = fetch_yahoo_chart(symbol)
    bars = parse_bars(result)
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


def load_universe(symbols: list[str], pause_s: float = 0.15) -> dict[str, list[Bar]]:
    out: dict[str, list[Bar]] = {}
    errors: dict[str, str] = {}
    for i, symbol in enumerate(symbols):
        try:
            out[symbol] = load_symbol(symbol)
        except DataError as exc:
            errors[symbol] = str(exc)
        if i < len(symbols) - 1:
            time.sleep(pause_s)
    if errors and not out:
        raise DataError("; ".join(f"{k}: {v}" for k, v in errors.items()))
    return out
