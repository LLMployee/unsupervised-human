# Trend desk system check

- Generated: 2026-12-30T14:46:19+00:00
- Market data as of: US ETFs 2026-12-29; BTC-USD 2026-12-29
- Mode: paper trading only
- Overall: **PASS** (0 errors, 0 warnings)

## System health

- `info` `PAPER_ONLY`: Live trading is disabled; all fills are simulated
- `info` `DATA_OK`: Loaded 8 symbols with usable daily bars
- `info` `SLEEVE_OK`: golden_cross_50_200: 441 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: sma200_trend: 2274 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: donchian_55_20: 1061 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: high_52w_ma200: 341 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: tsmom_12m: 269 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: dual_momentum_gem: 45 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: buy_hold_SPY: 1 trades reconstructed and ledger balanced
- `info` `PRIOR_CHECK_STABLE`: No stance change versus the previous report

## Strategy research notes

- `golden_cross_50_200`: Slow SMA trend filter. On long SPY histories the main benefit is usually a smaller crash drawdown, not extra return versus buy-and-hold. The desk uses dividend-adjusted closes. As of 2026-12-29 the adjusted SPY SMA50/SMA200 gap is 1.69 points. Unadjusted SMA50 is below SMA200.
- `sma200_trend`: Price vs 200-day SMA is a simple absolute trend gate. It trades more often than the golden cross and can whipsaw around the average. As of 2026-12-29 SPY's unadjusted close is below its unadjusted SMA200, while the desk's adjusted close is above SMA200.
- `donchian_55_20`: Classic Turtle-style breakout. Recent unlevered ETF tests often trail buy-and-hold; the 20-day exit cuts winners faster than slow SMA filters. Knife-edge exits sit on the channel, so the desk rounds prices to cents and keeps the previous report's adjusted cent when Yahoo only moves by 1 cent.
- `high_52w_ma200`: Enter on a 52-week high only when price is above SMA200; exit on loss of SMA200. On BTC-USD the 52-week window is 365 calendar days, not 252 daily bars.
- `tsmom_12m`: Time-series momentum: stay long while the 12-month return is positive, reviewed at month-end. ETF sleeves use 252 sessions; BTC-USD uses 365 calendar days. A finished month-end close is acted on even if the next session has not printed yet.
- `dual_momentum_gem`: Absolute momentum gate (SPY vs SHY) plus relative choice between SPY and EFA. Published GEM uses month-end to month-end 12-month returns. Public trackers still hold international stocks for December 2026. The 12-month gate is slow in fast crashes. Month-end decisions are taken on the completed month-end close so the next-open fill is not delayed a session. Preview 12-month returns as of 2026-12-29: SPY 9.17%, EFA 6.33%, SHY 1.53%. If that ranking holds at month-end, GEM would hold SPY.
- `research_context_2026`: 2026 ETF studies of unlevered trend rules often find weaker returns than buy-and-hold after 2013, with the remaining value concentrated in drawdown control. This desk is long-only and equity-heavy, so its 10-year reconstruction can look stronger than diversified futures trend following.

## Strategy research snapshot

Rules reconstructed on the same 10-year daily history, next-open fills, 5 bps one-way costs.
Buy-and-hold SPY is the passive baseline. Past paper results are not a forecast.

| Strategy | Total return | CAGR | Sharpe | Max DD | Trades | Ending equity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| golden_cross_50_200 | 673.27% | 22.71% | 0.97 | -35.51% | 441 | $154,654.28 |
| sma200_trend | 617.92% | 21.80% | 0.98 | -35.51% | 2274 | $143,584.01 |
| donchian_55_20 | 400.82% | 17.49% | 0.99 | -24.24% | 1061 | $100,163.77 |
| high_52w_ma200 | 174.78% | 10.64% | 0.73 | -33.72% | 341 | $54,956.37 |
| tsmom_12m | 89.13% | 6.58% | 0.42 | -56.62% | 269 | $37,826.75 |
| dual_momentum_gem | 61.50% | 4.91% | 0.37 | -34.56% | 45 | $32,300.71 |
| buy_hold_SPY | 282.45% | 14.36% | 0.83 | -33.72% | 1 | $76,489.14 |

## Current paper positions and signals

### golden_cross_50_200

- Cash: $0.00
- Equity: $154,654.28
- Open positions:
  - SPY: qty 210.0510 @ avg 690.1224, mark 736.2700, uPnL $9,693.35
- Long signals on last close:
  - SPY: SMA50 735.3434 > SMA200 733.6548
- Last reconstructed trades:
  - 2026-12-09 SELL 494.9345 EFA @ 100.7600 (signal 2026-12-08) — golden_cross_50_200 targets SPY, QQQ
  - 2026-12-09 BUY 38.4580 QQQ @ 645.5500 (signal 2026-12-08) — golden_cross_50_200 targets SPY, QQQ
  - 2026-12-09 BUY 34.7191 SPY @ 719.8700 (signal 2026-12-08) — golden_cross_50_200 targets SPY, QQQ
  - 2026-12-16 SELL 115.7163 QQQ @ 634.2600 (signal 2026-12-15) — golden_cross_50_200 targets SPY
  - 2026-12-16 BUY 106.3160 SPY @ 689.6500 (signal 2026-12-15) — golden_cross_50_200 targets SPY

### sma200_trend

- Cash: $0.00
- Equity: $143,584.01
- Open positions:
  - SPY: qty 195.0154 @ avg 736.6200, mark 736.2700, uPnL $-68.26
- Long signals on last close:
  - SPY: close 736.2700 > SMA200 733.6548
- Last reconstructed trades:
  - 2026-12-01 BUY 202.1637 SPY @ 733.1300 (signal 2026-11-30) — sma200_trend targets SPY
  - 2026-12-07 SELL 202.1637 SPY @ 722.5100 (signal 2026-12-04) — sma200_trend flat
  - 2026-12-15 BUY 1784.2907 TLT @ 81.7800 (signal 2026-12-14) — sma200_trend targets TLT
  - 2026-12-17 SELL 1784.2907 TLT @ 80.5900 (signal 2026-12-16) — sma200_trend flat
  - 2026-12-24 BUY 195.0154 SPY @ 736.6200 (signal 2026-12-23) — sma200_trend targets SPY

### donchian_55_20

- Cash: $100,163.77
- Equity: $100,163.77
- Open positions: none (flat)
- Long signals on last close: none
- Last reconstructed trades:
  - 2026-10-19 BUY 0.2142 BTC-USD @ 82017.6000 (signal 2026-10-16) — donchian_55_20 targets SPY, BTC-USD
  - 2026-10-19 BUY 21.5740 SPY @ 764.7400 (signal 2026-10-16) — donchian_55_20 targets SPY, BTC-USD
  - 2026-10-30 SELL 0.6316 BTC-USD @ 77775.1100 (signal 2026-10-29) — donchian_55_20 targets SPY
  - 2026-10-30 BUY 64.6663 SPY @ 758.9000 (signal 2026-10-29) — donchian_55_20 targets SPY
  - 2026-11-02 SELL 132.3847 SPY @ 756.9900 (signal 2026-10-30) — donchian_55_20 flat

### high_52w_ma200

- Cash: $54,956.37
- Equity: $54,956.37
- Open positions: none (flat)
- Long signals on last close: none
- Last reconstructed trades:
  - 2026-11-06 BUY 87.0695 EFA @ 100.6700 (signal 2026-11-05) — high_52w_ma200 targets SPY, EFA
  - 2026-11-06 BUY 12.6202 SPY @ 732.4300 (signal 2026-11-05) — high_52w_ma200 targets SPY, EFA
  - 2026-11-09 SELL 279.2635 EFA @ 103.2100 (signal 2026-11-06) — high_52w_ma200 targets SPY
  - 2026-11-09 BUY 38.9355 SPY @ 739.5300 (signal 2026-11-06) — high_52w_ma200 targets SPY
  - 2026-11-20 SELL 77.3070 SPY @ 711.2400 (signal 2026-11-19) — high_52w_ma200 flat

### tsmom_12m

- Cash: $0.00
- Equity: $37,826.75
- Open positions:
  - EFA: qty 94.9950 @ avg 83.7930, mark 99.9000, uPnL $1,530.08
  - IWM: qty 34.8992 @ avg 236.8713, mark 266.5800, uPnL $1,036.81
  - QQQ: qty 14.1033 @ avg 534.2934, mark 674.7200, uPnL $1,980.48
  - SPY: qty 12.9267 @ avg 592.4088, mark 736.2700, uPnL $1,859.65
- Long signals on last close:
  - SPY: hold monthly TSMOM: 12-month return 9.00% > 0
  - QQQ: hold monthly TSMOM: 12-month return 7.65% > 0
  - IWM: hold monthly TSMOM: 12-month return 11.76% > 0
  - EFA: hold monthly TSMOM: 12-month return 9.49% > 0
- Last reconstructed trades:
  - 2026-11-02 SELL 21.3804 GLD @ 361.7400 (signal 2026-10-30) — tsmom_12m targets SPY, QQQ, IWM, EFA
  - 2026-11-02 BUY 19.6843 EFA @ 103.0500 (signal 2026-10-30) — tsmom_12m targets SPY, QQQ, IWM, EFA
  - 2026-11-02 BUY 7.7025 IWM @ 280.5000 (signal 2026-10-30) — tsmom_12m targets SPY, QQQ, IWM, EFA
  - 2026-11-02 BUY 2.5748 QQQ @ 694.1100 (signal 2026-10-30) — tsmom_12m targets SPY, QQQ, IWM, EFA
  - 2026-11-02 BUY 2.3120 SPY @ 756.9900 (signal 2026-10-30) — tsmom_12m targets SPY, QQQ, IWM, EFA

### dual_momentum_gem

- Cash: $0.00
- Equity: $32,300.71
- Open positions:
  - EFA: qty 323.3305 @ avg 103.0500, mark 99.9000, uPnL $-1,018.49
- Long signals on last close:
  - EFA: completed month-end target EFA; book currently holds EFA
- Last reconstructed trades:
  - 2026-08-03 BUY 327.0226 EFA @ 105.0700 (signal 2026-07-31) — dual momentum month-end rebalance
  - 2026-10-01 SELL 327.0226 EFA @ 102.7500 (signal 2026-09-30) — dual momentum month-end rebalance
  - 2026-10-01 BUY 44.0594 SPY @ 761.8800 (signal 2026-09-30) — dual momentum month-end rebalance
  - 2026-11-02 SELL 44.0594 SPY @ 756.9900 (signal 2026-10-30) — dual momentum month-end rebalance
  - 2026-11-02 BUY 323.3305 EFA @ 103.0500 (signal 2026-10-30) — dual momentum month-end rebalance

## Trade control notes

- Every fill is reconstructed from published rules and Yahoo daily bars.
- Signals use the session close; fills use the next session adjusted open.
- BTC-USD fills use the next UTC daily bar, including weekends and US holidays.
- A BTC buy can wait for the next US session when cash is still locked in ETF positions.
- Incomplete current-session bars are dropped before any signal is computed.
- BTC-USD daily bars are dated in UTC. Twelve-month and 52-week BTC windows use calendar days.
- Prices used for signals and fills are rounded to cents so Yahoo adjusted-price jitter cannot rewrite history.
- If Yahoo moves an adjusted close by 1 cent versus the previous report, the desk keeps the previous cent.
- History fingerprints compare adjusted closes in cents and ignore 1-cent Yahoo jitter.
- GEM 12-month returns use the last session of the same month one year earlier.
- Completed month-end closes are decision bars even before the next session prints.
- SMA and Donchian rules use dividend-adjusted prices; unadjusted broker charts can disagree near a moving average.
- The auditor replays cash, quantity, costs, fill dates, and fill prices.
- This desk does not send live orders.

