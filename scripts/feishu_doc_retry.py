import json, urllib.request, urllib.error
CORE = 'http://127.0.0.1:3101'; ING = 'http://127.0.0.1:3102'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(base, path, data=None):
    r = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=H)
    try:
        return json.load(urllib.request.urlopen(r, timeout=300))
    except urllib.error.HTTPError as e:
        return {'__error__': e.code, 'body': e.read().decode()[:500]}
srcs = req(CORE, '/api/v1/sources')
src = [s for s in srcs if s['name'] == 'feishu-doc'][0]
sid = src['id']
print('SYNC:', json.dumps(req(ING, '/api/v1/feishu/sync', {'source_id': sid}), ensure_ascii=False))
docs = req(ING, '/api/v1/documents')
print('DOCS:', json.dumps(docs[:3], ensure_ascii=False))
inst = req(ING, f"/api/v1/instances?domain_id={src['domain_id']}")
print('INSTANCES_TOTAL:', len(inst))
