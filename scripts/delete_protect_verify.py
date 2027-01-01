import json, urllib.request, urllib.error
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(base, path, data=None, method=None):
    r = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=H, method=method)
    try:
        return 200, json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]
CORE = 'http://127.0.0.1:3101'; ING = 'http://127.0.0.1:3102'
srcs = req(CORE, '/api/v1/sources')[1]
db = [s for s in srcs if s['name'] == 'demo-erp-db'][0]['id']
print('SOURCE refs:', req(CORE, f'/api/v1/sources/{db}/references')[1])
code, body = req(CORE, f'/api/v1/sources/{db}', method='DELETE')
print('DELETE source no-force:', code, body[:120])
wwi = [d for d in req(CORE, '/api/v1/domains')[1] if d['name'] == 'wwi'][0]['id']
cust = [c for c in req(CORE, f'/api/v1/concepts?domain_id={wwi}')[1] if c['name'] == 'Customer'][0]['id']
print('CONCEPT refs:', req(CORE, f'/api/v1/concepts/{cust}/references')[1])
code, body = req(CORE, f'/api/v1/concepts/{cust}', method='DELETE')
print('DELETE concept no-force:', code, body[:120])
def show(b):
    return json.dumps(b, ensure_ascii=False)[:120] if isinstance(b, (dict, list)) else str(b)[:120]
docs = req(ING, '/api/v1/documents')[1]
target = None
for d in docs:
    r = req(ING, f"/api/v1/documents/{d['id']}/references")[1]
    if r.get('total', 0) > 0:
        target = (d['id'], d['title'], r); break
if target:
    print('DOC refs:', target[1], target[2])
    code, body = req(ING, f'/api/v1/documents/{target[0]}', method='DELETE')
    print('DELETE referenced doc no-force:', code, show(body))
else:
    print('no doc with evidence found')
tmp = req(CORE, '/api/v1/sources', {'kind': 'upload', 'name': 'tmp-del-test', 'config': {}})[1]
code, body = req(CORE, f"/api/v1/sources/{tmp['id']}", method='DELETE')
print('DELETE unreferenced temp:', code, show(body))
