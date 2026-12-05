# 🎯 Project Overview
A privacy-first portfolio analytics engine built for retail ETF investors. This project addresses the common "visibility gap" in personal finance: the inability to easily visualize aggregate look-through sector and country weightings or cleanly separate actual invested capital from structural cash flow.

## 💡 The Problem
Standard brokerage interfaces and retail investing apps frequently obfuscate the underlying composition of a portfolio. For multi-ETF investors, this introduces two major friction points:
* **Lack of Multi-Asset Granularity:** Existing tools fail to provide a true "look-through" analysis of aggregate sector and geographical exposure across overlapping funds (e.g., owning both an all-world ETF and a tech-tilted ETF).
* **Privacy & Security Trade-offs:** Most automated portfolio trackers demand direct brokerage API access or open-banking credentials (Plaid, etc.), exposing sensitive financial data to third-party monetization.

## 🚀 The Solution
This project implements a **Privacy-First Data Pipeline** that keeps all sensitive financial records localized and entirely under the user's control.

* **Ingestion:** Streamlined manual entry via a secure, self-hosted Google Form to maintain zero-trust data integrity.
* **Core Architecture Engine:** A modular, multi-currency Google Sheets framework handling real-time FX conversions (USD/HKD), granular transactional cost-basis auditing, and localized performance metrics via native `GOOGLEFINANCE` integration.
* **Look-Through Analytics:** Automated allocation matrices using weighted `SUMPRODUCT` array logic to deconstruct individual ETF tickers into a unified, cross-portfolio exposure dashboard.

## ⚡ Current Features & Architecture
* **Multi-Currency Cash Flow Ledger:** Separates capital injections/withdrawals from active market performance, maintaining a true HKD/USD cost basis.
* **Dynamic Transaction Auditor:** Live market valuation using `GOOGLEFINANCE` data streams tied to categorical bucketing (Core ETF, Growth ETF, Cash).
* **Aggregate Exposure Engine:** Custom mathematical matrices calculating the exact weighted average of sector and country exposure across all combined holdings, preventing accidental over-concentration.

### v2: Long-Term and Short-Term Views
* **Overview tab:** KPI tiles (total value USD/HKD, P/L, XIRR, cash %, day P/L), an automatic alert list, and four look-through doughnuts (holdings, country, sector, region).
* **Long-Term tab:** target weights with a rebalance band, buy-only allocation of new cash (no taxable sells), full rebalance trades, HHI / effective-number diversification metrics, and a per-holding risk table (1Y volatility, max drawdown, 3Y/5Y CAGR).
* **Short-Term tab:** per-holding trend and momentum signals (SMA 50/200, RSI 14, ATR 14, 52-week range), an ATR-based position sizer, and closed-trade statistics (win rate, profit factor, expectancy).
* **Automated allocation:** new holdings are picked up automatically, weights follow live market value, countries roll up to regions, uncovered weight shows as `Unclassified`, and a coverage check flags ETFs whose composition data is missing or stale. See [docs/ALLOCATION_REFRESH.md](docs/ALLOCATION_REFRESH.md).
* **Accuracy fixes:** average-cost basis (partial sells no longer inflate cost), fees always reduce cash, per-ticker FX via `GOOGLEFINANCE("currency")`, 50 holding rows instead of 10, and holiday-safe period returns.
* Full formula reference: [docs/FORMULAS.md](docs/FORMULAS.md). Formulas are kept as code in [tools/](tools/) and can be re-applied to a copy with `SHEET_ID=<id> python3 tools/build.py`.

## ⚠️ Scope & Limitations
In alignment with data integrity principles and platform Terms of Service (ToS), this framework purposefully relies on a structured user-input model rather than brittle web-scraping scripts.
* **ToS Compliance:** Respects data provider boundaries by utilizing only sanctioned native Google environment metrics.
* **Data Sovereignty:** Zero outbound API dependencies. Your net worth data never leaves your personal ecosystem.

## 🗺️ Future Roadmap

### 📊 1. Multi-Platform Strategy: TradingView Technical Integration
Rather than overloading the portfolio dashboard with heavy, retrofitted technical screener logic, the next phase focuses on deploying lightweight, external execution triggers.
* Develop custom **Pine Script v5** indicators in TradingView to monitor 50-day and 200-day Simple/Exponential Moving Averages (SMA/EMA) for core tickers (`VWRA`, etc.).
* Set up dynamic TradingView alerts linked to webhooks (or mobile notifications) to signal structural portfolio rebalancing windows based on macro technical trends.

### 📉 2. Cash Drag & Automated Rebalancing Matrix
*Status: target-vs-actual rebalancing with buy-only cash allocation shipped in v2 (Long-Term tab). The cash-drag model is still open.*
* Design a predictive "Dry Powder" calculator that models the drag effect of uninvested cash against historical portfolio returns.
* Build a target-vs-actual variance matrix that auto-calculates the exact fiat amount required to rebalance the portfolio back to target weights using fresh capital infusions, minimizing taxable selling events.

### 🛡️ 3. Portfolio Drawdown & Stress-Testing Simulator
*Status: per-holding 1Y maximum drawdown and volatility shipped in v2. Historical stress scenarios are still open.*
* Implement historical maximum drawdown (MDD) modeling based on historical asset variance data.
* Build a static macro stress-test component allowing users to simulate how their current sector/regional concentrations would perform under historical market shocks (e.g., 2000 Dot-com crash, 2008 Financial Crisis, 2020 Liquidity Crunch).

### 📝 4. Automated Ledger Backup & Export Pipeline
* Write a lightweight Google Apps Script to automatically compress, encrypt, and export daily or weekly portfolio snapshots to a localized CSV format or personal Git repository, ensuring permanent version control over net worth history.
