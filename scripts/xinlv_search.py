import json, urllib.request
CORE = 'http://127.0.0.1:3101'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(path, data=None):
    r = urllib.request.Request(CORE + path, data=json.dumps(data).encode() if data is not None else None, headers=H)
    return json.load(urllib.request.urlopen(r, timeout=120))
doms = req('/api/v1/domains')
did = [d for d in doms if d['name'] == 'xinlv'][0]['id']
for q in ['免报销怎么实现', '客服热线电话多少', '火车票怎么取票', '出差超标怎么办']:
    res = req('/api/v1/search', {'query': q, 'mode': 'domain', 'domains': [did], 'top_k': 3})
    print('Q:', q)
    for h in res['hits']:
        print(f"   [{h['type']}] {h['name']} (score={h['score']}) {h['description'][:55]}")
