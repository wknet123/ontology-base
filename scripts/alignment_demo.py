import json, urllib.request, urllib.error
CORE = 'http://127.0.0.1:3101'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(path, data=None):
    r = urllib.request.Request(CORE + path, data=json.dumps(data).encode() if data is not None else None, headers=H)
    try:
        return json.load(urllib.request.urlopen(r, timeout=400))
    except urllib.error.HTTPError as e:
        return {'__error__': e.code, 'body': e.read().decode()[:300]}
disc = req('/api/v1/alignments/discover', {'threshold': 0.3, 'max_pairs': 60})
print('DISCOVER candidates:', disc.get('candidates'), 'created:', disc.get('created'))
for a in disc.get('alignments', []):
    print('  ', a['left'], '<->', a['right'], '|', a['kind'], round(a['confidence'], 2), '|', a['basis'][:40])
als = req('/api/v1/alignments')
print('TOTAL ALIGNMENTS:', len(als))
for a in als:
    if a['kind'] == 'equivalent' and a['cert_state'] == 'draft':
        req(f"/api/v1/alignments/{a['id']}/certify", {'state': 'certified'})
for q in ['客户', '往来单位', '发票']:
    res = req('/api/v1/search', {'query': q, 'mode': 'cross_domain', 'top_k': 8})
    print('SEARCH', q, '| expanded:', res.get('expanded_terms'))
    for h in res['hits']:
        if h['type'] == 'concept':
            print('   ', h['name'], '|', h['domain_name'], '|', h['score'])
