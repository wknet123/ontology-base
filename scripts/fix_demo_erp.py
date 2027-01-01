import json, urllib.request
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(path, data=None, method=None):
    r = urllib.request.Request('http://127.0.0.1:3101' + path, data=json.dumps(data).encode() if data is not None else None, headers=H, method=method)
    return json.load(urllib.request.urlopen(r, timeout=60))
s = [x for x in req('/api/v1/sources') if x['name'] == 'demo-erp'][0]
u = req(f"/api/v1/sources/{s['id']}", {'config': {'url': 'postgresql+psycopg://ontology:ontology-dev-pw@postgres:5432/demo_erp', 'schema': 'public'}}, 'PATCH')
print('patched demo-erp config:', u['config'])
