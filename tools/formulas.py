"""Single source of truth for every formula written into the workbook.
Each entry: (A1 range, [[cell values]]). Formulas are Google Sheets syntax."""

F = "'IBKR form'!"
D = "'IBKR Dashboard'!"
N_HOLD = 50          # dashboard rows 2..51
DR = lambda c: f"{D}{c}2:{c}{N_HOLD+1}"   # dashboard column range

# ---- average-cost state machine (shared by cost basis and realized P/L) ----
# f = FILTER({type, qty, usd_notional, fee}) ; state = {shares, remaining cost}
AVG_COST = ('REDUCE({0,0}, SEQUENCE(ROWS(f)), LAMBDA(acc, k, LET('
            'typ, INDEX(f,k,1), q, INDEX(f,k,2), v, INDEX(f,k,3), fee, N(INDEX(f,k,4)), '
            'c, INDEX(acc,1,1), cost, INDEX(acc,1,2), '
            'IF(typ="Buy", {c+q, cost+v+fee}, {MAX(0,c-q), IF(c<=q, 0, cost*(c-q)/c)}))))')
TRADES = (f'{{{F}B2:B, {F}E2:E, ABS({F}J2:J), {F}G2:G}}')
IS_TRADE = f'({F}B2:B="Buy")+({F}B2:B="Sell")'

# ============================ IBKR form ============================
FORM = [
 (f"{F}H1", [['=ARRAY_CONSTRAIN(ARRAYFORMULA({"Formatted Symbol"; IF(C2:C50525="", "", UPPER(TRIM(C2:C50525)))}), 50525, 1)']]),
 # fees always reduce cash (old version ADDED the fee on Sells); Dividend rows add cash
 (f"{F}I1", [['=ARRAY_CONSTRAIN(ARRAYFORMULA({"Cash flow (USD)"; IF(B2:B50525="",, '
              '(IF(D2:D50525="USD", F2:F50525 * E2:E50525, F2:F50525 * E2:E50525 / Settings!$A$1)) '
              '* SWITCH(TRIM(B2:B50525), "Deposit", 1, "Sell", 1, "Dividend", 1, "Withdrawal", -1, "Buy", -1, 0) - IF(G2:G50525="", 0, G2:G50525)'
              ')}), 50525, 1)']]),
 # realized P/L per Sell row, average-cost method, includes buy and sell fees
 (f"{F}K1", [['=ARRAYFORMULA({"Realized P/L (USD)"; MAP(SEQUENCE(COUNTA(A2:A)), LAMBDA(i, '
              'IF(INDEX(B2:B,i)<>"Sell", "", IFERROR(LET(sym, INDEX(H2:H,i), q, INDEX(E2:E,i), '
              'proceeds, ABS(INDEX(J2:J,i)), fee, N(INDEX(G2:G,i)), '
              'f, FILTER({B2:B, E2:E, ABS(J2:J), G2:G}, H2:H=sym, ROW(H2:H)<i+1, (B2:B="Buy")+(B2:B="Sell")), '
              f'st, {AVG_COST}, c, INDEX(st,1,1), cost, INDEX(st,1,2), sold, MIN(q,c), '
              'proceeds*sold/q - fee - IF(c=0, 0, cost*sold/c)), ""))))})']]),
]

# ============================ IBKR Dashboard ============================
def ret_col(label, days):
    return ('=ARRAYFORMULA({"%s"; MAP(A2:A51, B2:B51, LAMBDA(sym, price, IF(sym="", "", '
            'IFERROR(LET(h, GOOGLEFINANCE(sym, "close", TODAY()-%s-10, TODAY()-%s), price / INDEX(h, ROWS(h), 2) - 1), "N/A"))))})'
            % (label, days, days))

DASH = [
 (f"{D}A1", [['={"Symbol"; ARRAY_CONSTRAIN(LET(u, UNIQUE(FILTER(\'IBKR form\'!H2:H, \'IBKR form\'!H2:H<>"")), '
              'FILTER(u, MAP(u, LAMBDA(sym, SUMIFS(\'IBKR form\'!E:E, \'IBKR form\'!H:H, sym, \'IBKR form\'!B:B, "Buy") '
              '- SUMIFS(\'IBKR form\'!E:E, \'IBKR form\'!H:H, sym, \'IBKR form\'!B:B, "Sell"))) > 0.000001)), 50, 1)}',
   '={"Current Price"; MAP(A2:A51, LAMBDA(sym, IF(sym="", "", GOOGLEFINANCE(sym, "price"))))}',
   '={"Total Shares Owned"; MAP(A2:A51, LAMBDA(sym, IF(sym="", "", SUMIFS(\'IBKR form\'!E:E, \'IBKR form\'!H:H, sym, \'IBKR form\'!B:B, "Buy") - SUMIFS(\'IBKR form\'!E:E, \'IBKR form\'!H:H, sym, \'IBKR form\'!B:B, "Sell"))))}',
   # average-cost basis incl. buy fees; partial sells reduce cost pro-rata (old version ADDED sell proceeds)
   '=ARRAYFORMULA({"Total Cost Basis (USD)"; MAP(A2:A51, LAMBDA(sym, IF(sym="", "", '
   f'LET(f, FILTER({TRADES}, {F}H2:H=sym, {IS_TRADE}), INDEX({AVG_COST}, 1, 2)))))}})',
   '=ARRAYFORMULA({"Current Market Value (USD)"; MAP(A2:A51, B2:B51, C2:C51, T2:T51, LAMBDA(sym, p, q, fx, IF(sym="", "", IFERROR(p * q * fx, ""))))})',
   '=ARRAYFORMULA({"Net Profit/Loss (USD)"; IF(A2:A51="", "", E2:E51 - D2:D51)})',
   '=ARRAYFORMULA({"Return %"; IF(A2:A51="", "", IF(D2:D51=0, 0, F2:F51 / D2:D51))})',
   '=ARRAYFORMULA({"1D Return %"; MAP(A2:A51, B2:B51, LAMBDA(sym, price, IF(sym="", "", IFERROR(price / GOOGLEFINANCE(sym, "closeyest") - 1, "N/A"))))})',
   ret_col("7D Return %", 7), ret_col("30D Return %", 30), ret_col("90D Return %", 90),
   ret_col("150D Return %", 150), ret_col("1Y Return %", 365), ret_col("3Y Return %", "(365*3)"),
   ret_col("5Y Return %", "(365*5)"),
   '=ARRAYFORMULA({"Realized P/L (USD)"; MAP(A2:A51, LAMBDA(sym, IF(sym="", "", SUMIFS(\'IBKR form\'!K:K, \'IBKR form\'!H:H, sym))))})',
   '=ARRAYFORMULA({"Weight %"; MAP(E2:E51, LAMBDA(v, IF(v="", "", v / SUM(E2:E51))))})',
   '=ARRAYFORMULA({"Day P/L (USD)"; MAP(E2:E51, H2:H51, LAMBDA(v, r, IF(OR(v="", NOT(ISNUMBER(r))), "", v - v / (1 + r))))})',
   '=ARRAYFORMULA({"Quote CCY"; MAP(A2:A51, LAMBDA(sym, IF(sym="", "", IFERROR(GOOGLEFINANCE(sym, "currency"), IF(REGEXMATCH(sym, "^HKG:"), "HKD", "USD")))))})',
   '=ARRAYFORMULA({"FX to USD"; MAP(S2:S51, LAMBDA(c, IF(c="", "", IFS(c="USD", 1, c="HKD", 1/Settings!$A$1, c="GBX", GOOGLEFINANCE("CURRENCY:GBPUSD")/100, TRUE, GOOGLEFINANCE("CURRENCY:"&c&"USD")))))})',
 ]]),
]

# ============================ Money ============================
M = "'Money '!"
MONEY = [(f"{M}A1", [[
  "Total Cash Balance", "Total Invested", "Total Portfolio Value", "Total P/L ($)", "Total Unrealized Return %",
  "Realized P/L (USD)", "Net Deposits (USD)", "Dividends (USD)", "Money-Weighted Return (XIRR p.a.)",
  "Total Value incl. Cash (USD)", "Total Value incl. Cash (HKD)", "Cash %", "Return on Net Deposits %",
  "Day P/L (USD)", "Check: P/L not explained by holdings (≈0)"],
 ["=SUM('IBKR form'!I:I)",
  f"=SUM({DR('D')})", f"=SUM({DR('E')})", "=(C2 + A2) - G2",
  f"=IF(B2=0, 0, SUM({DR('F')}) / B2)",
  "=SUM('IBKR form'!K2:K)",
  "=SUMIFS('IBKR form'!I2:I, 'IBKR form'!B2:B, \"Deposit\") + SUMIFS('IBKR form'!I2:I, 'IBKR form'!B2:B, \"Withdrawal\")",
  "=SUMIFS('IBKR form'!I2:I, 'IBKR form'!B2:B, \"Dividend\")",
  "=IFERROR(ARRAYFORMULA(LET(t, 'IBKR form'!B2:B, keep, (t=\"Deposit\")+(t=\"Withdrawal\"), "
  "XIRR(VSTACK(-FILTER('IBKR form'!I2:I, keep), J2), VSTACK(INT(FILTER('IBKR form'!A2:A, keep)), TODAY())))), \"N/A\")",
  "=C2 + A2", "=J2 * Settings!$A$1", "=IF(J2=0, 0, A2 / J2)", "=IF(G2=0, 0, D2 / G2)",
  f"=SUM({DR('R')})",
  f"=D2 - (SUM({DR('F')}) + F2 + H2)"]])]

# ============================ Allocation Matrix ============================
def look_through(name_col, tick_col, w_col, label):
    return ('=ARRAYFORMULA(LET(tk, %s, mv, %s, keep, (tk<>"")*ISNUMBER(mv), t, FILTER(tk, keep), v, FILTER(mv, keep), tot, SUM(v), '
            'names, UNIQUE(FILTER(%s2:%s, %s2:%s<>"", ISNUMBER(MATCH(%s2:%s, t, 0)))), '
            'w, MAP(names, LAMBDA(c, SUMPRODUCT(v, MAP(t, LAMBDA(x, SUMIFS(%s2:%s, %s2:%s, x, %s2:%s, c)))) / tot)), '
            '{"%s", "Weight %%"; SORT({names, w}, 2, FALSE); "Unclassified", 1 - SUM(w)}))'
            % (DR('A'), DR('E'), name_col, name_col, name_col, name_col, tick_col, tick_col,
               w_col, w_col, tick_col, tick_col, name_col, name_col, label))

REGION_MAP = [
 ("United States","North America"),("Canada","North America"),
 ("United Kingdom","Europe & Middle East"),("France","Europe & Middle East"),("Germany","Europe & Middle East"),
 ("Switzerland","Europe & Middle East"),("Netherlands","Europe & Middle East"),("Ireland","Europe & Middle East"),
 ("Italy","Europe & Middle East"),("Spain","Europe & Middle East"),("Sweden","Europe & Middle East"),
 ("Denmark","Europe & Middle East"),("Norway","Europe & Middle East"),("Finland","Europe & Middle East"),
 ("Belgium","Europe & Middle East"),("Austria","Europe & Middle East"),("Portugal","Europe & Middle East"),
 ("Israel","Europe & Middle East"),("Luxembourg","Europe & Middle East"),
 ("Japan","Japan"),
 ("Australia","Pacific ex-Japan"),("Hong Kong","Pacific ex-Japan"),("Singapore","Pacific ex-Japan"),("New Zealand","Pacific ex-Japan"),
 ("China","Emerging Markets"),("Taiwan","Emerging Markets"),("India","Emerging Markets"),("South Korea","Emerging Markets"),
 ("Brazil","Emerging Markets"),("Mexico","Emerging Markets"),("South Africa","Emerging Markets"),("Saudi Arabia","Emerging Markets"),
 ("Indonesia","Emerging Markets"),("Thailand","Emerging Markets"),("Malaysia","Emerging Markets"),
 ("United Arab Emirates","Emerging Markets"),("Latin America","Emerging Markets"),("Chile","Emerging Markets"),
 ("Poland","Emerging Markets"),("Turkey","Emerging Markets"),("Philippines","Emerging Markets"),("Qatar","Emerging Markets"),
 ("Kuwait","Emerging Markets"),("Greece","Emerging Markets"),
]
A = "'Allocation Matrix'!"
ALLOC = [
 (f"{A}I1", [[look_through("B", "A", "C", "Country")]]),
 (f"{A}K1", [[look_through("F", "E", "G", "Sector")]]),
 (f"{A}N1", [['=ARRAYFORMULA(LET(c, FILTER(I2:I60, I2:I60<>"", I2:I60<>"Unclassified"), w, FILTER(J2:J60, I2:I60<>"", I2:I60<>"Unclassified"), '
              'reg, MAP(c, LAMBDA(x, IFNA(XLOOKUP(x, Q2:Q, R2:R), "Other / unmapped"))), ur, UNIQUE(reg), '
              'rw, MAP(ur, LAMBDA(r, SUM(FILTER(w, reg=r)))), '
              '{"Region", "Weight %"; SORT({ur, rw}, 2, FALSE); "Unclassified", IFNA(XLOOKUP("Unclassified", I2:I60, J2:J60), 0)}))']]),
 (f"{A}Q1", [["Country (region map)", "Region"]] + [list(r) for r in REGION_MAP]),
 (f"{A}T1", [['=ARRAYFORMULA(LET(tk, FILTER(%s, %s<>""), '
              'cc, MAP(tk, LAMBDA(x, SUMIFS(C2:C, A2:A, x))), sc, MAP(tk, LAMBDA(x, SUMIFS(G2:G, E2:E, x))), '
              'st, MAP(cc, sc, LAMBDA(a, b, IF(OR(a=0, b=0), "Missing: add rows in A:C and E:G", '
              'IF(OR(a>1.005, b>1.005), "Over 100%%: check weights", IF(AND(a>=0.95, b>=0.95), "OK", "Partial: remainder shown as Unclassified"))))), '
              '{"Holding", "Country coverage", "Sector coverage", "Status"; tk, cc, sc, st}))' % (DR('A'), DR('A'))]]),
]

# ============================ Short-Term ============================
S = "'Short-Term'!"
ST_HDR = ["Ticker","Price","1D %","52W High","From 52W High","52W Low","SMA 50","SMA 200","vs SMA 50","vs SMA 200",
          "Trend (50 vs 200)","RSI 14","ATR 14","1Y Volatility","1Y Max Drawdown","Signals"]
ST_TABLE = ('=ARRAYFORMULA(LET(syms, FILTER(%s, %s<>""), hdr, {%s}, '
 'REDUCE(hdr, syms, LAMBDA(acc, s, VSTACK(acc, IFERROR(LET('
 'h, GOOGLEFINANCE(s, "all", TODAY()-400, TODAY()), n, ROWS(h)-1, idx, SEQUENCE(n), '
 'c, CHOOSEROWS(CHOOSECOLS(h, 5), SEQUENCE(n, 1, 2)), hi, CHOOSEROWS(CHOOSECOLS(h, 3), SEQUENCE(n, 1, 2)), lo, CHOOSEROWS(CHOOSECOLS(h, 4), SEQUENCE(n, 1, 2)), '
 'px, IFERROR(INDEX(FILTER(%s, %s=s), 1), INDEX(c, n)), yr, idx>n-252, cyr, FILTER(c, yr), '
 'hiyr, MAX(FILTER(hi, yr)), loyr, MIN(FILTER(lo, yr)), '
 'smafast, AVERAGE(FILTER(c, idx>n-50)), smaslow, IF(n>=200, AVERAGE(FILTER(c, idx>n-200)), "N/A"), '
 'cur, FILTER(c, idx>1), prev, FILTER(c, idx<n), d, cur-prev, m, n-1, wts, (13/14)^(m-SEQUENCE(m)), '
 'ag, SUMPRODUCT(IF(d>0, d, 0), wts)/14, al, SUMPRODUCT(IF(d<0, -d, 0), wts)/14, rsi, IF(al=0, 100, 100-100/(1+ag/al)), '
 'hh, FILTER(hi, idx>1), ll, FILTER(lo, idx>1), tra, hh-ll, trb, ABS(hh-prev), trc, ABS(ll-prev), '
 'tr, IF(tra>trb, IF(tra>trc, tra, trc), IF(trb>trc, trb, trc)), atr, SUMPRODUCT(tr, wts)/14, '
 'lr, LN(cur/prev), vol, STDEV(FILTER(lr, SEQUENCE(m)>m-252))*SQRT(252), '
 'peak, SCAN(0, cyr, LAMBDA(a, x, MAX(a, x))), mdd, MIN(cyr/peak)-1, '
 'r1d, IFERROR(px/GOOGLEFINANCE(s, "closeyest")-1, px/INDEX(c, n)-1), '
 'trend, IF(ISNUMBER(smaslow), IF(smafast>smaslow, "Uptrend (50 > 200)", "Downtrend (50 < 200)"), "Not enough history"), '
 'sig, TEXTJOIN(" | ", TRUE, IF(rsi>=70, "RSI overbought", ""), IF(rsi<=30, "RSI oversold", ""), '
 'IF(px>=hiyr*0.98, "Near 52W high", ""), IF(px<=loyr*1.02, "Near 52W low", ""), '
 'IF(ISNUMBER(smaslow), IF(px<smaslow, "Below 200D SMA", ""), ""), IF(r1d<=-0.03, "Down 3%%+ today", "")), '
 'HSTACK(s, px, r1d, hiyr, px/hiyr-1, loyr, smafast, smaslow, px/smafast-1, IFERROR(px/smaslow-1, "N/A"), trend, rsi, atr, vol, mdd, IF(sig="", "No flags", sig))), '
 'HSTACK(s, %s"Price history unavailable")))))))'
 % (DR('A'), DR('A'), ", ".join('"%s"' % h for h in ST_HDR), DR('B'), DR('A'), '"N/A", ' * 14))

K_ = "'IBKR form'!K2:K"
SHORT = [
 (f"{S}A1", [["Short-Term Trader View"]]),
 (f"{S}A2", [["Technicals from ~400 days of Google Finance daily data. RSI and ATR use Wilder smoothing (as on TradingView). Not trading advice."]]),
 (f"{S}A3", [[ST_TABLE]]),
 (f"{S}R3", [["Position Sizer", ""],
            ["Ticker", "=IFERROR(A4, \"\")"],
            ["Entry price (quote ccy)", "=IFERROR(GOOGLEFINANCE(S4, \"price\"), \"\")"],
            ["Risk per trade (% of equity)", 0.01],
            ["Stop method (ATR or Price)", "ATR"],
            ["ATR multiple", 2],
            ["Manual stop price", ""],
            ["ATR 14", "=IFERROR(INDEX(FILTER(M4:M53, A4:A53=S4), 1), \"N/A\")"],
            ["Stop price", "=IFERROR(IF(S7=\"Price\", S9, S5 - S8 * S10), \"\")"],
            ["Risk per share", "=IF(ISNUMBER(S11), S5 - S11, \"\")"],
            ["Account equity (USD)", "='Money '!J2"],
            ["Max loss at stop (USD)", "=S13 * S6"],
            ["FX to USD", f"=IFERROR(INDEX(FILTER({DR('T')}, {DR('A')}=S4), 1), 1)"],
            ["Shares to buy", "=IF(AND(ISNUMBER(S12), S12>0), FLOOR(S14 / (S12 * S15)), \"Stop must be below entry\")"],
            ["Position value (USD)", "=IFERROR(S16 * S5 * S15, \"\")"],
            ["Position % of equity", "=IFERROR(S17 / S13, \"\")"],
            ["Cash available (USD)", "='Money '!A2"],
            ["Fits in cash?", "=IFERROR(IF(S17<=S19, \"Yes\", \"No: needs \"&TEXT(S17-S19, \"$#,##0\")&\" more\"), \"\")"],
            ["Take-profit at 2R", "=IFERROR(S5 + 2 * S12, \"\")"],
            ["", ""],
            ["Closed-Trade Statistics", ""],
            ["Closed sells", f"=COUNT({K_})"],
            ["Win rate", f"=IFERROR(COUNTIF({K_}, \">0\") / S24, \"\")"],
            ["Average win (USD)", f"=IFERROR(AVERAGEIF({K_}, \">0\"), 0)"],
            ["Average loss (USD)", f"=IFERROR(AVERAGEIF({K_}, \"<0\"), 0)"],
            ["Profit factor", f"=IFERROR(SUMIF({K_}, \">0\") / -SUMIF({K_}, \"<0\"), \"No losses yet\")"],
            ["Expectancy per trade (USD)", f"=IFERROR(AVERAGE({K_}), 0)"],
            ["Largest win (USD)", f"=IFERROR(MAX({K_}), 0)"],
            ["Largest loss (USD)", f"=IF(COUNTIF({K_}, \"<0\")=0, 0, MIN({K_}))"],
            ["Total realized P/L (USD)", "='Money '!F2"]]),
]

# ============================ Long-Term ============================
L = "'Long-Term'!"
REBAL = ('=ARRAYFORMULA(LET(tk, FILTER(A10:A59, A10:A59<>""), tg, FILTER(B10:B59, A10:A59<>""), dA, %s, dE, %s, '
 'tot, SUM(dE), cash, B3, T, tot+cash, mv, MAP(tk, LAMBDA(x, SUMIFS(dE, dA, x))), '
 'px, MAP(tk, LAMBDA(x, IFERROR(INDEX(FILTER(%s * %s, dA=x), 1), IFERROR(GOOGLEFINANCE(x, "price"), "")))), '
 'cur, IF(tot=0, 0, mv/tot), drift, cur-tg, '
 'status, MAP(drift, LAMBDA(d, IF(ABS(d)>B4, IF(d>0, "Overweight", "Underweight"), "Within band"))), '
 'desired, tg*T, short, MAP(desired, mv, LAMBDA(d, m, MAX(0, d-m))), S, SUM(short), '
 'buy, IF(cash<=S, IF(S=0, 0*tg, short*cash/S), short+(cash-S)*tg/SUM(tg)), '
 'shares, MAP(buy, px, LAMBDA(b, p, IFERROR(FLOOR(b/p), ""))), '
 '{"Ticker", "Price (USD)", "Current Value (USD)", "Current %%", "Target %%", "Drift (pp)", "Status", "Target Value after cash (USD)", '
 '"Buy with new cash (USD)", "Whole shares to buy", "Full rebalance trade (USD)"; tk, px, mv, cur, tg, drift, status, desired, buy, shares, desired-mv}))'
 % (DR('A'), DR('E'), DR('B'), DR('T')))

RISK = ('=ARRAYFORMULA(LET(tk, FILTER(%s, %s<>""), st, %sA4:A53, '
 'w, MAP(tk, LAMBDA(x, SUMIFS(%s, %s, x))), '
 'vol, MAP(tk, LAMBDA(x, IFERROR(INDEX(FILTER(%sN4:N53, st=x), 1), "N/A"))), '
 'dd, MAP(tk, LAMBDA(x, IFERROR(INDEX(FILTER(%sO4:O53, st=x), 1), "N/A"))), '
 'cagr3, MAP(tk, LAMBDA(x, IFERROR((1+INDEX(FILTER(%s, %s=x), 1))^(1/3)-1, "N/A"))), '
 'cagr5, MAP(tk, LAMBDA(x, IFERROR((1+INDEX(FILTER(%s, %s=x), 1))^(1/5)-1, "N/A"))), '
 '{"Ticker", "Weight", "1Y Volatility", "1Y Max Drawdown", "3Y CAGR", "5Y CAGR"; tk, w, vol, dd, cagr3, cagr5}))'
 % (DR('A'), DR('A'), S, DR('Q'), DR('A'), S, S, DR('N'), DR('A'), DR('O'), DR('A')))

AM = "'Allocation Matrix'!"
LONG = [
 (f"{L}A1", [["Long-Term Investor View"]]),
 (f"{L}A2", [["Edit the yellow cells. Targets are pre-filled with today's weights as a placeholder: replace them with your own plan."]]),
 (f"{L}A3", [["Cash to deploy (USD)", "='Money '!A2"],
            ["Rebalance band (± pp)", 0.05],
            ["Alert: single holding above", 0.30],
            ["Alert: single country above", 0.70],
            ["Alert: single sector above", 0.40]]),
 (f"{L}A8", [['=IF(ABS(SUM(B10:B59)-1)>0.0005, "Warning: targets sum to "&TEXT(SUM(B10:B59), "0.0%")&" (should be 100%)", "Targets sum to 100%")']]),
 (f"{L}A9", [["Ticker", "Target %"]]),
 (f"{L}D9", [[REBAL]]),
 (f"{L}D8", [[f'=IFERROR("Held without a target: "&TEXTJOIN(", ", TRUE, FILTER({DR("A")}, {DR("A")}<>"", ISNA(MATCH({DR("A")}, A10:A59, 0)))), "Every holding has a target")']]),
 (f"{L}P3", [["Concentration & Diversification", ""],
            ["Holdings HHI", f'=LET(v, FILTER({DR("E")}, ISNUMBER({DR("E")})), SUMPRODUCT((v/SUM(v))^2))'],
            ["Effective number of holdings", "=IFERROR(1/Q4, \"\")"],
            ["Largest holding", f'=LET(t, SORT(FILTER({{{DR("A")}, {DR("Q")}}}, ISNUMBER({DR("Q")})), 2, FALSE), INDEX(t,1,1)&" ("&TEXT(INDEX(t,1,2), "0.0%")&")")'],
            ["Top country", f"={AM}I2&\" (\"&TEXT({AM}J2, \"0.0%\")&\")\""],
            ["Top sector", f"={AM}K2&\" (\"&TEXT({AM}L2, \"0.0%\")&\")\""],
            ["Top region", f"={AM}N2&\" (\"&TEXT({AM}O2, \"0.0%\")&\")\""],
            ["Effective number of countries", f'=IFERROR(1/SUMPRODUCT(FILTER({AM}J2:J60, {AM}I2:I60<>"", {AM}I2:I60<>"Unclassified")^2), "")'],
            ["Effective number of sectors", f'=IFERROR(1/SUMPRODUCT(FILTER({AM}L2:L60, {AM}K2:K60<>"", {AM}K2:K60<>"Unclassified")^2), "")'],
            ["Cash % of total", "='Money '!L2"],
            ["Money-weighted return (XIRR p.a.)", "='Money '!I2"],
            ["Weighted-avg 1Y volatility (no diversification credit)", '=IFERROR(SUMPRODUCT(FILTER(Q17:Q66, ISNUMBER(R17:R66)), FILTER(R17:R66, ISNUMBER(R17:R66)))/SUM(FILTER(Q17:Q66, ISNUMBER(R17:R66))), "")']]),
 (f"{L}P16", [[RISK]]),
]

# ============================ Overview ============================
O = "Overview!"
LT = "'Long-Term'!"
ALERTS = ('=ARRAYFORMULA(LET('
 'drift, IFERROR(FILTER(%sD10:D59&": "&%sJ10:J59&" ("&TEXT(%sI10:I59, "+0.0%%;-0.0%%")&" vs target)", (%sJ10:J59="Overweight")+(%sJ10:J59="Underweight")), ""), '
 'big, IFERROR(FILTER(%s&" is "&TEXT(%s, "0.0%%")&" of holdings (limit "&TEXT(%sB5, "0%%")&")", IFERROR(%s*1, 0)>%sB5), ""), '
 'ctry, IF(%sJ2>%sB6, "Country concentration: "&%sI2&" "&TEXT(%sJ2, "0.0%%"), ""), '
 'sec, IF(%sL2>%sB7, "Sector concentration: "&%sK2&" "&TEXT(%sL2, "0.0%%"), ""), '
 'cov, IFERROR(FILTER("Allocation data for "&%sT2:T51&": "&%sW2:W51, %sT2:T51<>"", %sW2:W51<>"OK"), ""), '
 'sig, IFERROR(FILTER(%sA4:A53&": "&%sP4:P53, %sA4:A53<>"", %sP4:P53<>"No flags"), ""), '
 'cashd, IF(\'Money \'!L2>0.1, "Cash drag: "&TEXT(\'Money \'!L2, "0.0%%")&" of the portfolio is uninvested", ""), '
 'all, VSTACK(drift, big, ctry, sec, cov, sig, cashd), out, FILTER(all, all<>""), IFERROR(out, "No alerts")))'
 % (LT, LT, LT, LT, LT, DR('A'), DR('Q'), LT, DR('Q'), LT, AM, LT, AM, AM, AM, LT, AM, AM,
    AM, AM, AM, AM, S, S, S, S))

MO = "'Money '!"
OVER = [
 (f"{O}A1", [["Portfolio Overview"]]),
 (f"{O}A2", [['="Updated "&TEXT(NOW(), "yyyy-mm-dd hh:mm")&"  ·  Google Finance prices can be delayed up to 20 minutes"']]),
 (f"{O}A4", [["Total value (USD)", "Total value (HKD)", "Invested (market value)", "Cash", "Net deposits", "Total P/L"],
            [f"={MO}J2", f"={MO}K2", f"={MO}C2", f"={MO}A2", f"={MO}G2", f"={MO}D2"]]),
 (f"{O}A7", [["Return on deposits", "Money-weighted return (XIRR p.a.)", "Unrealized P/L", "Realized P/L", "Day P/L", "Cash %"],
            [f"={MO}M2", f"={MO}I2", f"=SUM({DR('F')})", f"={MO}F2", f"={MO}N2", f"={MO}L2"]]),
 (f"{O}A10", [["Alerts"]]),
 (f"{O}A11", [[ALERTS]]),
]

ALL = FORM + DASH + MONEY + ALLOC + SHORT + LONG + OVER
