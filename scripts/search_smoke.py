import json, urllib.request
BASE = 'http://127.0.0.1:3101'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def post(path, data):
    r = urllib.request.Request(BASE + path, data=json.dumps(data).encode(), headers=H)
    return json.load(urllib.request.urlopen(r, timeout=120))
def get(path):
    r = urllib.request.Request(BASE + path, headers=H)
    return json.load(urllib.request.urlopen(r, timeout=60))
def show(title, data):
    print('===', title, '===')
    for h in data['hits'][:5]:
        print(f"  [{h['type']}] {h['name']} | {h.get('domain_name')} | score={h['score']} | {h['description'][:45]}")
    if data.get('expanded_terms'):
        print('  expanded:', data['expanded_terms'])
doms = get('/api/v1/domains')
fin = [d for d in doms if d['name'] == 'finance'][0]['id']
show('语义:签约公司 (cross)', post('/api/v1/search', {'query': '签约公司', 'mode': 'cross_domain', 'top_k': 5}))
show('语义:采购协议金额 (cross)', post('/api/v1/search', {'query': '采购协议金额', 'mode': 'cross_domain', 'top_k': 5}))
show('跨域:客户 (对齐展开)', post('/api/v1/search', {'query': '客户', 'mode': 'cross_domain', 'top_k': 8}))
show('分领域:合同 finance', post('/api/v1/search', {'query': '合同', 'mode': 'domain', 'domains': [fin], 'top_k': 5}))
rq = get('/api/v1/review-queue')
print('review-queue: concepts=', len(rq['concepts']), 'instances=', len(rq['instances']))
concepts = get('/api/v1/concepts?domain_id=' + fin)
contract = [c for c in concepts if c['name'] == 'Contract'][0]
print('certify:', post('/api/v1/certify', {'subject_type': 'concept', 'subject_id': contract['id'], 'state': 'certified', 'actor': 'smoke'}))
show('certified_only:合同', post('/api/v1/search', {'query': '合同', 'mode': 'domain', 'domains': [fin], 'certified_only': True, 'top_k': 5}))
