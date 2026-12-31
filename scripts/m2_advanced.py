import json, urllib.request, urllib.error
CORE = 'http://127.0.0.1:3101'; ING = 'http://127.0.0.1:3102'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(base, path, data=None):
    r = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=H)
    try:
        return json.load(urllib.request.urlopen(r, timeout=400))
    except urllib.error.HTTPError as e:
        return {'__error__': e.code, 'body': e.read().decode()[:400]}
doms = req(CORE, '/api/v1/domains')
did = [d for d in doms if d['name'] == 'erp'][0]['id']
srcs = req(CORE, '/api/v1/sources')
sid = [z for z in srcs if z['name'] == 'demo-erp-db'][0]['id']
print('COMPILE:', json.dumps(req(ING, '/api/v1/database/compile', {'source_id': sid}), ensure_ascii=False))
concepts = req(CORE, f'/api/v1/concepts?domain_id={did}')
print('CONCEPTS:', [c['name'] for c in concepts])
for c in concepts:
    det = req(CORE, f"/api/v1/concepts/{c['id']}")
    sem = [r['kind'] for r in det['relationships'] if 'semantic' in r['kind']]
    if sem:
        print('SEMANTIC_FK', c['name'], sem)
    if '同构族' in (det['concept']['description'] or ''):
        print('FAMILY', c['name'], '->', det['concept']['description'])
queries = ["SELECT SUM(total_amount) FROM orders WHERE status='completed'", 'SELECT COUNT(*) FROM customers']
print('METRICS:', json.dumps(req(ING, '/api/v1/database/metrics', {'source_id': sid, 'queries': queries}), ensure_ascii=False))
cust = [c for c in concepts if c['name'] == 'Customer'][0]
req(CORE, '/api/v1/certify', {'subject_type': 'concept', 'subject_id': cust['id'], 'state': 'certified', 'actor': 'demo'})
rc = req(ING, '/api/v1/database/compile', {'source_id': sid})
print('RECOMPILE skipped:', rc.get('skipped'), '| new concepts:', rc.get('concepts'))
