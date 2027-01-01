import json, urllib.request
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(base, path, data=None, method=None):
    r = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=H, method=method)
    return json.load(urllib.request.urlopen(r, timeout=200))
CORE = 'http://127.0.0.1:3101'; ING = 'http://127.0.0.1:3102'
db = [s for s in req(CORE, '/api/v1/sources') if s['name'] == 'demo-erp-db'][0]
print('before status:', db['status'])
r = req(ING, f"/api/v1/sources/{db['id']}/run", {}, 'POST')
print('run ok:', r.get('ok'), '| stats concepts:', r.get('stats', {}).get('concepts'))
after = [s for s in req(CORE, '/api/v1/sources') if s['id'] == db['id']][0]
print('after status:', after['status'])
