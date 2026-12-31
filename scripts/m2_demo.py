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
e = [d for d in doms if d['name'] == 'erp']
did = e[0]['id'] if e else req(CORE, '/api/v1/domains', {'name': 'erp', 'display_name': '企业资源计划', 'description': 'ERP 结构化本体'})['id']
srcs = req(CORE, '/api/v1/sources')
s = [z for z in srcs if z['name'] == 'demo-erp-db']
url = 'postgresql+psycopg://ontology:ontology-dev-pw@postgres:5432/demo_erp'
sid = s[0]['id'] if s else req(CORE, '/api/v1/sources', {'kind': 'database', 'name': 'demo-erp-db', 'domain_id': did, 'config': {'url': url}})['id']
print('INGEST:', json.dumps(req(ING, '/api/v1/database/ingest', {'source_id': sid}), ensure_ascii=False))
print('COMPILE:', json.dumps(req(ING, '/api/v1/database/compile', {'source_id': sid}), ensure_ascii=False))
concepts = req(CORE, f'/api/v1/concepts?domain_id={did}')
print('CONCEPTS:', [(c['name'], c['display_name']) for c in concepts])
for c in concepts:
    det = req(CORE, f"/api/v1/concepts/{c['id']}")
    if det['relationships']:
        print('RELS', c['name'], [(r['kind'], r['validated']) for r in det['relationships']])
res = req(CORE, '/api/v1/search', {'query': '客户订单金额', 'mode': 'domain', 'domains': [did], 'top_k': 5})
print('SEARCH 客户订单金额:')
for h in res['hits']:
    print('  ', h['type'], h['name'], h['score'])
