# Quarterly Allocation Refresh

The sheet automates everything after the ETF composition inputs: it detects new holdings, weights by live market value, rolls countries up to regions, adds an `Unclassified` row for any uncovered remainder, and flags gaps. The fund compositions themselves (Allocation Matrix A:C country, D:F sector) are entered by hand. The reasons:

- `GOOGLEFINANCE` has no fund-composition attributes ([Google Docs Editors Help](https://support.google.com/docs/answer/3093281?hl=en)).
- Issuer files use different formats. Some include Sector and Location columns, and others list only tickers/ISINs, so an `IMPORTDATA`/`IMPORTXML` approach would break each time a site changes and could conflict with issuer terms ([import function limits](https://support.google.com/docs/answer/12188454?hl=en)).
- ETF country/sector weights move slowly, so a quarterly update is enough for allocation decisions.

## Steps (about 10 minutes, once a quarter)

1. Open **Allocation Matrix**, columns T:W. Any holding showing `Missing`, `Partial`, or `Over 100%` needs attention.
2. For each ETF, open the issuer page below and copy the country and sector breakdowns (weights as decimals, e.g. 0.645).
3. Paste rows into A:C (ticker, country, weight) and D:F (ticker, sector, weight). Use the exact ticker shown in **IBKR Dashboard** col A (e.g. `LON:VWRA`).
4. For a single stock, add one country row and one sector row with weight `1`.
5. If a new country appears, add it to the region map in Q:R (it shows under `Unclassified` region until mapped).
6. Check that T:W shows `OK` (weights sum to 0.98–1.02). Small `Partial` gaps from issuer rounding or "Other/Cash" lines are fine and show as `Unclassified`.

## Issuer sources for current holdings

| Ticker | Where to find country / sector weights |
|---|---|
| LON:VWRA | [Vanguard FTSE All-World UCITS ETF page](https://www.vanguardoffshore.com/en/product/etf/equity/9679/vanguard-ftse-all-world-ucits-etf-usd-accumulating) (Portfolio tab: market allocation and sector tables) |
| LON:SMH | [VanEck holdings download](https://www.vaneck.com/uk/en/investments/semiconductor-etf/downloads/holdings/) |
| LON:AVGS | [Avantis total holdings](https://www.avantisinvestors.com/ucitsetf/en-de/total-holdings/295032351307042/?type=ucitsetf) |
| GRID | [First Trust holdings](https://www.ftportfolios.com/Retail/Etf/EtfHoldings.aspx?Ticker=GRID) |
| iShares funds (e.g. LON:IUMO) | iShares product page, "Holdings" CSV, which has Sector and Location columns ([example CSV](https://www.ishares.com/uk/individual/en/products/251882/ishares-core-msci-world-ucits-etf/latest-holdings.csv)) |

## Optional paid automation

If you're willing to add an outside dependency, an ETF data API such as [Financial Modeling Prep country weighting](https://site.financialmodelingprep.com/developer/docs/stable/country-weighting) can fill A:C on a schedule through Apps Script. This was left out on purpose because the README's design principle is zero outbound API dependencies.
