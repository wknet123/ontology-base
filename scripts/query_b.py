import json, urllib.request, sys
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(path, data):
    r = urllib.request.Request('http://127.0.0.1:3101' + path, data=json.dumps(data).encode(), headers=H)
    return json.load(urllib.request.urlopen(r, timeout=120))
srcs = req('/api/v1/sources', None) if False else json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:3101/api/v1/sources', headers=H)))
wwi = [s for s in srcs if s['name'] == 'wwi-sales'][0]['id']
q = sys.argv[1] if len(sys.argv) > 1 else 'How many customers are in the sales.customers table?'
r = req('/api/v1/query', {'question': q, 'source_id': wwi})
print('B ok:', r.get('ok'))
print('B sql:', r.get('sql'))
print('B rows:', json.dumps(r.get('rows'), ensure_ascii=False, default=str)[:300])
print('B error:', r.get('error'))
