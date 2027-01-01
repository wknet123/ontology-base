import json, urllib.request, urllib.error
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(base, path, data=None, method=None):
    r = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=H, method=method)
    try:
        return json.load(urllib.request.urlopen(r, timeout=200))
    except urllib.error.HTTPError as e:
        return {'__error__': e.code, 'body': e.read().decode()[:200]}
CORE = 'http://127.0.0.1:3101'; ING = 'http://127.0.0.1:3102'
db = [s for s in req(CORE, '/api/v1/sources') if s['name'] == 'demo-erp-db'][0]['id']
erp = [d for d in req(CORE, '/api/v1/domains') if d['name'] == 'erp'][0]['id']
print('DISCONNECT:', req(CORE, f'/api/v1/sources/{db}/disconnect', {}, 'POST'))
def search(inc):
    return req(CORE, '/api/v1/search', {'query': '', 'mode': 'domain', 'domains': [erp], 'pipeline': 'keyword', 'top_k': 50, 'include_disconnected': inc})
rt = search(True); rf = search(False)
print('search include_disconnected=True hits:', len(rt['hits']), '| disconnected flagged:', sum(1 for h in rt['hits'] if h['extra'].get('disconnected')))
print('search include_disconnected=False hits:', len(rf['hits']))
g = req(CORE, f'/api/v1/graph?domain_id={erp}')
print('graph disconnected nodes:', sum(1 for n in g['nodes'] if n.get('disconnected')), '| edges:', sum(1 for e in g['edges'] if e.get('disconnected')))
print('RECONNECT run:', req(ING, f'/api/v1/sources/{db}/run', {'source_id': db}, 'POST').get('ok'))
print('status after reconnect:', [s['status'] for s in req(CORE, '/api/v1/sources') if s['id'] == db][0])
