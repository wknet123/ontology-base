import json, urllib.request, urllib.error
H = {'Authorization': 'Bearer ontology-dev-token'}
def req(path):
    try:
        return json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:3102' + path, headers=H), timeout=60))
    except urllib.error.HTTPError as e:
        return {'__error__': e.code, 'body': e.read().decode()[:300]}
srcs = json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:3101/api/v1/sources', headers=H)))
fs = [s for s in srcs if s['name'] == 'feishu-prod'][0]
print('config:', fs['config'])
print('ROOT:', json.dumps(req(f"/api/v1/feishu/root?source_id={fs['id']}"), ensure_ascii=False)[:600])
print('TREE WvHOf:', json.dumps(req('/api/v1/feishu/tree?source_id=' + fs['id'] + '&folder_token=WvHOfSo1Dlgrhidrguoc0s9nnTd'), ensure_ascii=False)[:600])
