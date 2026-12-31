import json, urllib.request
CORE = 'http://127.0.0.1:3101'; ING = 'http://127.0.0.1:3102'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(base, path, data=None):
    r = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=H)
    return json.load(urllib.request.urlopen(r, timeout=200))
doms = req(CORE, '/api/v1/domains')
did = [d for d in doms if d['name'] == 'xinlv'][0]['id']
before = req(ING, f'/api/v1/instances?domain_id={did}')
print('BEFORE:', len(before))
print('RESOLVE:', json.dumps(req(ING, '/api/v1/instances/resolve', {'domain_id': did, 'threshold': 0.15}), ensure_ascii=False))
after = req(ING, f'/api/v1/instances?domain_id={did}')
print('AFTER:', len(after))
cc = [c for c in req(CORE, f'/api/v1/concepts?domain_id={did}') if c['name'] == 'Contact'][0]['id']
contacts = req(ING, f'/api/v1/instances?concept_id={cc}')
print('CONTACTS_AFTER:')
for i in contacts:
    print('  ', i['natural_key'], json.dumps(i['attrs'], ensure_ascii=False))
