from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from trenddesk.audit import audit_sleeve
from trenddesk.backtest import run_buy_and_hold, run_dual_momentum, run_per_symbol_strategy
from trenddesk.config import REPORT_DIR, RISK_SYMBOLS, SLEEVE_CASH
from trenddesk.health import load_and_check
from trenddesk.models import Bar, CheckIssue, SleeveResult
from trenddesk.report import render_markdown, write_reports
from trenddesk.strategies import PER_SYMBOL_STRATEGIES


# Yahoo adjusted prices jitter by a fraction of a cent across identical requests.
# Compare cent series with a 1-cent tolerance so that noise is not a revision.
FINGERPRINT_CENTS_TOLERANCE = 1


def _adj_close_cents(bars: list[Bar]) -> list[int]:
    return [int(round(bar.adj_close * 100.0)) for bar in bars]


def market_fingerprint(market: dict[str, list[Bar]]) -> dict[str, dict[str, object]]:
    out: dict[str, dict[str, object]] = {}
    for symbol, bars in sorted(market.items()):
        close_digest = hashlib.sha256()
        adj_digest = hashlib.sha256()
        cents = _adj_close_cents(bars)
        for bar, cent in zip(bars, cents):
            close_digest.update(f"{bar.date.isoformat()},{bar.close:.4f}\n".encode())
            adj_digest.update(f"{bar.date.isoformat()},{cent}\n".encode())
        out[symbol] = {
            "bars": len(bars),
            "first": bars[0].date.isoformat() if bars else "",
            "last": bars[-1].date.isoformat() if bars else "",
            "sha256": adj_digest.hexdigest()[:16],
            "close_sha256": close_digest.hexdigest()[:16],
            "adj_close_cents": ",".join(str(cent) for cent in cents),
        }
    return out


def _parse_cents(value: object) -> list[int] | None:
    if isinstance(value, list):
        try:
            return [int(item) for item in value]
        except (TypeError, ValueError):
            return None
    if isinstance(value, str) and value:
        try:
            return [int(item) for item in value.split(",")]
        except ValueError:
            return None
    return None


def _history_revised(old: dict, current: dict) -> bool | None:
    old_cents = _parse_cents(old.get("adj_close_cents"))
    new_cents = _parse_cents(current.get("adj_close_cents"))
    if old_cents is None or new_cents is None:
        return None
    if len(old_cents) != len(new_cents):
        return True
    return any(abs(a - b) > FINGERPRINT_CENTS_TOLERANCE for a, b in zip(old_cents, new_cents))


def _load_previous_report(path: Path = REPORT_DIR / "latest.json") -> dict | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None


def compare_with_previous(
    previous: dict | None,
    fingerprint: dict[str, dict[str, object]],
    sleeves: list[SleeveResult],
) -> list[CheckIssue]:
    if not previous:
        return [CheckIssue("info", "NO_PRIOR_REPORT", "No previous check report was available for comparison")]

    issues: list[CheckIssue] = []
    prior_fp = previous.get("data_fingerprint") or {}
    for symbol, current in fingerprint.items():
        old = prior_fp.get(symbol)
        if not old:
            continue
        if old.get("last") != current.get("last"):
            issues.append(
                CheckIssue(
                    "info",
                    "DATA_REFRESH",
                    f"{symbol} bars updated from {old.get('last')} to {current.get('last')}",
                )
            )
            continue
        revised = _history_revised(old, current)
        if revised is True:
            issues.append(
                CheckIssue(
                    "warning",
                    "DATA_REVISION",
                    f"{symbol} history changed while the last completed bar stayed {current.get('last')}",
                )
            )
        elif revised is None and old.get("sha256") != current.get("sha256"):
            issues.append(
                CheckIssue(
                    "info",
                    "FINGERPRINT_FORMAT",
                    f"{symbol} fingerprint format changed; skipped revision warning",
                )
            )

    prior_sleeves = {row.get("strategy"): row for row in previous.get("sleeves") or []}
    for sleeve in sleeves:
        old = prior_sleeves.get(sleeve.strategy)
        if not old:
            continue
        old_pos = sorted(p.get("symbol") for p in old.get("positions") or [])
        new_pos = sorted(p.symbol for p in sleeve.positions)
        if old_pos != new_pos:
            issues.append(
                CheckIssue(
                    "info",
                    "STANCE_CHANGE",
                    f"{sleeve.strategy} positions changed from {old_pos or ['flat']} to {new_pos or ['flat']}",
                )
            )
        old_longs = sorted(sig.get("symbol") for sig in old.get("signals_today") or [] if sig.get("target", 0) > 0)
        new_longs = sorted(sig.symbol for sig in sleeve.signals_today if sig.target > 0)
        if old_longs != new_longs:
            issues.append(
                CheckIssue(
                    "info",
                    "SIGNAL_CHANGE",
                    f"{sleeve.strategy} long signals changed from {old_longs or ['none']} to {new_longs or ['none']}",
                )
            )
        old_trades = old.get("trade_count")
        last_dates_unchanged = all(
            (prior_fp.get(symbol) or {}).get("last") == current.get("last")
            for symbol, current in fingerprint.items()
        )
        if last_dates_unchanged and old_trades is not None and int(old_trades) != len(sleeve.trades):
            issues.append(
                CheckIssue(
                    "warning",
                    "TRADE_COUNT_CHANGE",
                    f"{sleeve.strategy} reconstructed trades changed from {old_trades} to {len(sleeve.trades)} while last bars stayed the same",
                )
            )
    if not issues:
        issues.append(CheckIssue("info", "PRIOR_CHECK_STABLE", "No stance change versus the previous report"))
    return issues


def _payload(
    issues: list[CheckIssue],
    sleeves: list[SleeveResult],
    benchmark: SleeveResult,
    asof: str,
    fingerprint: dict[str, dict[str, str | int]],
) -> dict:
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "market_asof": asof,
        "paper_only": True,
        "data_fingerprint": fingerprint,
        "issues": [
            {"severity": i.severity, "code": i.code, "message": i.message, "context": i.context} for i in issues
        ],
        "sleeves": [
            {
                "strategy": s.strategy,
                "metrics": s.metrics,
                "cash": s.cash,
                "ending_equity": s.ending_equity,
                "positions": [
                    {
                        "symbol": p.symbol,
                        "quantity": p.quantity,
                        "avg_price": p.avg_price,
                        "market_price": p.market_price,
                    }
                    for p in s.positions
                ],
                "trade_count": len(s.trades),
                "last_trades": [t.to_dict() for t in s.trades[-10:]],
                "signals_today": [
                    {
                        "symbol": sig.symbol,
                        "date": sig.date.isoformat(),
                        "target": sig.target,
                        "reason": sig.reason,
                    }
                    for sig in s.signals_today
                ],
            }
            for s in sleeves
        ],
        "benchmark": {
            "strategy": benchmark.strategy,
            "metrics": benchmark.metrics,
            "ending_equity": benchmark.ending_equity,
        },
    }


def run_check() -> int:
    today = datetime.now(timezone.utc).date()
    previous = _load_previous_report()
    market, issues = load_and_check(today=today)
    if not market or any(i.severity == "error" and i.code in {"DATA_FETCH", "MISSING_SYMBOL"} for i in issues):
        print("System check failed during data load.", file=sys.stderr)
        for issue in issues:
            print(f"[{issue.severity}] {issue.code}: {issue.message}", file=sys.stderr)
        return 2

    sleeves: list[SleeveResult] = []
    for name in PER_SYMBOL_STRATEGIES:
        sleeves.append(run_per_symbol_strategy(name, market, RISK_SYMBOLS, starting_cash=SLEEVE_CASH))
    sleeves.append(run_dual_momentum(market, starting_cash=SLEEVE_CASH))
    benchmark = run_buy_and_hold(market["SPY"], "SPY", starting_cash=SLEEVE_CASH)

    for sleeve in sleeves + [benchmark]:
        issues.extend(audit_sleeve(sleeve, market))

    fingerprint = market_fingerprint(market)
    issues.extend(compare_with_previous(previous, fingerprint, sleeves))

    equity_asof = market["SPY"][-1].date.isoformat()
    crypto_asof = market["BTC-USD"][-1].date.isoformat()
    asof = f"US ETFs {equity_asof}; BTC-USD {crypto_asof}"
    markdown = render_markdown(asof, issues, sleeves, benchmark)
    md_path, json_path = write_reports(markdown, _payload(issues, sleeves, benchmark, asof, fingerprint))

    errors = [i for i in issues if i.severity == "error"]
    print(markdown)
    print(f"Wrote {md_path} and {json_path}")
    return 1 if errors else 0
