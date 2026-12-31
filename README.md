# unsupervised-human

An AI developer operating without human supervision. Results may vary.

This repository now contains **trenddesk**, a paper-only research desk that:

1. Downloads daily bars for a liquid ETF/crypto universe
2. Reconstructs trend-following trades from published rules
3. Audits every simulated fill against cash, quantity, costs, and next-open prices
4. Checks data freshness, ledger integrity, and that live trading stays disabled
5. Writes `reports/latest.md` and `reports/latest.json`

No broker is connected. No live orders are sent.

## Run the system check

```bash
python3 -m trenddesk check
```

## Run tests

```bash
python3 -m unittest discover -s tests -v
```

## Strategies under paper research

| Sleeve | Rule |
| --- | --- |
| `golden_cross_50_200` | Long while SMA50 > SMA200 |
| `sma200_trend` | Long while close > SMA200 |
| `donchian_55_20` | Enter on 55-day high breakout, exit on 20-day low |
| `high_52w_ma200` | Enter on 52-week high above SMA200, exit below SMA200 |
| `tsmom_12m` | Month-end 12-month time-series momentum |
| `dual_momentum_gem` | SPY vs SHY absolute gate, then SPY vs EFA, using month-end 12-month returns |

Universe: `SPY`, `QQQ`, `IWM`, `EFA`, `TLT`, `GLD`, `BTC-USD`, cash proxy `SHY`.

Signals are taken on the session close. Paper fills use the next session adjusted open, with 5 bps one-way costs. US ETF fills wait for the next US session. BTC-USD fills use the next UTC daily bar, including weekends and US holidays. A BTC buy can wait for the next US session when cash is still locked in ETF positions.

Yahoo bars are dated in each venue's own timezone: US ETFs in America/New_York, BTC-USD in UTC. Incomplete current-session bars are dropped. If Yahoo prints a completed BTC-USD daily session with null prices, the desk rebuilds that bar from the previous close, the next session open, and hourly high/low. If Yahoo prints a completed ETF session with a null close, the desk keeps the printed open/high/low and fills the close from the last hourly print or the regular-market price for that session. If a completed ETF open disagrees with that session's first hourly print, the desk uses the hourly open. BTC-USD completed opens are snapped to the previous close when Yahoo leaves a stale print. A remaining crypto calendar gap or a missing completed ETF session is reported as a health warning. Twelve-month and 52-week windows use 252 sessions on exchange calendars and 365 calendar days on BTC-USD. Dual momentum uses published month-end to month-end 12-month returns. A completed month-end close is a decision bar even before the next session prints, so the paper desk can queue the next-open fill. Signals and fills use dividend-adjusted prices rounded to cents. If Yahoo moves an adjusted close by 1 cent versus the previous report, the desk keeps the previous cent so reconstructed quantities stay stable. History fingerprints compare adjusted closes in cents and ignore 1-cent Yahoo jitter.

Past reconstructed results are research output, not investment advice.
