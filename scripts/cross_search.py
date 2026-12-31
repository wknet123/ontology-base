import json, urllib.request
CORE = 'http://127.0.0.1:3101'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(path, data):
    r = urllib.request.Request(CORE + path, data=json.dumps(data).encode(), headers=H)
    return json.load(urllib.request.urlopen(r, timeout=120))
for q in ['客户', '往来单位', '订单明细']:
    res = req('/api/v1/search', {'query': q, 'mode': 'cross_domain', 'top_k': 6})
    print('Q:', q, '| expanded:', res.get('expanded_terms'))
    for h in res['hits']:
        if h['type'] == 'concept':
            print('   ', h['name'], '|', h['domain_name'], '|', h['score'])
