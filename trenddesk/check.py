from __future__ import annotations

import sys
from datetime import datetime, timezone

from trenddesk.audit import audit_sleeve
from trenddesk.backtest import run_buy_and_hold, run_dual_momentum, run_per_symbol_strategy
from trenddesk.config import RISK_SYMBOLS, SLEEVE_CASH
from trenddesk.health import load_and_check
from trenddesk.models import CheckIssue, SleeveResult
from trenddesk.report import render_markdown, write_reports
from trenddesk.strategies import PER_SYMBOL_STRATEGIES


def _payload(issues: list[CheckIssue], sleeves: list[SleeveResult], benchmark: SleeveResult, asof: str) -> dict:
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "market_asof": asof,
        "paper_only": True,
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

    equity_asof = market["SPY"][-1].date.isoformat()
    crypto_asof = market["BTC-USD"][-1].date.isoformat()
    asof = f"US ETFs {equity_asof}; BTC-USD {crypto_asof}"
    markdown = render_markdown(asof, issues, sleeves, benchmark)
    md_path, json_path = write_reports(markdown, _payload(issues, sleeves, benchmark, asof))

    errors = [i for i in issues if i.severity == "error"]
    print(markdown)
    print(f"Wrote {md_path} and {json_path}")
    return 1 if errors else 0
