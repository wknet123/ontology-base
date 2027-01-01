import json, urllib.request
H = {'Authorization': 'Bearer ontology-dev-token'}
def req(base, path):
    return json.load(urllib.request.urlopen(urllib.request.Request(base + path, headers=H), timeout=60))
CORE = 'http://127.0.0.1:3101'; ING = 'http://127.0.0.1:3102'
for s in req(CORE, '/api/v1/sources'):
    r = req(CORE, f"/api/v1/sources/{s['id']}/references")
    if r['mappings'] == 0 and r['documents'] == 1 and r['catalog_tables'] == 0:
        print('MATCH source:', s['name'], '| kind:', s['kind'], '| refs:', r)
        docs = [d for d in req(ING, '/api/v1/documents') if d['source_id'] == s['id']]
        for d in docs:
            dr = req(ING, f"/api/v1/documents/{d['id']}/references")
            print('   document:', d['title'], '| doc refs:', dr)
