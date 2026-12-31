import json, urllib.request
CORE = 'http://127.0.0.1:3101'
H = {'Authorization': 'Bearer ontology-dev-token'}
def req(path):
    return json.load(urllib.request.urlopen(urllib.request.Request(CORE + path, headers=H), timeout=60))
doms = req('/api/v1/domains')
did = [d for d in doms if d['name'] == 'wwi'][0]['id']
concepts = req(f'/api/v1/concepts?domain_id={did}')
cust = [c for c in concepts if c['name'] == 'Customer'][0]
det = req(f"/api/v1/concepts/{cust['id']}")
print('Customer display:', det['concept']['display_name'])
print('Customer description:', det['concept']['description'])
print('attributes:', len(det['attributes']), '| sample:', [a['name'] for a in det['attributes'][:6]])
print('relationships:', len(det['relationships']))
for r in det['relationships'][:6]:
    print('   ', r['kind'], '| validated:', r['validated'])
