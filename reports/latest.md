# Trend desk system check

- Generated: 2026-12-27T04:41:47+00:00
- Market data as of: US ETFs 2026-12-24; BTC-USD 2026-12-26
- Mode: paper trading only
- Overall: **PASS** (0 errors, 0 warnings)

## System health

- `info` `PAPER_ONLY`: Live trading is disabled; all fills are simulated
- `info` `WEEKEND_CLOSE`: SPY last bar 2026-12-24 is the last session before the weekend/holiday
- `info` `WEEKEND_CLOSE`: QQQ last bar 2026-12-24 is the last session before the weekend/holiday
- `info` `WEEKEND_CLOSE`: IWM last bar 2026-12-24 is the last session before the weekend/holiday
- `info` `WEEKEND_CLOSE`: EFA last bar 2026-12-24 is the last session before the weekend/holiday
- `info` `WEEKEND_CLOSE`: TLT last bar 2026-12-24 is the last session before the weekend/holiday
- `info` `WEEKEND_CLOSE`: GLD last bar 2026-12-24 is the last session before the weekend/holiday
- `info` `WEEKEND_CLOSE`: SHY last bar 2026-12-24 is the last session before the weekend/holiday
- `info` `DATA_OK`: Loaded 8 symbols with usable daily bars
- `info` `SLEEVE_OK`: golden_cross_50_200: 441 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: sma200_trend: 2267 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: donchian_55_20: 1071 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: high_52w_ma200: 344 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: tsmom_12m: 276 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: dual_momentum_gem: 45 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: buy_hold_SPY: 1 trades reconstructed and ledger balanced

## Strategy research notes

- `golden_cross_50_200`: Slow SMA trend filter. Recent ETF comparisons found 50/200 slower exits held winners longer than tight Donchian exits.
- `sma200_trend`: Price vs 200-day SMA is a simple absolute trend gate; it trades more often and can whipsaw.
- `donchian_55_20`: Classic Turtle-style breakout. Tends to cut winners faster via the 20-day exit.
- `high_52w_ma200`: Enter on a 52-week high only when price is above SMA200; exit on loss of SMA200. Historically tighter drawdowns in some ETF tests.
- `tsmom_12m`: Time-series momentum: stay long while the 12-month return is positive, reviewed at month-end.
- `dual_momentum_gem`: Absolute momentum gate (SPY vs SHY) plus relative choice between SPY and EFA. The absolute gate is the drawdown-control piece.

## Strategy research snapshot

Rules reconstructed on the same 10-year daily history, next-open fills, 5 bps one-way costs.
Buy-and-hold SPY is the passive baseline. Past paper results are not a forecast.

| Strategy | Total return | CAGR | Sharpe | Max DD | Trades | Ending equity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| golden_cross_50_200 | 635.55% | 22.11% | 0.97 | -35.51% | 441 | $147,110.13 |
| sma200_trend | 610.22% | 21.68% | 0.99 | -35.51% | 2267 | $142,043.94 |
| donchian_55_20 | 453.91% | 18.69% | 1.05 | -26.19% | 1071 | $110,781.65 |
| high_52w_ma200 | 740.40% | 23.75% | 0.98 | -39.85% | 344 | $168,079.18 |
| tsmom_12m | 953.24% | 26.58% | 1.04 | -42.19% | 276 | $210,647.52 |
| dual_momentum_gem | 46.16% | 3.87% | 0.31 | -39.47% | 45 | $29,231.07 |
| buy_hold_SPY | 282.30% | 14.37% | 0.83 | -33.72% | 1 | $76,460.74 |

## Current paper positions and signals

### golden_cross_50_200

- Cash: $0.00
- Equity: $147,110.13
- Open positions:
  - SPY: qty 198.7357 @ avg 690.5298, mark 740.2300, uPnL $9,877.19
- Long signals on last close:
  - SPY: SMA50 736.4476 > SMA200 732.8497
- Last reconstructed trades:
  - 2026-12-09 SELL 471.6474 EFA @ 100.7652 (signal 2026-12-08) — golden_cross_50_200 targets SPY, QQQ
  - 2026-12-09 BUY 36.9703 QQQ @ 645.5534 (signal 2026-12-08) — golden_cross_50_200 targets SPY, QQQ
  - 2026-12-09 BUY 32.8000 SPY @ 719.8730 (signal 2026-12-08) — golden_cross_50_200 targets SPY, QQQ
  - 2026-12-16 SELL 109.4835 QQQ @ 634.2531 (signal 2026-12-15) — golden_cross_50_200 targets SPY
  - 2026-12-16 BUY 100.5883 SPY @ 689.6516 (signal 2026-12-15) — golden_cross_50_200 targets SPY

### sma200_trend

- Cash: $0.00
- Equity: $142,043.94
- Open positions:
  - SPY: qty 191.8916 @ avg 736.6200, mark 740.2300, uPnL $692.73
- Long signals on last close:
  - SPY: close 740.2300 > SMA200 732.8497
- Last reconstructed trades:
  - 2026-12-01 BUY 198.9151 SPY @ 733.1298 (signal 2026-11-30) — sma200_trend targets SPY
  - 2026-12-07 SELL 198.9151 SPY @ 722.5044 (signal 2026-12-04) — sma200_trend flat
  - 2026-12-15 BUY 1755.6524 TLT @ 81.7778 (signal 2026-12-14) — sma200_trend targets TLT
  - 2026-12-17 SELL 1755.6524 TLT @ 80.5926 (signal 2026-12-16) — sma200_trend flat
  - 2026-12-24 BUY 191.8916 SPY @ 736.6200 (signal 2026-12-23) — sma200_trend targets SPY

### donchian_55_20

- Cash: $110,781.65
- Equity: $110,781.65
- Open positions: none (flat)
- Long signals on last close: none
- Last reconstructed trades:
  - 2026-10-19 BUY 0.2304 BTC-USD @ 81853.5391 (signal 2026-10-16) — donchian_55_20 targets SPY, BTC-USD
  - 2026-10-19 BUY 24.3754 SPY @ 764.7367 (signal 2026-10-16) — donchian_55_20 targets SPY, BTC-USD
  - 2026-10-29 SELL 0.7026 BTC-USD @ 77775.1094 (signal 2026-10-28) — donchian_55_20 targets SPY
  - 2026-10-29 BUY 71.2404 SPY @ 766.2916 (signal 2026-10-28) — donchian_55_20 targets SPY
  - 2026-11-02 SELL 146.4197 SPY @ 756.9820 (signal 2026-10-30) — donchian_55_20 flat

### high_52w_ma200

- Cash: $168,079.18
- Equity: $168,079.18
- Open positions: none (flat)
- Long signals on last close: none
- Last reconstructed trades:
  - 2026-11-06 BUY 266.2851 EFA @ 100.6758 (signal 2026-11-05) — high_52w_ma200 targets SPY, EFA
  - 2026-11-06 BUY 38.5986 SPY @ 732.4321 (signal 2026-11-05) — high_52w_ma200 targets SPY, EFA
  - 2026-11-09 SELL 854.0833 EFA @ 103.2100 (signal 2026-11-06) — high_52w_ma200 targets SPY
  - 2026-11-09 BUY 119.0767 SPY @ 739.5389 (signal 2026-11-06) — high_52w_ma200 targets SPY
  - 2026-11-20 SELL 236.4364 SPY @ 711.2411 (signal 2026-11-19) — high_52w_ma200 flat

### tsmom_12m

- Cash: $0.00
- Equity: $210,647.52
- Open positions:
  - EFA: qty 521.0394 @ avg 86.6863, mark 100.6200, uPnL $7,259.99
  - IWM: qty 191.7094 @ avg 242.9597, mark 268.0700, uPnL $4,813.88
  - QQQ: qty 79.2946 @ avg 558.1414, mark 680.8400, uPnL $9,729.33
  - SPY: qty 71.3860 @ avg 617.7522, mark 740.2300, uPnL $8,743.20
- Long signals on last close:
  - SPY: hold monthly TSMOM: 12-month return 9.00% > 0
  - QQQ: hold monthly TSMOM: 12-month return 7.65% > 0
  - IWM: hold monthly TSMOM: 12-month return 11.76% > 0
  - EFA: hold monthly TSMOM: 12-month return 9.48% > 0
- Last reconstructed trades:
  - 2026-12-01 SELL 0.5795 BTC-USD @ 59621.5820 (signal 2026-11-30) — tsmom_12m targets SPY, QQQ, IWM, EFA
  - 2026-12-01 BUY 85.9505 EFA @ 100.4770 (signal 2026-11-30) — tsmom_12m targets SPY, QQQ, IWM, EFA
  - 2026-12-01 BUY 30.7296 IWM @ 273.0824 (signal 2026-11-30) — tsmom_12m targets SPY, QQQ, IWM, EFA
  - 2026-12-01 BUY 13.6230 QQQ @ 660.2278 (signal 2026-11-30) — tsmom_12m targets SPY, QQQ, IWM, EFA
  - 2026-12-01 BUY 11.5865 SPY @ 733.1298 (signal 2026-11-30) — tsmom_12m targets SPY, QQQ, IWM, EFA

### dual_momentum_gem

- Cash: $0.00
- Equity: $29,231.07
- Open positions:
  - EFA: qty 290.5096 @ avg 103.0510, mark 100.6200, uPnL $-706.24
- Long signals on last close:
  - EFA: completed month-end target EFA; book currently holds EFA
- Last reconstructed trades:
  - 2026-08-03 BUY 293.8516 EFA @ 105.0685 (signal 2026-07-31) — dual momentum month-end rebalance
  - 2026-10-01 SELL 293.8516 EFA @ 102.7429 (signal 2026-09-30) — dual momentum month-end rebalance
  - 2026-10-01 BUY 39.5878 SPY @ 761.8761 (signal 2026-09-30) — dual momentum month-end rebalance
  - 2026-11-02 SELL 39.5878 SPY @ 756.9820 (signal 2026-10-30) — dual momentum month-end rebalance
  - 2026-11-02 BUY 290.5096 EFA @ 103.0510 (signal 2026-10-30) — dual momentum month-end rebalance

## Trade control notes

- Every fill is reconstructed from published rules and Yahoo daily bars.
- Signals use the session close; fills use the next session adjusted open.
- The auditor replays cash, quantity, costs, fill dates, and fill prices.
- This desk does not send live orders.

