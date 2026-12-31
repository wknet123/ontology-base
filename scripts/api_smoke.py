import urllib.request, json
BASE = 'http://127.0.0.1:3001'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(path, data=None):
    r = urllib.request.Request(BASE + path, headers=H, data=json.dumps(data).encode() if data else None)
    return json.load(urllib.request.urlopen(r))
doms = req('/api/v1/domains'); srcs = req('/api/v1/sources')
fin = [d for d in doms if d['name'] == 'finance'][0]['id']
sid = srcs[0]['id']
print('domain finance 合同:', [h['name'] for h in req('/api/v1/search', {'query': '合同', 'mode': 'domain', 'domains': [fin]})['hits']])
print('source demo-erp 合同:', [h['name'] for h in req('/api/v1/search', {'query': '合同', 'mode': 'source', 'sources': [sid]})['hits']])
print('cross 客户:', [(h['name'], h['domain_name']) for h in req('/api/v1/search', {'query': '客户', 'mode': 'cross_domain'})['hits']])
