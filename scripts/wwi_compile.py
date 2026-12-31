import os, json, urllib.request, urllib.error
pw = os.environ['WWI_PW']
CORE = 'http://core-api:3001'; ING = 'http://localhost:3002'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(base, path, data=None):
    r = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=H)
    try:
        return json.load(urllib.request.urlopen(r, timeout=900))
    except urllib.error.HTTPError as e:
        return {'__error__': e.code, 'body': e.read().decode()[:400]}
doms = req(CORE, '/api/v1/domains')
e = [d for d in doms if d['name'] == 'wwi']
did = e[0]['id'] if e else req(CORE, '/api/v1/domains', {'name': 'wwi', 'display_name': 'Wide World Importers', 'description': '真实业务库'})['id']
url = f'postgresql+psycopg://postgres:{pw}@host.docker.internal:5432/wideworldimporters'
srcs = req(CORE, '/api/v1/sources')
s = [z for z in srcs if z['name'] == 'wwi-sales']
sid = s[0]['id'] if s else req(CORE, '/api/v1/sources', {'kind': 'database', 'name': 'wwi-sales', 'domain_id': did, 'config': {'url': url, 'schema': 'sales'}})['id']
print('SOURCE:', sid)
print('INGEST:', json.dumps(req(ING, '/api/v1/database/ingest', {'source_id': sid}), ensure_ascii=False))
comp = req(ING, '/api/v1/database/compile', {'source_id': sid})
print('COMPILE:', json.dumps(comp, ensure_ascii=False))
concepts = req(CORE, f'/api/v1/concepts?domain_id={did}')
print('CONCEPTS:', [c['name'] for c in concepts])
res = req(CORE, '/api/v1/search', {'query': '客户订单发票', 'mode': 'domain', 'domains': [did], 'top_k': 5})
print('SEARCH 客户订单发票:')
for h in res['hits']:
    print('  ', h['type'], h['name'], h['score'])
