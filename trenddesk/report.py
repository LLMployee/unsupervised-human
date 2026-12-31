from __future__ import annotations

import json
from pathlib import Path

from trenddesk.config import REPORT_DIR
from trenddesk.models import CheckIssue, SleeveResult, iso_now
from trenddesk.models import Bar
from trenddesk.research import RESEARCH_NOTES, live_research_notes


def _pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def _money(value: float) -> str:
    return f"${value:,.2f}"


def render_markdown(
    market_asof: str,
    issues: list[CheckIssue],
    sleeves: list[SleeveResult],
    benchmark: SleeveResult,
    market: dict[str, list[Bar]] | None = None,
) -> str:
    errors = [i for i in issues if i.severity == "error"]
    warnings = [i for i in issues if i.severity == "warning"]
    status = "FAIL" if errors else "PASS"
    lines = [
        "# Trend desk system check",
        "",
        f"- Generated: {iso_now()}",
        f"- Market data as of: {market_asof}",
        f"- Mode: paper trading only",
        f"- Overall: **{status}** ({len(errors)} errors, {len(warnings)} warnings)",
        "",
        "## System health",
        "",
    ]
    for issue in issues:
        lines.append(f"- `{issue.severity}` `{issue.code}`: {issue.message}")

    lines += [
        "",
        "## Strategy research notes",
        "",
    ]
    notes = live_research_notes(market) if market else RESEARCH_NOTES
    for note in notes:
        lines.append(f"- `{note['rule']}`: {note['summary']}")

    lines += [
        "",
        "## Strategy research snapshot",
        "",
        "Rules reconstructed on the same 10-year daily history, next-open fills, 5 bps one-way costs.",
        "Buy-and-hold SPY is the passive baseline. Past paper results are not a forecast.",
        "",
        "| Strategy | Total return | CAGR | Sharpe | Max DD | Trades | Ending equity |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    rows = sleeves + [benchmark]
    for sleeve in rows:
        m = sleeve.metrics
        lines.append(
            "| {name} | {tr} | {cagr} | {sharpe:.2f} | {dd} | {trades:.0f} | {eq} |".format(
                name=sleeve.strategy,
                tr=_pct(m.get("total_return", 0.0)),
                cagr=_pct(m.get("cagr", 0.0)),
                sharpe=m.get("sharpe", 0.0),
                dd=_pct(m.get("max_drawdown", 0.0)),
                trades=m.get("trades", 0.0),
                eq=_money(sleeve.ending_equity),
            )
        )

    lines += ["", "## Current paper positions and signals", ""]
    for sleeve in sleeves:
        lines.append(f"### {sleeve.strategy}")
        lines.append("")
        cash = 0.0 if abs(sleeve.cash) < 0.005 else sleeve.cash
        lines.append(f"- Cash: {_money(cash)}")
        lines.append(f"- Equity: {_money(sleeve.ending_equity)}")
        if sleeve.positions:
            lines.append("- Open positions:")
            for pos in sleeve.positions:
                lines.append(
                    f"  - {pos.symbol}: qty {pos.quantity:.4f} @ avg {pos.avg_price:.4f}, "
                    f"mark {pos.market_price:.4f}, uPnL {_money(pos.unrealized_pnl)}"
                )
        else:
            lines.append("- Open positions: none (flat)")
        longs = [s for s in sleeve.signals_today if s.target > 0]
        if longs:
            lines.append("- Long signals on last close:")
            for sig in longs:
                lines.append(f"  - {sig.symbol}: {sig.reason}")
        else:
            lines.append("- Long signals on last close: none")
        if sleeve.pending:
            lines.append("- Pending next-open orders:")
            for sig in sleeve.pending:
                lines.append(f"  - {sig.symbol} target {sig.target:.2f}: {sig.reason}")
        last_trades = sleeve.trades[-5:]
        if last_trades:
            lines.append("- Last reconstructed trades:")
            for trade in last_trades:
                lines.append(
                    f"  - {trade.fill_date} {trade.side} {trade.quantity:.4f} {trade.symbol} "
                    f"@ {trade.price:.4f} (signal {trade.signal_date}) — {trade.reason}"
                )
        lines.append("")

    lines += [
        "## Trade control notes",
        "",
        "- Every fill is reconstructed from published rules and Yahoo daily bars.",
        "- Signals use the session close; fills use the next session adjusted open.",
        "- BTC-USD fills use the next UTC daily bar, including weekends and US holidays.",
        "- A BTC buy can wait for the next US session when cash is still locked in ETF positions.",
        "- Incomplete current-session bars are dropped before any signal is computed.",
        "- BTC-USD daily bars are dated in UTC. Twelve-month and 52-week BTC windows use calendar days.",
        "- If Yahoo prints a completed BTC-USD session with null prices, the desk rebuilds that bar from neighboring daily anchors and hourly high/low.",
        "- If Yahoo prints a completed ETF session with a null close, the desk keeps the printed open/high/low and fills the close from that session's last hourly print.",
        "- If a completed ETF open disagrees with that session's first hourly print, the desk uses the hourly open.",
        "- BTC-USD completed opens are snapped to the previous close when Yahoo leaves a stale print.",
        "- Prices used for signals and fills are rounded to cents so Yahoo adjusted-price jitter cannot rewrite history.",
        "- If Yahoo moves an adjusted close by 1 cent versus the previous report, the desk keeps the previous cent.",
        "- History fingerprints compare adjusted closes in cents and ignore 1-cent Yahoo jitter.",
        "- GEM 12-month returns use the last session of the same month one year earlier.",
        "- Completed month-end closes are decision bars even before the next session prints.",
        "- SMA and Donchian rules use dividend-adjusted prices; unadjusted broker charts can disagree near a moving average.",
        "- The auditor replays cash, quantity, costs, fill dates, and fill prices.",
        "- This desk does not send live orders.",
        "",
    ]
    return "\n".join(lines) + "\n"


def write_reports(
    markdown: str,
    payload: dict,
    report_dir: Path = REPORT_DIR,
) -> tuple[Path, Path]:
    report_dir.mkdir(parents=True, exist_ok=True)
    md_path = report_dir / "latest.md"
    json_path = report_dir / "latest.json"
    md_path.write_text(markdown)
    json_path.write_text(json.dumps(payload, indent=2, default=str) + "\n")
    return md_path, json_path
