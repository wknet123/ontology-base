import json, urllib.request, urllib.error
CORE = 'http://127.0.0.1:3101'; ING = 'http://127.0.0.1:3102'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(base, path, data=None):
    r = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=H)
    try:
        return json.load(urllib.request.urlopen(r, timeout=300))
    except urllib.error.HTTPError as e:
        return {'__error__': e.code, 'body': e.read().decode()[:500]}
doms = req(CORE, '/api/v1/domains')
fin = [d for d in doms if d['name'] == 'finance'][0]['id']
src = req(CORE, '/api/v1/sources', {'kind': 'feishu_drive', 'name': 'feishu-doc', 'domain_id': fin, 'config': {'doc_tokens': ['Q5TudB13CozGhnxTlAXcLeejnib'], 'sync_version': '1'}})
print('SOURCE:', json.dumps(src, ensure_ascii=False))
sid = src.get('id')
if sid:
    print('SYNC:', json.dumps(req(ING, '/api/v1/feishu/sync', {'source_id': sid}), ensure_ascii=False))
    docs = req(ING, '/api/v1/documents')
    print('DOCS:', json.dumps(docs[:3], ensure_ascii=False))
