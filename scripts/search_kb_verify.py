import json, urllib.request
CORE = 'http://127.0.0.1:3101'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(path, data=None):
    r = urllib.request.Request(CORE + path, data=json.dumps(data).encode() if data is not None else None, headers=H)
    return json.load(urllib.request.urlopen(r, timeout=120))
doms = req('/api/v1/domains')
xid = [d for d in doms if d['name'] == 'xinlv'][0]['id']
res = req('/api/v1/search', {'query': '火车票取票', 'mode': 'domain', 'domains': [xid], 'top_k': 3})
print('GROUPS:', [(g['source'], len(g['hits'])) for g in res['groups']])
for h in res['hits'][:3]:
    print('---', '[' + str(h['extra'].get('index')) + ']', h['type'], '|', h['title'], '| score', h['score'])
    print('   citation:', h['citation'])
    print('   location:', h['location'], '| source:', h['source_name'])
    print('   highlighted:', h['highlighted'][:100])
    print('   evidence:', [(e['attr'], e['text'][:25]) for e in h.get('evidence', [])])
    print('   attributes:', [(a['name'], str(a['value'])[:20]) for a in h.get('attributes', [])][:4])
