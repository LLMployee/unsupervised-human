from __future__ import annotations

from datetime import date

from trenddesk.config import COST_BPS
from trenddesk.models import Bar, CheckIssue, SleeveResult, Trade


def _bar_map(bars: list[Bar]) -> dict[date, Bar]:
    return {bar.date: bar for bar in bars}


def audit_sleeve(result: SleeveResult, market: dict[str, list[Bar]]) -> list[CheckIssue]:
    issues: list[CheckIssue] = []
    cash = result.starting_cash
    qty: dict[str, float] = {}
    prev_fill: date | None = None
    maps = {symbol: _bar_map(bars) for symbol, bars in market.items()}

    if result.cash < -1e-6:
        issues.append(CheckIssue("error", "NEGATIVE_CASH", f"{result.strategy} cash is negative: {result.cash:.4f}"))

    for trade in result.trades:
        issues.extend(_audit_trade(trade, maps, prev_fill))
        prev_fill = trade.fill_date

        if trade.side == "BUY":
            cash -= trade.notional + trade.cost
            qty[trade.symbol] = qty.get(trade.symbol, 0.0) + trade.quantity
        elif trade.side == "SELL":
            held = qty.get(trade.symbol, 0.0)
            if trade.quantity - held > 1e-6:
                issues.append(
                    CheckIssue(
                        "error",
                        "OVERSELL",
                        f"{trade.trade_id} sells {trade.quantity:.6f} but held {held:.6f}",
                    )
                )
            cash += trade.notional - trade.cost
            remain = held - trade.quantity
            if remain <= 1e-8:
                qty.pop(trade.symbol, None)
            else:
                qty[trade.symbol] = remain
        else:
            issues.append(CheckIssue("error", "BAD_SIDE", f"{trade.trade_id} has side {trade.side}"))

        if abs(cash - trade.cash_after) > 1e-4:
            issues.append(
                CheckIssue(
                    "error",
                    "CASH_MISMATCH",
                    f"{trade.trade_id} cash_after {trade.cash_after:.4f} != replay {cash:.4f}",
                )
            )
        if abs(qty.get(trade.symbol, 0.0) - trade.position_after) > 1e-6:
            issues.append(
                CheckIssue(
                    "error",
                    "POSITION_MISMATCH",
                    f"{trade.trade_id} position_after {trade.position_after:.6f} != replay {qty.get(trade.symbol, 0.0):.6f}",
                )
            )
        if cash < -1e-4:
            issues.append(CheckIssue("error", "CASH_OVERDRAFT", f"{trade.trade_id} overdrew cash to {cash:.4f}"))

    if abs(cash - result.cash) > 1e-3:
        issues.append(
            CheckIssue(
                "error",
                "ENDING_CASH_MISMATCH",
                f"{result.strategy} ending cash {result.cash:.4f} != replay {cash:.4f}",
            )
        )

    marked = cash
    last_prices: dict[str, float] = {}
    asof = result.equity_curve[-1][0] if result.equity_curve else None
    for symbol, bars in market.items():
        if not bars:
            continue
        if asof is not None and asof in maps.get(symbol, {}):
            last_prices[symbol] = maps[symbol][asof].adj_close
        else:
            last_prices[symbol] = bars[-1].adj_close
    for symbol, held in qty.items():
        marked += held * last_prices.get(symbol, 0.0)
        book_pos = next((p for p in result.positions if p.symbol == symbol), None)
        if book_pos is None:
            issues.append(CheckIssue("error", "MISSING_POSITION", f"{result.strategy} replay holds {symbol} but book does not"))
        elif abs(book_pos.quantity - held) > 1e-6:
            issues.append(
                CheckIssue(
                    "error",
                    "BOOK_QTY_MISMATCH",
                    f"{result.strategy} {symbol} book {book_pos.quantity:.6f} != replay {held:.6f}",
                )
            )

    if abs(marked - result.ending_equity) > 0.05:
        issues.append(
            CheckIssue(
                "error",
                "EQUITY_MISMATCH",
                f"{result.strategy} ending equity {result.ending_equity:.4f} != marked replay {marked:.4f}",
            )
        )

    if result.equity_curve:
        peak = result.equity_curve[0][1]
        for day, equity in result.equity_curve:
            if equity <= 0:
                issues.append(CheckIssue("error", "NONPOSITIVE_EQUITY", f"{result.strategy} equity {equity:.4f} on {day}"))
            peak = max(peak, equity)

    if not issues:
        issues.append(
            CheckIssue(
                "info",
                "SLEEVE_OK",
                f"{result.strategy}: {len(result.trades)} trades reconstructed and ledger balanced",
            )
        )
    return issues


def _audit_trade(trade: Trade, maps: dict[str, dict[date, Bar]], prev_fill: date | None) -> list[CheckIssue]:
    issues: list[CheckIssue] = []
    if trade.quantity <= 0:
        issues.append(CheckIssue("error", "NONPOSITIVE_QTY", f"{trade.trade_id} quantity {trade.quantity}"))
    if trade.price <= 0:
        issues.append(CheckIssue("error", "NONPOSITIVE_PRICE", f"{trade.trade_id} price {trade.price}"))
    if trade.fill_date < trade.signal_date:
        issues.append(
            CheckIssue(
                "error",
                "LOOKAHEAD_FILL",
                f"{trade.trade_id} filled {trade.fill_date} before signal {trade.signal_date}",
            )
        )
    if trade.fill_date == trade.signal_date:
        issues.append(
            CheckIssue(
                "error",
                "SAME_BAR_FILL",
                f"{trade.trade_id} filled on the signal bar; expected next-session open",
            )
        )
    symbol_days = sorted(maps.get(trade.symbol, {}))
    next_session = next((day for day in symbol_days if day > trade.signal_date), None)
    if next_session is not None and trade.fill_date < next_session:
        issues.append(
            CheckIssue(
                "error",
                "NEXT_SESSION_FILL",
                f"{trade.trade_id} filled {trade.fill_date} before next {trade.symbol} session {next_session}",
            )
        )
    if prev_fill and trade.fill_date < prev_fill:
        issues.append(CheckIssue("error", "TIME_TRAVEL", f"{trade.trade_id} fill date moved backwards"))

    bar = maps.get(trade.symbol, {}).get(trade.fill_date)
    if bar is None:
        issues.append(CheckIssue("error", "MISSING_FILL_BAR", f"{trade.trade_id} no bar for {trade.symbol} on {trade.fill_date}"))
        return issues

    expected = bar.adj_open
    if abs(trade.price - expected) > max(0.02, expected * 0.001):
        issues.append(
            CheckIssue(
                "error",
                "FILL_PRICE",
                f"{trade.trade_id} fill {trade.price:.4f} != adj open {expected:.4f} on {trade.fill_date}",
            )
        )
    lo = min(bar.low, bar.adj_close, bar.adj_open) * 0.98
    hi = max(bar.high, bar.adj_close, bar.adj_open) * 1.02
    # Adjusted open can sit outside raw high/low after splits; use a wide sanity band.
    raw_lo = bar.low * bar.adj_factor
    raw_hi = bar.high * bar.adj_factor
    band_lo = min(lo, raw_lo) * 0.98
    band_hi = max(hi, raw_hi) * 1.02
    if not (band_lo <= trade.price <= band_hi):
        issues.append(
            CheckIssue(
                "warning",
                "FILL_OUTSIDE_RANGE",
                f"{trade.trade_id} fill {trade.price:.4f} outside adjusted range {band_lo:.4f}-{band_hi:.4f}",
            )
        )
    expected_cost = trade.notional * (COST_BPS / 10_000.0)
    if abs(trade.cost - expected_cost) > 1e-4:
        issues.append(
            CheckIssue(
                "error",
                "COST_MISMATCH",
                f"{trade.trade_id} cost {trade.cost:.6f} != {COST_BPS:.1f} bps of notional {expected_cost:.6f}",
            )
        )
    if abs(trade.notional - trade.quantity * trade.price) > 1e-6:
        issues.append(CheckIssue("error", "NOTIONAL_MISMATCH", f"{trade.trade_id} notional does not equal qty * price"))
    return issues
