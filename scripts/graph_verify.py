import json, urllib.request
CORE = 'http://127.0.0.1:3101'
H = {'Authorization': 'Bearer ontology-dev-token'}
def req(path):
    return json.load(urllib.request.urlopen(urllib.request.Request(CORE + path, headers=H), timeout=60))
g = req('/api/v1/graph')
print('ALL graph nodes:', len(g['nodes']), '| edges:', len(g['edges']))
al = [e for e in g['edges'] if e['type'] == 'alignment']
rel = [e for e in g['edges'] if e['type'] == 'relationship']
print('relationship edges:', len(rel), '| alignment edges:', len(al))
names = {n['id']: n['label'] for n in g['nodes']}
for e in al[:6]:
    print('   align:', names.get(e['source']), '↔', names.get(e['target']), '|', e['kind'])
doms = req('/api/v1/domains')
erp = [d for d in doms if d['name'] == 'erp'][0]['id']
ge = req(f'/api/v1/graph?domain_id={erp}')
print('ERP scoped nodes:', len(ge['nodes']), '| edges:', len(ge['edges']))
rq = req('/api/v1/review-queue')
print('review-queue concepts:', len(rq['concepts']), '| instances:', len(rq['instances']))
