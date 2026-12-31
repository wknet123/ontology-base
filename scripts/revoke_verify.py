import json, urllib.request
CORE = 'http://127.0.0.1:3101'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(path, data=None, method=None):
    r = urllib.request.Request(CORE + path, data=json.dumps(data).encode() if data is not None else None, headers=H, method=method)
    return json.load(urllib.request.urlopen(r, timeout=60))
doms = req('/api/v1/domains')
did = [d for d in doms if d['name'] == 'erp'][0]['id']
p = [c for c in req(f'/api/v1/concepts?domain_id={did}') if c['name'] == 'Product'][0]
print('concept before:', p['cert_state'])
req('/api/v1/certify', {'subject_type': 'concept', 'subject_id': p['id'], 'state': 'certified', 'actor': 'test'})
print('after certify:', [c for c in req(f'/api/v1/concepts?domain_id={did}') if c['id'] == p['id']][0]['cert_state'])
print('revoke result:', req('/api/v1/revoke', {'subject_type': 'concept', 'subject_id': p['id'], 'actor': 'test', 'note': 'demo'}))
print('after revoke:', [c for c in req(f'/api/v1/concepts?domain_id={did}') if c['id'] == p['id']][0]['cert_state'])
als = req('/api/v1/alignments')
a = [x for x in als if x['cert_state'] == 'certified'][0]
print('alignment before:', a['cert_state'], a['left'], a['right'])
req(f"/api/v1/alignments/{a['id']}/revoke", {}, 'POST')
print('alignment after revoke:', [x for x in req('/api/v1/alignments') if x['id'] == a['id']][0]['cert_state'])
