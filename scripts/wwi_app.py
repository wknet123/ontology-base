import json, urllib.request
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(base, path, data=None, method=None):
    r = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=H, method=method)
    return json.load(urllib.request.urlopen(r, timeout=300))
CORE = 'http://127.0.0.1:3101'; ING = 'http://127.0.0.1:3102'
wwi = [s for s in req(CORE, '/api/v1/sources') if s['name'] == 'wwi-sales'][0]
sid = wwi['id']
req(CORE, '/api/v1/sources/' + sid, {'config': {'schema': 'sales,warehouse,application'}}, 'PATCH')
print('INGEST:', req(ING, '/api/v1/database/ingest', {'source_id': sid}))
r = req(CORE, '/api/v1/query', {'question': 'What was revenue for the USB food flash drive - sushi roll in Pennsylvania in June 2015?', 'source_id': sid})
print('B ok:', r.get('ok'))
print('B sql:', r.get('sql'))
print('B rows:', json.dumps(r.get('rows'), default=str))
print('B err:', r.get('error'))
