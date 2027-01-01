import json, urllib.request
H = {'Authorization': 'Bearer ontology-dev-token'}
def req(base, path):
    return json.load(urllib.request.urlopen(urllib.request.Request(base + path, headers=H), timeout=60))
CORE = 'http://127.0.0.1:3101'; ING = 'http://127.0.0.1:3102'
srcs = req(CORE, '/api/v1/sources')
docs = req(ING, '/api/v1/documents')
for s in srcs:
    if s['kind'] != 'feishu_drive':
        continue
    sd = [d for d in docs if d['source_id'] == s['id']]
    print(f"{s['name']} (status={s['status']}, reported_documents={s.get('documents')}): actual={len(sd)}")
    for d in sd:
        print('   ', d['id'], '|', d['title'], '| hash:', d['hash'][:12])
