import json, urllib.request
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(base, path, data=None, method=None):
    r = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=H, method=method)
    return json.load(urllib.request.urlopen(r, timeout=120))
CORE = 'http://127.0.0.1:3101'; CONSOLE = 'http://127.0.0.1:3100'
srcs = req(CORE, '/api/v1/sources')
db = [s for s in srcs if s['kind'] == 'database' and s['name'] == 'demo-erp-db'][0]
print('database source:', db['name'], db['id'])
t = req(CONSOLE, f"/api/v1/sources/{db['id']}/test", {}, 'POST')
print('TEST via console proxy -> ingestion:', t)
fin = [d for d in req(CORE, '/api/v1/domains') if d['name'] == 'finance'][0]['id']
print('FINANCE_ID=' + fin)
