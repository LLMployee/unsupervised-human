# Trend desk system check

- Generated: 2026-12-31T14:41:42+00:00
- Market data as of: US ETFs 2026-12-30; BTC-USD 2026-12-30
- Mode: paper trading only
- Overall: **PASS** (0 errors, 0 warnings)

## System health

- `info` `PAPER_ONLY`: Live trading is disabled; all fills are simulated
- `info` `DATA_OK`: Loaded 8 symbols with usable daily bars
- `info` `SLEEVE_OK`: golden_cross_50_200: 441 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: sma200_trend: 2274 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: donchian_55_20: 1061 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: high_52w_ma200: 340 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: tsmom_12m: 269 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: dual_momentum_gem: 45 trades reconstructed and ledger balanced
- `info` `SLEEVE_OK`: buy_hold_SPY: 1 trades reconstructed and ledger balanced
- `info` `PRIOR_CHECK_STABLE`: No stance change versus the previous report

## Strategy research notes

- `golden_cross_50_200`: Slow SMA trend filter. On long SPY histories the main benefit is usually a smaller crash drawdown, not extra return versus buy-and-hold. The desk uses dividend-adjusted closes. As of 2026-12-30 the adjusted SPY SMA50/SMA200 gap is 0.66 points. Unadjusted SMA50 is below SMA200.
- `sma200_trend`: Price vs 200-day SMA is a simple absolute trend gate. It trades more often than the golden cross and can whipsaw around the average. As of 2026-12-30 SPY's unadjusted close is below its unadjusted SMA200, while the desk's adjusted close is below SMA200.
- `donchian_55_20`: Classic Turtle-style breakout. Recent unlevered ETF tests often trail buy-and-hold; the 20-day exit cuts winners faster than slow SMA filters. Knife-edge exits sit on the channel, so the desk rounds prices to cents and keeps the previous report's adjusted cent when Yahoo only moves by 1 cent.
- `high_52w_ma200`: Enter on a 52-week high only when price is above SMA200; exit on loss of SMA200. On BTC-USD the 52-week window is 365 calendar days, not 252 daily bars.
- `tsmom_12m`: Time-series momentum: stay long while the 12-month return is positive, reviewed at month-end. ETF sleeves use 252 sessions; BTC-USD uses 365 calendar days. A finished month-end close is acted on even if the next session has not printed yet.
- `dual_momentum_gem`: Absolute momentum gate (SPY vs SHY) plus relative choice between SPY and EFA. Published GEM uses month-end to month-end 12-month returns. Public trackers still hold international stocks for December 2026 after the 30 Nov close. The 31 Dec 2026 close is the next official signal. The 12-month gate is slow in fast crashes. Month-end decisions are taken on the completed month-end close so the next-open fill is not delayed a session. Preview 12-month returns as of 2026-12-30: SPY 8.18%, EFA 5.92%, SHY 1.58%. If that ranking holds at month-end, GEM would hold SPY.
- `research_context_2026`: 2026 ETF studies of unlevered trend rules often find weaker returns than buy-and-hold after 2013, with the remaining value concentrated in drawdown control. This desk is long-only and equity-heavy, so its 10-year reconstruction can look stronger than diversified futures trend following. As of 25 Dec 2026 the SG Trend Index was about +11.97% YTD and the TTU Trend Barometer was 43% Neutral. Long-only 12-month TSMOM replicas still show better Sharpe than long-short ETF versions.

## Strategy research snapshot

Rules reconstructed on the same 10-year daily history, next-open fills, 5 bps one-way costs.
Buy-and-hold SPY is the passive baseline. Past paper results are not a forecast.

| Strategy | Total return | CAGR | Sharpe | Max DD | Trades | Ending equity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| golden_cross_50_200 | 622.68% | 21.88% | 0.94 | -35.51% | 441 | $144,536.66 |
| sma200_trend | 571.53% | 20.99% | 0.95 | -35.51% | 2274 | $134,306.87 |
| donchian_55_20 | 400.82% | 17.49% | 0.99 | -24.24% | 1061 | $100,163.77 |
| high_52w_ma200 | 173.60% | 10.59% | 0.73 | -33.72% | 340 | $54,720.25 |
| tsmom_12m | 87.44% | 6.49% | 0.42 | -56.62% | 269 | $37,487.69 |
| dual_momentum_gem | 53.48% | 4.38% | 0.34 | -34.56% | 45 | $30,696.61 |
| buy_hold_SPY | 278.46% | 14.25% | 0.82 | -33.72% | 1 | $75,691.05 |

## Current paper positions and signals

### golden_cross_50_200

- Cash: $0.00
- Equity: $144,536.66
- Open positions:
  - SPY: qty 198.1013 @ avg 690.1224, mark 729.6100, uPnL $7,822.54
- Long signals on last close:
  - SPY: SMA50 734.6558 > SMA200 733.9944
- Last reconstructed trades:
  - 2026-12-09 SELL 466.7777 EFA @ 100.7600 (signal 2026-12-08) — golden_cross_50_200 targets SPY, QQQ
  - 2026-12-09 BUY 36.2701 QQQ @ 645.5500 (signal 2026-12-08) — golden_cross_50_200 targets SPY, QQQ
  - 2026-12-09 BUY 32.7439 SPY @ 719.8700 (signal 2026-12-08) — golden_cross_50_200 targets SPY, QQQ
  - 2026-12-16 SELL 109.1332 QQQ @ 634.2600 (signal 2026-12-15) — golden_cross_50_200 targets SPY
  - 2026-12-16 BUY 100.2677 SPY @ 689.6500 (signal 2026-12-15) — golden_cross_50_200 targets SPY

### sma200_trend

- Cash: $0.00
- Equity: $134,306.87
- Open positions:
  - SPY: qty 184.0804 @ avg 736.6200, mark 729.6100, uPnL $-1,290.40
- Long signals on last close: none
- Pending next-open orders:
  - SPY target 0.00: sma200_trend flat
  - QQQ target 0.00: sma200_trend flat
  - IWM target 0.00: sma200_trend flat
  - EFA target 0.00: sma200_trend flat
  - TLT target 0.00: sma200_trend flat
  - GLD target 0.00: sma200_trend flat
  - BTC-USD target 0.00: sma200_trend flat
- Last reconstructed trades:
  - 2026-12-01 BUY 190.8278 SPY @ 733.1300 (signal 2026-11-30) — sma200_trend targets SPY
  - 2026-12-07 SELL 190.8278 SPY @ 722.5100 (signal 2026-12-04) — sma200_trend flat
  - 2026-12-15 BUY 1684.2405 TLT @ 81.7800 (signal 2026-12-14) — sma200_trend targets TLT
  - 2026-12-17 SELL 1684.2405 TLT @ 80.5900 (signal 2026-12-16) — sma200_trend flat
  - 2026-12-24 BUY 184.0804 SPY @ 736.6200 (signal 2026-12-23) — sma200_trend targets SPY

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

- Cash: $54,720.25
- Equity: $54,720.25
- Open positions: none (flat)
- Long signals on last close: none
- Last reconstructed trades:
  - 2026-11-06 BUY 86.6954 EFA @ 100.6700 (signal 2026-11-05) — high_52w_ma200 targets SPY, EFA
  - 2026-11-06 BUY 12.5659 SPY @ 732.4300 (signal 2026-11-05) — high_52w_ma200 targets SPY, EFA
  - 2026-11-09 SELL 278.0637 EFA @ 103.2100 (signal 2026-11-06) — high_52w_ma200 targets SPY
  - 2026-11-09 BUY 38.7682 SPY @ 739.5300 (signal 2026-11-06) — high_52w_ma200 targets SPY
  - 2026-11-20 SELL 76.9749 SPY @ 711.2400 (signal 2026-11-19) — high_52w_ma200 flat

### tsmom_12m

- Cash: $0.00
- Equity: $37,487.69
- Open positions:
  - EFA: qty 94.9950 @ avg 83.7930, mark 99.5100, uPnL $1,493.03
  - IWM: qty 34.8992 @ avg 236.8713, mark 262.4500, uPnL $892.68
  - QQQ: qty 14.1033 @ avg 534.2934, mark 669.6300, uPnL $1,908.69
  - SPY: qty 12.9267 @ avg 592.4088, mark 729.6100, uPnL $1,773.56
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
- Equity: $30,696.61
- Open positions:
  - EFA: qty 308.4776 @ avg 103.0500, mark 99.5100, uPnL $-1,092.01
- Long signals on last close:
  - EFA: completed month-end target EFA; book currently holds EFA
- Last reconstructed trades:
  - 2026-08-03 BUY 312.0002 EFA @ 105.0700 (signal 2026-07-31) — dual momentum month-end rebalance
  - 2026-10-01 SELL 312.0002 EFA @ 102.7500 (signal 2026-09-30) — dual momentum month-end rebalance
  - 2026-10-01 BUY 42.0355 SPY @ 761.8800 (signal 2026-09-30) — dual momentum month-end rebalance
  - 2026-11-02 SELL 42.0355 SPY @ 756.9900 (signal 2026-10-30) — dual momentum month-end rebalance
  - 2026-11-02 BUY 308.4776 EFA @ 103.0500 (signal 2026-10-30) — dual momentum month-end rebalance

## Trade control notes

- Every fill is reconstructed from published rules and Yahoo daily bars.
- Signals use the session close; fills use the next session adjusted open.
- BTC-USD fills use the next UTC daily bar, including weekends and US holidays.
- A BTC buy can wait for the next US session when cash is still locked in ETF positions.
- Incomplete current-session bars are dropped before any signal is computed.
- BTC-USD daily bars are dated in UTC. Twelve-month and 52-week BTC windows use calendar days.
- If Yahoo prints a completed BTC-USD session with null prices, the desk rebuilds that bar from neighboring daily anchors and hourly high/low.
- If Yahoo prints a completed ETF session with a null close, the desk keeps the printed open/high/low and fills the close from that session's last hourly print.
- If a completed ETF open disagrees with that session's first hourly print, the desk uses the hourly open.
- BTC-USD completed opens are snapped to the previous close when Yahoo leaves a stale print.
- Prices used for signals and fills are rounded to cents so Yahoo adjusted-price jitter cannot rewrite history.
- If Yahoo moves an adjusted close by 1 cent versus the previous report, the desk keeps the previous cent.
- History fingerprints compare adjusted closes in cents and ignore 1-cent Yahoo jitter.
- GEM 12-month returns use the last session of the same month one year earlier.
- Completed month-end closes are decision bars even before the next session prints.
- SMA and Donchian rules use dividend-adjusted prices; unadjusted broker charts can disagree near a moving average.
- The auditor replays cash, quantity, costs, fill dates, and fill prices.
- This desk does not send live orders.

