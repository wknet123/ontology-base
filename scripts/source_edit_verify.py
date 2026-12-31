import json, urllib.request
CORE = 'http://127.0.0.1:3101'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(path, data=None, method=None):
    r = urllib.request.Request(CORE + path, data=json.dumps(data).encode() if data is not None else None, headers=H, method=method)
    return json.load(urllib.request.urlopen(r, timeout=60))
doms = req('/api/v1/domains')
did = [d for d in doms if d['name'] == 'erp'][0]['id']
s = req('/api/v1/sources', {'kind': 'upload', 'name': 'tmp-edit-test', 'domain_id': did, 'config': {'a': 1}})
sid = s['id']
print('created config:', s['config'])
u = req(f'/api/v1/sources/{sid}', {'name': 'tmp-renamed', 'config': {'b': 2}}, 'PATCH')
print('after PATCH name:', u['name'], '| config merged:', u['config'])
req(f'/api/v1/sources/{sid}', None, 'DELETE')
gone = [x for x in req('/api/v1/sources') if x['id'] == sid]
print('after DELETE exists:', bool(gone))
