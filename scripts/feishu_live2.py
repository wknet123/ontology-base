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
src = [s for s in srcs if s['name'] == 'feishu-prod'][0]
sid = src['id']
files = req(ING, f'/api/v1/feishu/files?source_id={sid}')
print('FILES:', json.dumps(files, ensure_ascii=False)[:2000])
if isinstance(files, list):
    print('SYNC:', json.dumps(req(ING, '/api/v1/feishu/sync', {'source_id': sid}), ensure_ascii=False))
    inst = req(ING, f"/api/v1/instances?domain_id={src['domain_id']}")
    print('INSTANCES_COUNT:', len(inst))
    for i in inst[:8]:
        print('  ', i['natural_key'], json.dumps(i['attrs'], ensure_ascii=False)[:120])
else:
    print('PREVIEW_FAILED, not syncing')
