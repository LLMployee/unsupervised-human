from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Any

# Yahoo adjusted prices jitter below one cent across identical requests.
# Desk signals and fills use cent-rounded prices so that noise cannot rewrite history.
PRICE_DECIMALS = 2


def round_price(value: float) -> float:
    return round(float(value), PRICE_DECIMALS)


def stabilize_bar(bar: "Bar") -> "Bar":
    return Bar(
        date=bar.date,
        open=round_price(bar.open),
        high=round_price(bar.high),
        low=round_price(bar.low),
        close=round_price(bar.close),
        volume=bar.volume,
        adj_close=round_price(bar.adj_close),
    )


@dataclass(frozen=True)
class Bar:
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: float
    adj_close: float

    @property
    def adj_factor(self) -> float:
        if self.close == 0:
            return 1.0
        return self.adj_close / self.close

    @property
    def adj_open(self) -> float:
        return round_price(self.open * self.adj_factor)

    @property
    def adj_high(self) -> float:
        return round_price(self.high * self.adj_factor)

    @property
    def adj_low(self) -> float:
        return round_price(self.low * self.adj_factor)


@dataclass
class Signal:
    strategy: str
    symbol: str
    date: date
    target: float  # 0.0 flat, 1.0 long for per-symbol; portfolio uses weights separately
    reason: str


@dataclass
class Trade:
    trade_id: str
    strategy: str
    symbol: str
    side: str  # BUY or SELL
    signal_date: date
    fill_date: date
    quantity: float
    price: float
    notional: float
    cost: float
    reason: str
    cash_after: float
    position_after: float

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["signal_date"] = self.signal_date.isoformat()
        payload["fill_date"] = self.fill_date.isoformat()
        return payload


@dataclass
class Position:
    symbol: str
    quantity: float
    avg_price: float
    market_price: float

    @property
    def market_value(self) -> float:
        return self.quantity * self.market_price

    @property
    def unrealized_pnl(self) -> float:
        return (self.market_price - self.avg_price) * self.quantity


@dataclass
class SleeveResult:
    strategy: str
    starting_cash: float
    ending_equity: float
    cash: float
    positions: list[Position]
    trades: list[Trade]
    equity_curve: list[tuple[date, float]]
    signals_today: list[Signal]
    pending: list[Signal]
    metrics: dict[str, float] = field(default_factory=dict)


@dataclass
class CheckIssue:
    severity: str  # error, warning, info
    code: str
    message: str
    context: dict[str, Any] = field(default_factory=dict)


def iso_now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")
