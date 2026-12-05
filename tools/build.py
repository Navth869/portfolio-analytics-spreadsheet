import json, sys
from g import gws, batch, getv, meta
import re
import formulas as FM

m = meta()
ids = {s['properties']['title']: s['properties']['sheetId'] for s in m['sheets']}

# 1. new tabs
new = [t for t in ["Overview", "Long-Term", "Short-Term"] if t not in ids]
if new:
    batch([{'addSheet': {'properties': {'title': t, 'index': i, 'gridProperties': {'rowCount': 120, 'columnCount': 26}}}}
           for i, t in enumerate(new)])
    m = meta(); ids = {s['properties']['title']: s['properties']['sheetId'] for s in m['sheets']}

# 2. prefill targets with today's weights (placeholder), before clearing dashboard
cur = getv(["'IBKR Dashboard'!A2:A51", "'IBKR Dashboard'!E2:E51"], 'UNFORMATTED_VALUE')['valueRanges']
tk = [r[0] for r in cur[0].get('values', []) if r and r[0]]
mv = [r[0] if r and isinstance(r[0], (int, float)) else 0 for r in cur[1].get('values', [])][:len(tk)]
tot = sum(mv) or 1
tg = [round(v / tot, 2) for v in mv]
if tg: tg[tg.index(max(tg))] += round(1 - sum(tg), 2)
existing_targets = getv(["'Long-Term'!A10:B59"], 'UNFORMATTED_VALUE')['valueRanges'][0].get('values')

# 3. clear old spill areas / stray cells
def a1(ref):
    sh, cell = ref.rsplit('!', 1); sh = sh.strip("'")
    mm = re.match(r'([A-Z]+)(\d+)', cell); col = 0
    for ch in mm.group(1): col = col * 26 + ord(ch) - 64
    return ids[sh], int(mm.group(2)) - 1, col - 1
def cellval(v):
    if isinstance(v, (int, float)): return {'userEnteredValue': {'numberValue': v}}
    if isinstance(v, str) and v.startswith('='): return {'userEnteredValue': {'formulaValue': v}}
    if v in ('', None): return {}
    return {'userEnteredValue': {'stringValue': v}}
def clr(sheet, r0, r1, c0, c1):
    return {'updateCells': {'range': {'sheetId': ids[sheet], 'startRowIndex': r0, 'endRowIndex': r1, 'startColumnIndex': c0, 'endColumnIndex': c1}, 'fields': 'userEnteredValue'}}
W = [clr('IBKR Dashboard', 1, 1000, 0, 26), clr('Allocation Matrix', 0, 996, 8, 26), clr('Money ', 0, 2, 0, 26), clr('IBKR form', 0, 1, 10, 12)]

# 4. write formulas
data = list(FM.ALL)
if not existing_targets:
    data.append(("'Long-Term'!A10", [[t, round(w, 2)] for t, w in zip(tk, tg)]))
for ref, vals in data:
    sid, r, c = a1(ref)
    W.append({'updateCells': {'start': {'sheetId': sid, 'rowIndex': r, 'columnIndex': c},
              'rows': [{'values': [cellval(v) for v in row]} for row in vals], 'fields': 'userEnteredValue'}})
batch(W)

# 5. formatting
def rng(sheet, r0, r1, c0, c1):
    return {'sheetId': ids[sheet], 'startRowIndex': r0, 'endRowIndex': r1, 'startColumnIndex': c0, 'endColumnIndex': c1}
def fmt(sheet, r0, r1, c0, c1, pattern=None, typ='NUMBER', bold=None, bg=None, fg=None, size=None, wrap=None):
    cf, fields = {}, []
    if pattern: cf['numberFormat'] = {'type': typ, 'pattern': pattern}; fields.append('userEnteredFormat.numberFormat')
    tf = {}
    if bold is not None: tf['bold'] = bold
    if fg: tf['foregroundColor'] = fg
    if size: tf['fontSize'] = size
    if tf: cf['textFormat'] = tf; fields += ['userEnteredFormat.textFormat.' + k for k in tf]
    if bg: cf['backgroundColor'] = bg; fields.append('userEnteredFormat.backgroundColor')
    if wrap: cf['wrapStrategy'] = wrap; fields.append('userEnteredFormat.wrapStrategy')
    return {'repeatCell': {'range': rng(sheet, r0, r1, c0, c1), 'cell': {'userEnteredFormat': cf}, 'fields': ','.join(fields)}}

NAVY = {'red': 0.11, 'green': 0.20, 'blue': 0.35}; WHITE = {'red': 1, 'green': 1, 'blue': 1}
PALE = {'red': 0.93, 'green': 0.95, 'blue': 0.98}; YELLOW = {'red': 1, 'green': 0.97, 'blue': 0.80}
USD = '$#,##0.00;-$#,##0.00'; PCT = '0.00%'; HKD = '"HK$"#,##0;-"HK$"#,##0'
hdr = lambda sh, r, c0, c1: fmt(sh, r, r + 1, c0, c1, bold=True, bg=NAVY, fg=WHITE, wrap='WRAP')
title = lambda sh: fmt(sh, 0, 1, 0, 1, bold=True, size=16, fg=NAVY)

R = []
# Dashboard: copy row-2 formats down to row 51, then format new columns P:T
R.append({'copyPaste': {'source': rng('IBKR Dashboard', 1, 2, 0, 15), 'destination': rng('IBKR Dashboard', 2, 51, 0, 15), 'pasteType': 'PASTE_FORMAT'}})
R += [hdr('IBKR Dashboard', 0, 0, 20), fmt('IBKR Dashboard', 1, 51, 15, 16, USD), fmt('IBKR Dashboard', 1, 51, 16, 17, PCT),
      fmt('IBKR Dashboard', 1, 51, 17, 18, USD), fmt('IBKR Dashboard', 1, 51, 19, 20, '0.0000')]
# Money
R += [hdr('Money ', 0, 0, 15), fmt('Money ', 1, 2, 0, 4, USD), fmt('Money ', 1, 2, 4, 5, PCT), fmt('Money ', 1, 2, 5, 8, USD),
      fmt('Money ', 1, 2, 8, 9, PCT), fmt('Money ', 1, 2, 9, 10, USD), fmt('Money ', 1, 2, 10, 11, HKD),
      fmt('Money ', 1, 2, 11, 13, PCT), fmt('Money ', 1, 2, 13, 15, USD)]
# IBKR form realized column
R += [fmt('IBKR form', 1, 50525, 10, 11, USD), hdr('IBKR form', 0, 7, 11)]
# Allocation Matrix outputs
R += [hdr('Allocation Matrix', 0, 8, 12), hdr('Allocation Matrix', 0, 13, 15), hdr('Allocation Matrix', 0, 16, 18), hdr('Allocation Matrix', 0, 19, 23),
      fmt('Allocation Matrix', 1, 80, 9, 10, PCT), fmt('Allocation Matrix', 1, 80, 11, 12, PCT), fmt('Allocation Matrix', 1, 80, 14, 15, PCT),
      fmt('Allocation Matrix', 1, 80, 20, 22, '0.0%')]
# Short-Term
sp = {1: USD, 2: PCT, 3: USD, 4: PCT, 5: USD, 6: USD, 7: USD, 8: PCT, 9: PCT, 11: '0.0', 12: '0.00', 13: PCT, 14: PCT}
R += [title('Short-Term'), hdr('Short-Term', 2, 0, 16), hdr('Short-Term', 2, 17, 19), hdr('Short-Term', 22, 17, 19)]
R += [fmt('Short-Term', 3, 53, c, c + 1, p) for c, p in sp.items()]
R += [fmt('Short-Term', 3, 9, 18, 19, bg=YELLOW), fmt('Short-Term', 4, 5, 18, 19, USD), fmt('Short-Term', 5, 6, 18, 19, PCT),
      fmt('Short-Term', 8, 9, 18, 19, USD), fmt('Short-Term', 9, 12, 18, 19, '#,##0.00'), fmt('Short-Term', 12, 14, 18, 19, USD),
      fmt('Short-Term', 15, 16, 18, 19, '#,##0'), fmt('Short-Term', 16, 17, 18, 19, USD), fmt('Short-Term', 17, 18, 18, 19, PCT),
      fmt('Short-Term', 18, 19, 18, 19, USD), fmt('Short-Term', 20, 21, 18, 19, '#,##0.00'),
      fmt('Short-Term', 24, 25, 18, 19, PCT), fmt('Short-Term', 25, 27, 18, 19, USD), fmt('Short-Term', 27, 28, 18, 19, '0.00'),
      fmt('Short-Term', 28, 32, 18, 19, USD)]
# Long-Term
R += [title('Long-Term'), hdr('Long-Term', 8, 0, 2), hdr('Long-Term', 8, 3, 14), hdr('Long-Term', 2, 15, 17), hdr('Long-Term', 15, 15, 21),
      fmt('Long-Term', 2, 7, 1, 2, bg=YELLOW), fmt('Long-Term', 9, 59, 0, 2, bg=YELLOW),
      fmt('Long-Term', 2, 3, 1, 2, USD), fmt('Long-Term', 3, 7, 1, 2, PCT), fmt('Long-Term', 9, 59, 1, 2, '0.0%'),
      fmt('Long-Term', 9, 59, 4, 6, USD), fmt('Long-Term', 9, 59, 6, 9, '0.0%'), fmt('Long-Term', 9, 59, 10, 12, USD),
      fmt('Long-Term', 9, 59, 12, 13, '#,##0'), fmt('Long-Term', 9, 59, 13, 14, USD),
      fmt('Long-Term', 3, 4, 16, 17, '0.000'), fmt('Long-Term', 4, 5, 16, 17, '0.0'), fmt('Long-Term', 10, 12, 16, 17, '0.0'),
      fmt('Long-Term', 12, 15, 16, 17, PCT), fmt('Long-Term', 16, 66, 16, 21, PCT)]
# Overview
R += [title('Overview'), fmt('Overview', 3, 4, 0, 6, bold=True, bg=NAVY, fg=WHITE, wrap='WRAP'), fmt('Overview', 6, 7, 0, 6, bold=True, bg=NAVY, fg=WHITE, wrap='WRAP'),
      fmt('Overview', 4, 5, 0, 6, bold=True, size=14, bg=PALE), fmt('Overview', 7, 8, 0, 6, bold=True, size=14, bg=PALE),
      fmt('Overview', 4, 5, 0, 1, USD), fmt('Overview', 4, 5, 1, 2, HKD), fmt('Overview', 4, 5, 2, 6, USD),
      fmt('Overview', 7, 8, 0, 2, PCT), fmt('Overview', 7, 8, 2, 5, USD), fmt('Overview', 7, 8, 5, 6, PCT),
      fmt('Overview', 9, 10, 0, 6, bold=True, size=12, fg=NAVY)]
# column widths
def width(sheet, c0, c1, px):
    return {'updateDimensionProperties': {'range': {'sheetId': ids[sheet], 'dimension': 'COLUMNS', 'startIndex': c0, 'endIndex': c1},
                                          'properties': {'pixelSize': px}, 'fields': 'pixelSize'}}
R += [width('Overview', 0, 6, 150), width('Long-Term', 0, 1, 190), width('Long-Term', 3, 14, 110), width('Long-Term', 15, 16, 260),
      width('Long-Term', 16, 17, 170), width('Short-Term', 0, 15, 95), width('Short-Term', 10, 11, 150), width('Short-Term', 15, 16, 260),
      width('Short-Term', 17, 18, 210), width('Short-Term', 18, 19, 120), width('IBKR Dashboard', 15, 20, 120),
      width('Allocation Matrix', 13, 14, 170), width('Allocation Matrix', 16, 17, 160), width('Allocation Matrix', 17, 18, 160),
      width('Allocation Matrix', 19, 20, 110), width('Allocation Matrix', 22, 23, 290)]
# frozen header rows
R += [{'updateSheetProperties': {'properties': {'sheetId': ids[t], 'gridProperties': {'frozenRowCount': n}}, 'fields': 'gridProperties.frozenRowCount'}}
      for t, n in [('IBKR Dashboard', 1), ('Short-Term', 3)]]
# dropdown for stop method
R.append({'setDataValidation': {'range': rng('Short-Term', 6, 7, 18, 19), 'rule': {'condition': {'type': 'ONE_OF_LIST',
          'values': [{'userEnteredValue': 'ATR'}, {'userEnteredValue': 'Price'}]}, 'showCustomUi': True, 'strict': True}}})
# conditional formats on dashboard: extend ranges from rows 2-11 to 2-51
dash = next(s for s in m['sheets'] if s['properties']['title'] == 'IBKR Dashboard')
for i, rule in enumerate(dash.get('conditionalFormats', [])):
    for r_ in rule['ranges']: r_['endRowIndex'] = 51
    R.append({'updateConditionalFormatRule': {'index': i, 'sheetId': ids['IBKR Dashboard'], 'rule': rule}})
# Short-Term: green/red for 1D % and RSI zones
def cf(sheet, r0, r1, c0, c1, typ, vals, color):
    return {'addConditionalFormatRule': {'index': 0, 'rule': {'ranges': [rng(sheet, r0, r1, c0, c1)], 'booleanRule': {
        'condition': {'type': typ, 'values': [{'userEnteredValue': v} for v in vals]}, 'format': {'textFormat': {'foregroundColor': color, 'bold': True}}}}}}
GREEN = {'red': 0.05, 'green': 0.5, 'blue': 0.2}; RED = {'red': 0.75, 'green': 0.1, 'blue': 0.1}
R += [cf('Short-Term', 3, 53, 2, 3, 'NUMBER_GREATER', ['0'], GREEN), cf('Short-Term', 3, 53, 2, 3, 'NUMBER_LESS', ['0'], RED),
      cf('Short-Term', 3, 53, 11, 12, 'NUMBER_GREATER_THAN_EQ', ['70'], RED), cf('Short-Term', 3, 53, 11, 12, 'NUMBER_LESS_THAN_EQ', ['30'], GREEN),
      cf('Short-Term', 3, 53, 10, 11, 'TEXT_STARTS_WITH', ['Uptrend'], GREEN), cf('Short-Term', 3, 53, 10, 11, 'TEXT_STARTS_WITH', ['Downtrend'], RED),
      cf('Long-Term', 9, 59, 9, 10, 'TEXT_EQ', ['Overweight'], RED), cf('Long-Term', 9, 59, 9, 10, 'TEXT_EQ', ['Underweight'], {'red': 0.8, 'green': 0.45, 'blue': 0}),
      cf('Allocation Matrix', 1, 60, 22, 23, 'TEXT_EQ', ['OK'], GREEN), cf('Allocation Matrix', 1, 60, 22, 23, 'TEXT_STARTS_WITH', ['Missing'], RED),
      cf('Overview', 4, 5, 5, 6, 'NUMBER_LESS', ['0'], RED), cf('Overview', 4, 5, 5, 6, 'NUMBER_GREATER', ['0'], GREEN)]

# 6. charts -> Overview, ranges extended
def src(sheet, c0, c1, r1=51):
    return {'sourceRange': {'sources': [rng(sheet, 0, r1, c0, c1)]}}
def pie(title_, sheet, dc, vc, r1=51):
    return {'title': title_, 'pieChart': {'legendPosition': 'RIGHT_LEGEND', 'pieHole': 0.45, 'domain': src(sheet, dc, dc + 1, r1), 'series': src(sheet, vc, vc + 1, r1)},
            'hiddenDimensionStrategy': 'SKIP_HIDDEN_ROWS_AND_COLUMNS'}
def pos(row, col):
    return {'overlayPosition': {'anchorCell': {'sheetId': ids['Overview'], 'rowIndex': row, 'columnIndex': col}, 'widthPixels': 480, 'heightPixels': 320}}
charts = {c['chartId']: s['properties']['title'] for s in m['sheets'] for c in s.get('charts', [])}
plan = [('Holdings by market value', 'IBKR Dashboard', 0, 4, 3, 7), ('Country look-through', 'Allocation Matrix', 8, 9, 3, 12),
        ('Sector look-through', 'Allocation Matrix', 10, 11, 20, 7), ('Region look-through', 'Allocation Matrix', 13, 14, 20, 12)]
existing = [cid for cid, t in charts.items() if t in ('IBKR Dashboard', 'Allocation Matrix')]
# map: dashboard chart -> holdings; allocation charts: 257266199 country, 2038952011 sector
cmap = {}
for cid in existing:
    if charts[cid] == 'IBKR Dashboard': cmap[cid] = plan[0]
cmap.update({c: p for c, p in [(257266199, plan[1]), (2038952011, plan[2])] if c in existing})
for cid, (t, sh, dc, vc, row, col) in cmap.items():
    R.append({'updateChartSpec': {'chartId': cid, 'spec': pie(t, sh, dc, vc)}})
    R.append({'updateEmbeddedObjectPosition': {'objectId': cid, 'newPosition': {'overlayPosition': pos(row, col)['overlayPosition']}, 'fields': '*'}})
if not any(s['properties']['title'] == 'Overview' and s.get('charts') and len(s['charts']) >= 4 for s in m['sheets']):
    t, sh, dc, vc, row, col = plan[3]
    R.append({'addChart': {'chart': {'spec': pie(t, sh, dc, vc), 'position': pos(row, col)}}})
batch(R)
print('build ok', len(R), 'requests')
