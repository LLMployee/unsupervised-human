# Trend desk system check

- Generated: 2026-12-30T09:43:15+00:00
- Market data as of: US ETFs 2026-12-29; BTC-USD 2026-12-29
- Mode: paper trading only
- Overall: **PASS** (0 errors, 0 warnings)

## System health

- `info` `PAPER_ONLY`: Live trading is disabled; all fills are simulated
- `info` `DATA_OK`: Loaded 8 symbols with usable daily bars
- `info` `SLEEVE_OK`: golden_cross_50_200: 441 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: sma200_trend: 2252 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: donchian_55_20: 1075 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: high_52w_ma200: 338 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: tsmom_12m: 255 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: dual_momentum_gem: 45 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: buy_hold_SPY: 1 trades reconstructed and ledger balanced
- `info` `PRIOR_CHECK_STABLE`: No stance change versus the previous report

## Strategy research notes

- `golden_cross_50_200`: Slow SMA trend filter. On long SPY histories the main benefit is usually a smaller crash drawdown, not extra return versus buy-and-hold. As of 29 Dec 2026 the SPY SMA50/SMA200 gap is only about 1.69 points, so a golden-cross exit is close.
- `sma200_trend`: Price vs 200-day SMA is a simple absolute trend gate. It trades more often than the golden cross and can whipsaw around the average.
- `donchian_55_20`: Classic Turtle-style breakout. Recent unlevered ETF tests often trail buy-and-hold; the 20-day exit cuts winners faster than slow SMA filters.
- `high_52w_ma200`: Enter on a 52-week high only when price is above SMA200; exit on loss of SMA200. On BTC-USD the 52-week window is 365 calendar days, not 252 daily bars.
- `tsmom_12m`: Time-series momentum: stay long while the 12-month return is positive, reviewed at month-end. ETF sleeves use 252 sessions; BTC-USD uses 365 calendar days.
- `dual_momentum_gem`: Absolute momentum gate (SPY vs SHY) plus relative choice between SPY and EFA. Public GEM trackers still hold international stocks for December 2026. As of the 29 Dec close, desk 12-month returns have SPY ahead of EFA, so the 31 Dec month-end can switch the sleeve. The 12-month gate is slow in fast crashes.
- `research_context_2026`: 2026 ETF studies of unlevered trend rules often find weaker returns than buy-and-hold after 2013, with the remaining value concentrated in drawdown control. This desk is long-only and equity-heavy, so its 10-year reconstruction can look stronger than diversified futures trend following.

## Strategy research snapshot

Rules reconstructed on the same 10-year daily history, next-open fills, 5 bps one-way costs.
Buy-and-hold SPY is the passive baseline. Past paper results are not a forecast.

| Strategy | Total return | CAGR | Sharpe | Max DD | Trades | Ending equity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| golden_cross_50_200 | 675.88% | 22.75% | 0.96 | -35.51% | 441 | $155,176.47 |
| sma200_trend | 609.42% | 21.65% | 0.96 | -35.51% | 2252 | $141,884.97 |
| donchian_55_20 | 430.60% | 18.17% | 1.02 | -25.08% | 1075 | $106,120.43 |
| high_52w_ma200 | 173.08% | 10.57% | 0.73 | -33.72% | 338 | $54,615.31 |
| tsmom_12m | 73.54% | 5.67% | 0.39 | -57.32% | 255 | $34,708.41 |
| dual_momentum_gem | 38.31% | 3.30% | 0.28 | -39.47% | 45 | $27,662.29 |
| buy_hold_SPY | 282.44% | 14.36% | 0.83 | -33.72% | 1 | $76,488.27 |

## Current paper positions and signals

### golden_cross_50_200

- Cash: $0.00
- Equity: $155,176.47
- Open positions:
  - SPY: qty 210.7603 @ avg 690.0361, mark 736.2700, uPnL $9,744.27
- Long signals on last close:
  - SPY: SMA50 735.3435 > SMA200 733.6551
- Last reconstructed trades:
  - 2026-12-09 SELL 496.5823 EFA @ 100.7652 (signal 2026-12-08) — golden_cross_50_200 targets SPY, QQQ
  - 2026-12-09 BUY 38.5875 QQQ @ 645.5534 (signal 2026-12-08) — golden_cross_50_200 targets SPY, QQQ
  - 2026-12-09 BUY 34.8366 SPY @ 719.8730 (signal 2026-12-08) — golden_cross_50_200 targets SPY, QQQ
  - 2026-12-16 SELL 116.1077 QQQ @ 634.2531 (signal 2026-12-15) — golden_cross_50_200 targets SPY
  - 2026-12-16 BUY 106.6742 SPY @ 689.6516 (signal 2026-12-15) — golden_cross_50_200 targets SPY

### sma200_trend

- Cash: $0.00
- Equity: $141,884.97
- Open positions:
  - SPY: qty 192.7078 @ avg 736.6200, mark 736.2700, uPnL $-67.44
- Long signals on last close:
  - SPY: close 736.2700 > SMA200 733.6551
- Last reconstructed trades:
  - 2026-12-01 BUY 199.7612 SPY @ 733.1298 (signal 2026-11-30) — sma200_trend targets SPY
  - 2026-12-07 SELL 199.7612 SPY @ 722.5044 (signal 2026-12-04) — sma200_trend flat
  - 2026-12-15 BUY 1763.1195 TLT @ 81.7778 (signal 2026-12-14) — sma200_trend targets TLT
  - 2026-12-17 SELL 1763.1195 TLT @ 80.5926 (signal 2026-12-16) — sma200_trend flat
  - 2026-12-24 BUY 192.7078 SPY @ 736.6200 (signal 2026-12-23) — sma200_trend targets SPY

### donchian_55_20

- Cash: $106,120.43
- Equity: $106,120.43
- Open positions: none (flat)
- Long signals on last close: none
- Last reconstructed trades:
  - 2026-10-19 BUY 0.2269 BTC-USD @ 82017.6016 (signal 2026-10-16) — donchian_55_20 targets SPY, BTC-USD
  - 2026-10-19 BUY 22.8579 SPY @ 764.7367 (signal 2026-10-16) — donchian_55_20 targets SPY, BTC-USD
  - 2026-10-30 SELL 0.6692 BTC-USD @ 77775.1094 (signal 2026-10-29) — donchian_55_20 targets SPY
  - 2026-10-30 BUY 68.5122 SPY @ 758.9057 (signal 2026-10-29) — donchian_55_20 targets SPY
  - 2026-11-02 SELL 140.2590 SPY @ 756.9820 (signal 2026-10-30) — donchian_55_20 flat

### high_52w_ma200

- Cash: $54,615.31
- Equity: $54,615.31
- Open positions: none (flat)
- Long signals on last close: none
- Last reconstructed trades:
  - 2026-11-06 BUY 86.5261 EFA @ 100.6758 (signal 2026-11-05) — high_52w_ma200 targets SPY, EFA
  - 2026-11-06 BUY 12.5422 SPY @ 732.4321 (signal 2026-11-05) — high_52w_ma200 targets SPY, EFA
  - 2026-11-09 SELL 277.5241 EFA @ 103.2100 (signal 2026-11-06) — high_52w_ma200 targets SPY
  - 2026-11-09 BUY 38.6926 SPY @ 739.5389 (signal 2026-11-06) — high_52w_ma200 targets SPY
  - 2026-11-20 SELL 76.8272 SPY @ 711.2411 (signal 2026-11-19) — high_52w_ma200 flat

### tsmom_12m

- Cash: $0.00
- Equity: $34,708.41
- Open positions:
  - EFA: qty 87.1631 @ avg 83.7407, mark 99.9000, uPnL $1,408.50
  - IWM: qty 32.0220 @ avg 236.9579, mark 266.5800, uPnL $948.56
  - QQQ: qty 12.9407 @ avg 534.3930, mark 674.7200, uPnL $1,815.93
  - SPY: qty 11.8612 @ avg 593.1318, mark 736.2700, uPnL $1,697.79
- Long signals on last close:
  - SPY: hold monthly TSMOM: 12-month return 9.00% > 0
  - QQQ: hold monthly TSMOM: 12-month return 7.65% > 0
  - IWM: hold monthly TSMOM: 12-month return 11.76% > 0
  - EFA: hold monthly TSMOM: 12-month return 9.48% > 0
- Last reconstructed trades:
  - 2026-11-02 SELL 19.6179 GLD @ 361.7400 (signal 2026-10-30) — tsmom_12m targets SPY, QQQ, IWM, EFA
  - 2026-11-02 BUY 18.0597 EFA @ 103.0510 (signal 2026-10-30) — tsmom_12m targets SPY, QQQ, IWM, EFA
  - 2026-11-02 BUY 7.0678 IWM @ 280.5023 (signal 2026-10-30) — tsmom_12m targets SPY, QQQ, IWM, EFA
  - 2026-11-02 BUY 2.3627 QQQ @ 694.1087 (signal 2026-10-30) — tsmom_12m targets SPY, QQQ, IWM, EFA
  - 2026-11-02 BUY 2.1215 SPY @ 756.9820 (signal 2026-10-30) — tsmom_12m targets SPY, QQQ, IWM, EFA

### dual_momentum_gem

- Cash: $0.00
- Equity: $27,662.29
- Open positions:
  - EFA: qty 276.8998 @ avg 103.0510, mark 99.9000, uPnL $-872.52
- Long signals on last close:
  - EFA: completed month-end target EFA; book currently holds EFA
- Last reconstructed trades:
  - 2026-08-03 BUY 280.0853 EFA @ 105.0685 (signal 2026-07-31) — dual momentum month-end rebalance
  - 2026-10-01 SELL 280.0853 EFA @ 102.7429 (signal 2026-09-30) — dual momentum month-end rebalance
  - 2026-10-01 BUY 37.7332 SPY @ 761.8761 (signal 2026-09-30) — dual momentum month-end rebalance
  - 2026-11-02 SELL 37.7332 SPY @ 756.9820 (signal 2026-10-30) — dual momentum month-end rebalance
  - 2026-11-02 BUY 276.8998 EFA @ 103.0510 (signal 2026-10-30) — dual momentum month-end rebalance

## Trade control notes

- Every fill is reconstructed from published rules and Yahoo daily bars.
- Signals use the session close; fills use the next session adjusted open.
- Incomplete current-session bars are dropped before any signal is computed.
- BTC-USD daily bars are dated in UTC. Twelve-month and 52-week BTC windows use calendar days.
- History fingerprints compare adjusted closes in cents and ignore 1-cent Yahoo jitter.
- The auditor replays cash, quantity, costs, fill dates, and fill prices.
- This desk does not send live orders.

