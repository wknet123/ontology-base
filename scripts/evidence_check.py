import json, urllib.request
H = {'Authorization': 'Bearer ontology-dev-token'}
def req(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60))
doms = req('http://127.0.0.1:3101/api/v1/domains')
did = [d for d in doms if d['name'] == 'xinlv'][0]['id']
cc = [c for c in req(f'http://127.0.0.1:3101/api/v1/concepts?domain_id={did}') if c['name'] == 'Contact'][0]['id']
cs = req(f'http://127.0.0.1:3102/api/v1/instances?concept_id={cc}')
dd = [c for c in cs if c['attrs'].get('phone') == '400-000-0777'][0]
det = req(f"http://127.0.0.1:3102/api/v1/instances/{dd['id']}")
print('滴滴 canonical:', det['instance']['natural_key'], '| attrs:', det['instance']['attrs'])
print('evidence count:', len(det['evidence']), '| distinct chunks:', len({e['chunk_id'] for e in det['evidence']}))
