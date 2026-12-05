import json,os,subprocess,sys
# Set SHEET_ID to the ID of YOUR copy of the spreadsheet (the part of the URL after /d/).
SID=os.environ['SHEET_ID']
def gws(*args, params=None, body=None):
    cmd=['gws',*args]
    p={'spreadsheetId':SID}; p.update(params or {})
    cmd+=['--params',json.dumps(p)]
    if body is not None: cmd+=['--json',json.dumps(body)]
    r=subprocess.run(cmd,capture_output=True,text=True)
    if r.returncode!=0: print('ERR',r.stdout[:2000],r.stderr[:1000]); sys.exit(1)
    return json.loads(r.stdout) if r.stdout.strip() else {}
def batch(reqs): return gws('sheets','spreadsheets','batchUpdate',body={'requests':reqs})
def setv(data): return gws('sheets','spreadsheets','values','batchUpdate',body={'valueInputOption':'USER_ENTERED','data':[{'range':r,'values':v} for r,v in data]})
def getv(ranges,render='FORMATTED_VALUE'): return gws('sheets','spreadsheets','values','batchGet',params={'ranges':ranges,'valueRenderOption':render})
def clear(ranges): return gws('sheets','spreadsheets','values','batchClear',body={'ranges':ranges})
def meta(): return gws('sheets','spreadsheets','get',params={'fields':'sheets(properties(sheetId,title,index),conditionalFormats,charts(chartId))'})
