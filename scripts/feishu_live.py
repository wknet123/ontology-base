import json, urllib.request, urllib.error
CORE = 'http://127.0.0.1:3101'; ING = 'http://127.0.0.1:3102'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
FOLDER = 'WvHOfSo1Dlgrhidrguoc0s9nnTd'
def req(base, path, data=None):
    r = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=H)
    try:
        return json.load(urllib.request.urlopen(r, timeout=120))
    except urllib.error.HTTPError as e:
        return {'__error__': e.code, 'body': e.read().decode()[:500]}
doms = req(CORE, '/api/v1/domains')
fin = [d for d in doms if d['name'] == 'finance'][0]['id']
src = req(CORE, '/api/v1/sources', {'kind': 'feishu_drive', 'name': 'feishu-prod', 'domain_id': fin, 'config': {'folder_token': FOLDER}})
print('SOURCE:', json.dumps(src, ensure_ascii=False))
sid = src.get('id')
if sid:
    files = req(ING, f'/api/v1/feishu/files?source_id={sid}')
    print('FILES:', json.dumps(files, ensure_ascii=False)[:2000])
