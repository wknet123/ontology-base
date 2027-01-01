import json, urllib.request, urllib.error
H = {'Authorization': 'Bearer ontology-dev-token'}
def req(base, path):
    try:
        return json.load(urllib.request.urlopen(urllib.request.Request(base + path, headers=H), timeout=60))
    except urllib.error.HTTPError as e:
        return {'__error__': e.code, 'body': e.read().decode()[:200]}
CORE = 'http://127.0.0.1:3101'; ING = 'http://127.0.0.1:3102'
srcs = req(CORE, '/api/v1/sources')
db = [s for s in srcs if s['name'] == 'demo-erp-db'][0]['id']
fs = [s for s in srcs if s['name'] == 'feishu-prod'][0]['id']
print('SCHEMAS:', req(ING, f'/api/v1/database/schemas?source_id={db}'))
tabs = req(ING, f'/api/v1/database/tables?source_id={db}&schema=public')
print('TABLES:', [(t['name'], t['row_count']) for t in tabs] if isinstance(tabs, list) else tabs)
cols = req(ING, f'/api/v1/database/columns?source_id={db}&schema=public&table=customers')
print('COLUMNS customers:', [(c['name'], c['type'], c['primary']) for c in cols][:5] if isinstance(cols, list) else cols)
rows = req(ING, f'/api/v1/database/rows?source_id={db}&schema=public&table=customers&limit=2')
print('ROWS:', rows if isinstance(rows, dict) and '__error__' in rows else {'columns': rows.get('columns'), 'n': len(rows.get('rows', []))})
print('FEISHU_ROOT:', req(ING, f'/api/v1/feishu/root?source_id={fs}'))
