import json, urllib.request, urllib.error
CORE = 'http://127.0.0.1:3101'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(path, data=None, method=None):
    r = urllib.request.Request(CORE + path, data=json.dumps(data).encode() if data is not None else None, headers=H, method=method)
    try:
        return json.load(urllib.request.urlopen(r, timeout=400))
    except urllib.error.HTTPError as e:
        return {'__error__': e.code, 'body': e.read().decode()[:300]}
als = req('/api/v1/alignments')
pruned = 0
for a in als:
    if a['kind'] == 'related' and a['cert_state'] == 'draft':
        req(f"/api/v1/alignments/{a['id']}", method='DELETE'); pruned += 1
print('PRUNED related drafts:', pruned)
disc = req('/api/v1/alignments/discover', {'threshold': 0.2, 'max_pairs': 60})
print('REDISCOVER created:', disc.get('created'))
als = req('/api/v1/alignments')
print('MEANINGFUL ALIGNMENTS:', len(als))
for a in als:
    print('  ', a['left'], '<->', a['right'], '|', a['kind'], round(a['confidence'], 2), '|', a['cert_state'])
    if a['kind'] == 'equivalent' and a['cert_state'] == 'draft':
        req(f"/api/v1/alignments/{a['id']}/certify", {'state': 'certified'})
