from __future__ import annotations

from datetime import date

from trenddesk.config import COST_BPS, SLEEVE_CASH
from trenddesk.indicators import cagr, daily_returns, max_drawdown, sharpe
from trenddesk.models import Bar, Position, Signal, SleeveResult, Trade, stabilize_bar
from trenddesk.strategies import PER_SYMBOL_STRATEGIES, dual_momentum_weights


def _stable_bars(bars: list[Bar]) -> list[Bar]:
    return [stabilize_bar(bar) for bar in bars]


def _stable_market(market: dict[str, list[Bar]]) -> dict[str, list[Bar]]:
    return {symbol: _stable_bars(bars) for symbol, bars in market.items()}


def _index_map(bars: list[Bar]) -> dict[date, Bar]:
    return {bar.date: bar for bar in bars}


def _metrics(starting: float, curve: list[tuple[date, float]]) -> dict[str, float]:
    if not curve:
        return {
            "cagr": 0.0,
            "sharpe": 0.0,
            "max_drawdown": 0.0,
            "total_return": 0.0,
            "ending_equity": starting,
        }
    equity = [pt[1] for pt in curve]
    days = (curve[-1][0] - curve[0][0]).days
    # Mixed ETF/BTC books mark on weekends, so Sharpe uses a 365-day year there.
    periods = 365 if any(day.weekday() >= 5 for day, _ in curve) else 252
    return {
        "cagr": cagr(starting, equity[-1], days),
        "sharpe": sharpe(daily_returns(equity), periods=periods),
        "max_drawdown": max_drawdown(equity),
        "total_return": equity[-1] / starting - 1.0,
        "ending_equity": equity[-1],
        "trades": 0.0,
    }


class PaperBook:
    def __init__(self, strategy: str, cash: float, cost_bps: float = COST_BPS) -> None:
        self.strategy = strategy
        self.cash = cash
        self.cost_bps = cost_bps
        self.qty: dict[str, float] = {}
        self.avg: dict[str, float] = {}
        self.trades: list[Trade] = []
        self._seq = 0

    def position_qty(self, symbol: str) -> float:
        return self.qty.get(symbol, 0.0)

    def equity(self, prices: dict[str, float]) -> float:
        value = self.cash
        for symbol, qty in self.qty.items():
            value += qty * prices.get(symbol, 0.0)
        return value

    def _fill(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        signal_date: date,
        fill_date: date,
        reason: str,
    ) -> None:
        if quantity <= 1e-12:
            return
        notional = quantity * price
        cost = notional * (self.cost_bps / 10_000.0)
        if side == "BUY":
            total = notional + cost
            if total > self.cash + 1e-8:
                # Scale down to available cash.
                affordable = self.cash / (price * (1.0 + self.cost_bps / 10_000.0))
                quantity = max(0.0, affordable)
                if quantity <= 1e-12:
                    return
                notional = quantity * price
                cost = notional * (self.cost_bps / 10_000.0)
                total = notional + cost
            prev_qty = self.qty.get(symbol, 0.0)
            prev_avg = self.avg.get(symbol, 0.0)
            new_qty = prev_qty + quantity
            self.avg[symbol] = ((prev_qty * prev_avg) + notional) / new_qty
            self.qty[symbol] = new_qty
            self.cash -= total
        elif side == "SELL":
            held = self.qty.get(symbol, 0.0)
            quantity = min(quantity, held)
            if quantity <= 1e-12:
                return
            notional = quantity * price
            cost = notional * (self.cost_bps / 10_000.0)
            self.cash += notional - cost
            remain = held - quantity
            if remain <= 1e-10:
                self.qty.pop(symbol, None)
                self.avg.pop(symbol, None)
            else:
                self.qty[symbol] = remain
        else:
            raise ValueError(f"unknown side {side}")

        self._seq += 1
        self.trades.append(
            Trade(
                trade_id=f"{self.strategy}-{self._seq:05d}",
                strategy=self.strategy,
                symbol=symbol,
                side=side,
                signal_date=signal_date,
                fill_date=fill_date,
                quantity=quantity,
                price=price,
                notional=notional,
                cost=cost,
                reason=reason,
                cash_after=self.cash,
                position_after=self.qty.get(symbol, 0.0),
            )
        )

    def rebalance(
        self,
        target_weights: dict[str, float],
        prices: dict[str, float],
        signal_date: date,
        fill_date: date,
        reason: str,
        tradable: set[str] | None = None,
    ) -> None:
        equity = self.equity(prices)
        # Sell first so buys have cash.
        symbols = sorted(set(self.qty) | set(target_weights) | set(prices))
        for symbol in symbols:
            if tradable is not None and symbol not in tradable:
                continue
            price = prices.get(symbol)
            if price is None or price <= 0:
                continue
            target_value = equity * target_weights.get(symbol, 0.0)
            current_qty = self.qty.get(symbol, 0.0)
            target_qty = target_value / price
            delta = target_qty - current_qty
            if delta < -1e-10:
                self._fill(symbol, "SELL", -delta, price, signal_date, fill_date, reason)
        equity = self.equity(prices)
        for symbol in symbols:
            if tradable is not None and symbol not in tradable:
                continue
            price = prices.get(symbol)
            if price is None or price <= 0:
                continue
            target_value = equity * target_weights.get(symbol, 0.0)
            current_qty = self.qty.get(symbol, 0.0)
            target_qty = target_value / price
            delta = target_qty - current_qty
            if delta > 1e-10:
                self._fill(symbol, "BUY", delta, price, signal_date, fill_date, reason)


def _equal_weight_targets(signals: dict[str, Signal], universe: list[str]) -> dict[str, float]:
    longs = [symbol for symbol in universe if signals.get(symbol) and signals[symbol].target > 0]
    if not longs:
        return {symbol: 0.0 for symbol in universe}
    weight = 1.0 / len(longs)
    return {symbol: (weight if symbol in longs else 0.0) for symbol in universe}


def _union_calendar(series: dict[str, list[Bar]]) -> list[date]:
    days: set[date] = set()
    for bars in series.values():
        days.update(bar.date for bar in bars)
    return sorted(days)


def _pending_fill_complete(
    book: PaperBook,
    symbol: str,
    target_weight: float,
    others_waiting: bool,
) -> bool:
    held = book.position_qty(symbol)
    if target_weight <= 0:
        return held <= 1e-8
    if held <= 1e-8:
        return False
    # Cash can still be locked in names that trade on a later session.
    if others_waiting and book.cash < 1.0:
        return False
    return True


def run_per_symbol_strategy(
    strategy: str,
    market: dict[str, list[Bar]],
    universe: list[str],
    starting_cash: float = SLEEVE_CASH,
    asof: date | None = None,
) -> SleeveResult:
    fn = PER_SYMBOL_STRATEGIES[strategy]
    market = _stable_market(market)
    signal_map: dict[str, dict[date, Signal]] = {}
    bar_maps: dict[str, dict[date, Bar]] = {}
    for symbol in universe:
        bars = market[symbol]
        bar_maps[symbol] = _index_map(bars)
        if strategy == "tsmom_12m":
            signals = fn(symbol, bars, asof=asof)
        else:
            signals = fn(symbol, bars)
        signal_map[symbol] = {sig.date: sig for sig in signals}

    # Union calendar so BTC-USD can fill on weekends and US holidays.
    calendar = _union_calendar({symbol: market[symbol] for symbol in universe})
    book = PaperBook(strategy, starting_cash)
    curve: list[tuple[date, float]] = []
    pending_weights: dict[str, float] | None = None
    pending_signal_date: date | None = None
    pending_reason = ""
    pending_awaiting: set[str] | None = None
    last_targets = {symbol: 0.0 for symbol in universe}
    last_signal: dict[str, Signal] = {}
    last_close: dict[str, float] = {}
    last_open: dict[str, float] = {}

    for day in calendar:
        tradable = {symbol for symbol in universe if day in bar_maps[symbol]}
        for symbol in tradable:
            bar = bar_maps[symbol][day]
            last_open[symbol] = bar.adj_open
            last_close[symbol] = bar.adj_close
        open_prices = {symbol: last_open[symbol] for symbol in universe if symbol in last_open}
        close_prices = {symbol: last_close[symbol] for symbol in universe if symbol in last_close}

        if pending_weights is not None and pending_signal_date is not None and pending_awaiting and tradable:
            fill_prices = dict(close_prices)
            fill_prices.update({symbol: open_prices[symbol] for symbol in tradable if symbol in open_prices})
            to_fill = tradable & pending_awaiting
            if to_fill:
                book.rebalance(
                    pending_weights,
                    fill_prices,
                    pending_signal_date,
                    day,
                    pending_reason,
                    tradable=to_fill,
                )
                others_waiting = bool(pending_awaiting - to_fill)
                for symbol in list(to_fill):
                    if _pending_fill_complete(
                        book,
                        symbol,
                        pending_weights.get(symbol, 0.0),
                        others_waiting,
                    ):
                        pending_awaiting.discard(symbol)
            if not pending_awaiting:
                pending_weights = None
                pending_awaiting = None

        equity = book.equity(close_prices)
        curve.append((day, equity))

        for symbol in universe:
            if day in signal_map[symbol]:
                last_signal[symbol] = signal_map[symbol][day]
        targets = _equal_weight_targets(last_signal, universe)
        if targets != last_targets:
            pending_weights = targets
            pending_signal_date = day
            pending_awaiting = set(universe)
            longs = [s for s, w in targets.items() if w > 0]
            pending_reason = (
                f"{strategy} targets {', '.join(longs)}" if longs else f"{strategy} flat"
            )
            last_targets = targets

    close_prices = {symbol: last_close[symbol] for symbol in universe if symbol in last_close}
    positions = [
        Position(
            symbol=symbol,
            quantity=qty,
            avg_price=book.avg.get(symbol, 0.0),
            market_price=close_prices[symbol],
        )
        for symbol, qty in sorted(book.qty.items())
        if qty > 0
    ]
    today_signals = [last_signal[symbol] for symbol in universe if symbol in last_signal]
    pending = []
    if pending_weights is not None and pending_signal_date is not None:
        pending = [
            Signal(strategy, symbol, pending_signal_date, pending_weights.get(symbol, 0.0), pending_reason)
            for symbol in universe
            if pending_awaiting is None or symbol in pending_awaiting
        ]

    metrics = _metrics(starting_cash, curve)
    metrics["trades"] = float(len(book.trades))
    return SleeveResult(
        strategy=strategy,
        starting_cash=starting_cash,
        ending_equity=book.equity(close_prices),
        cash=book.cash,
        positions=positions,
        trades=book.trades,
        equity_curve=curve,
        signals_today=today_signals,
        pending=pending,
        metrics=metrics,
    )


def run_dual_momentum(
    market: dict[str, list[Bar]],
    starting_cash: float = SLEEVE_CASH,
    asof: date | None = None,
) -> SleeveResult:
    market = _stable_market(market)
    spy, efa, shy = market["SPY"], market["EFA"], market["SHY"]
    weights_by_day = dual_momentum_weights(spy, efa, shy, asof=asof)
    maps = {symbol: _index_map(market[symbol]) for symbol in ("SPY", "EFA", "SHY")}
    calendar = sorted(weights_by_day)
    book = PaperBook("dual_momentum_gem", starting_cash)
    curve: list[tuple[date, float]] = []
    pending_weights: dict[str, float] | None = None
    pending_signal_date: date | None = None
    last_weights = {"SPY": 0.0, "EFA": 0.0, "SHY": 0.0}

    for day in calendar:
        open_prices = {symbol: maps[symbol][day].adj_open for symbol in maps}
        close_prices = {symbol: maps[symbol][day].adj_close for symbol in maps}
        if pending_weights is not None and pending_signal_date is not None:
            book.rebalance(
                pending_weights,
                open_prices,
                pending_signal_date,
                day,
                "dual momentum month-end rebalance",
            )
            pending_weights = None
        curve.append((day, book.equity(close_prices)))
        today = weights_by_day[day]
        if today != last_weights:
            pending_weights = today
            pending_signal_date = day
            last_weights = dict(today)

    last_day = calendar[-1]
    close_prices = {symbol: maps[symbol][last_day].adj_close for symbol in maps}
    positions = [
        Position(symbol, qty, book.avg.get(symbol, 0.0), close_prices[symbol])
        for symbol, qty in sorted(book.qty.items())
        if qty > 0
    ]
    target_name = max(last_weights, key=last_weights.get)
    held_names = [p.symbol for p in positions] or ["cash"]
    today_signals = [
        Signal(
            "dual_momentum_gem",
            symbol,
            last_day,
            last_weights.get(symbol, 0.0),
            (
                f"completed month-end target {target_name}; "
                f"book currently holds {', '.join(held_names)}"
            ),
        )
        for symbol in ("SPY", "EFA", "SHY")
    ]
    pending = []
    if pending_weights is not None and pending_signal_date is not None:
        pending = [
            Signal(
                "dual_momentum_gem",
                symbol,
                pending_signal_date,
                pending_weights.get(symbol, 0.0),
                "pending next-open dual momentum fill",
            )
            for symbol in ("SPY", "EFA", "SHY")
        ]
    metrics = _metrics(starting_cash, curve)
    metrics["trades"] = float(len(book.trades))
    return SleeveResult(
        strategy="dual_momentum_gem",
        starting_cash=starting_cash,
        ending_equity=book.equity(close_prices),
        cash=book.cash,
        positions=positions,
        trades=book.trades,
        equity_curve=curve,
        signals_today=today_signals,
        pending=pending,
        metrics=metrics,
    )


def run_buy_and_hold(bars: list[Bar], symbol: str = "SPY", starting_cash: float = SLEEVE_CASH) -> SleeveResult:
    bars = _stable_bars(bars)
    book = PaperBook("buy_hold_" + symbol, starting_cash)
    curve: list[tuple[date, float]] = []
    first = True
    # Benchmark entry is modeled as a prior-session signal filled at the first open.
    signal_date = bars[0].date.fromordinal(bars[0].date.toordinal() - 1)
    for bar in bars:
        if first:
            book.rebalance({symbol: 1.0}, {symbol: bar.adj_open}, signal_date, bar.date, "buy and hold entry")
            first = False
        curve.append((bar.date, book.equity({symbol: bar.adj_close})))
    last = bars[-1]
    metrics = _metrics(starting_cash, curve)
    metrics["trades"] = float(len(book.trades))
    qty = book.qty.get(symbol, 0.0)
    positions = [Position(symbol, qty, book.avg.get(symbol, 0.0), last.adj_close)] if qty else []
    return SleeveResult(
        strategy="buy_hold_" + symbol,
        starting_cash=starting_cash,
        ending_equity=book.equity({symbol: last.adj_close}),
        cash=book.cash,
        positions=positions,
        trades=book.trades,
        equity_curve=curve,
        signals_today=[Signal("buy_hold_" + symbol, symbol, last.date, 1.0, "always long")],
        pending=[],
        metrics=metrics,
    )
