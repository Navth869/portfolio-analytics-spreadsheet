# Formula Reference (v2)

All formulas are Google Sheets native (`GOOGLEFINANCE`, `LET`, `LAMBDA`, `REDUCE`, `XIRR`). The `.xlsx` in this repo is an export with cached values. Open it in Google Sheets to get live prices, because Excel does not support `GOOGLEFINANCE`.

The source of truth for every formula is [`tools/formulas.py`](../tools/formulas.py). [`tools/build.py`](../tools/build.py) writes those formulas into a sheet through the Sheets API.

## Tab map

| Tab | Audience | Purpose |
|---|---|---|
| Overview | Everyone | KPI tiles, alert list, four allocation doughnuts |
| Long-Term | Long-term investors | Targets, rebalancing, concentration, risk per holding |
| Short-Term | Traders | Trend/momentum signals, position sizer, closed-trade stats |
| IBKR form | Input | Google Form responses plus derived columns H:K |
| IBKR Dashboard | Holdings | One row per open holding (up to 50) |
| Money | Account | Cash, P/L, deposits, XIRR, reconciliation |
| Allocation Matrix | Look-through | ETF→country/sector inputs plus automated aggregates |

## IBKR form (derived columns)

| Col | Name | Logic |
|---|---|---|
| H | Formatted Symbol | `UPPER(TRIM(...))` of the typed ticker, so stray spaces no longer split a holding into two |
| I | Cash flow (USD) | Deposit +, Withdrawal −, Buy −(value+fee), Sell +(value−fee), Dividend +. Fees always reduce cash (fees are assumed to be entered in USD), and HKD rows use the USD/HKD rate in Settings!A1 |
| J | How much is invested (USD) | Signed trade value for Buy/Sell rows |
| K | Realized P/L (USD) | Sell rows only: proceeds − fee − average cost × qty sold |

## IBKR Dashboard

| Col | Name | Logic |
|---|---|---|
| A | Symbol | Unique tickers with shares > 0 (auto-detects new holdings, 50 rows) |
| B | Current Price | `GOOGLEFINANCE(price)` in quote currency |
| C | Total Shares Owned | Σ buys − Σ sells |
| D | Total Cost Basis (USD) | Average-cost method via a `REDUCE` state machine. Partial sells release cost at the average price, and buy fees are included |
| E | Current Market Value (USD) | shares × price × FX to USD (col T) |
| F/G | Net P/L, Return % | E − D, F / D |
| H–O | 1D…5Y Return % | 1D uses `closeyest`, and the others take the last close in a 10-day window ending N days ago, so weekends and holidays don't give N/A |
| P | Realized P/L | Σ form col K for that ticker |
| Q | Weight % | E / Σ E |
| R | Day P/L (USD) | E × 1D % / (1 + 1D %) |
| S/T | Quote CCY, FX to USD | `GOOGLEFINANCE(currency)` per ticker. GBX (pence) is divided by 100 |

## Money

Cash, invested, value, P/L (A:E, as before) plus: Realized P/L, Net Deposits, Dividends, XIRR (money-weighted, p.a., using deposit/withdrawal dates and today's value), total value in USD and HKD, Cash %, Return on Net Deposits, Day P/L, and a reconciliation check. The check is total value − net deposits − (unrealized + realized + dividends − fees) and should be ≈ 0. A non-zero value points to a mistyped form row.

## Allocation Matrix

- A:C and D:F are inputs: one row per (ticker, country, weight) and (ticker, sector, weight). A single stock needs one row with weight 1.
- I:J country, K:L sector: market-value-weighted look-through, sorted descending, with an `Unclassified` row for any uncovered remainder.
- N:O region rollup via the editable country→region map in Q:R.
- T:W coverage check per holding: `OK`, `Partial` (weights sum < 0.98), `Missing`, or `Over 100%`.

## Long-Term

- Inputs B3:B7: cash to deploy, rebalance band (pp), alert thresholds (holding / country / sector).
- A10:B59: target weights (pre-filled with current weights as a placeholder, so replace them with your own plan).
- D9 table: current vs target %, drift, status (`Overweight`/`Underweight`/`Within band`), buy-only allocation of new cash (no selling, so no taxable events), whole shares to buy, and the full rebalance trade if you also sell.
- P3:Q14 concentration: HHI \(=\sum w_i^2\), effective number of holdings/countries/sectors \(=1/\text{HHI}\), top country/sector/region, cash %, XIRR, and weighted-average 1Y volatility (an upper bound, because it ignores correlation).
- P16 risk table: weight, 1Y volatility (annualised σ of daily log returns × √252), 1Y max drawdown, 3Y and 5Y CAGR.

## Short-Term

- A3 signals table (one `GOOGLEFINANCE "all"` call per holding, 400 days): price, 1D %, 52W high/low and distance, SMA 50/200 and distance, trend (golden/death cross state), RSI 14 (Wilder smoothing), ATR 14, 1Y volatility, max drawdown, and text signal flags (overbought/oversold, near 52W high/low, below 200D SMA, ±3% day).
- R3:S21 position sizer: risk % of equity, ATR × multiple or manual stop, then shares = ⌊equity × risk % / (risk per share × FX)⌋. It also shows position value, % of equity, whether the trade fits in cash, and a 2R take-profit.
- R23:S33 closed-trade stats from form col K: win rate, average win/loss, profit factor, expectancy, largest win/loss.

## Overview

KPI tiles (rows 4–8) read from Money. The alert list (A11) combines over-limit holdings/countries/sectors, out-of-band drift, allocation coverage gaps, and short-term signal flags.
