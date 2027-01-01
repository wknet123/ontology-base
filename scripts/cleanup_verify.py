import json, urllib.request, urllib.error, uuid
CORE = 'http://127.0.0.1:3101'; ING = 'http://127.0.0.1:3102'; T = 'ontology-dev-token'
H = {'Authorization': f'Bearer {T}', 'Content-Type': 'application/json'}
def req(base, path, data=None, method=None):
    r = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=H, method=method)
    try:
        return json.load(urllib.request.urlopen(r, timeout=120))
    except urllib.error.HTTPError as e:
        return {'__error__': e.code, 'body': e.read().decode()[:200]}
def upload(url, filepath, fields):
    b = uuid.uuid4().hex; body = b''
    for k, v in fields.items():
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    fn = filepath.split('/')[-1]
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{fn}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode()
    body += open(filepath, 'rb').read() + b'\r\n' + f'--{b}--\r\n'.encode()
    r = urllib.request.Request(url, data=body, headers={'Authorization': f'Bearer {T}', 'Content-Type': f'multipart/form-data; boundary={b}'})
    return json.load(urllib.request.urlopen(r, timeout=300))
doms = req(CORE, '/api/v1/domains')
ex = [d for d in doms if d['name'] == 'tmpclean']
did = ex[0]['id'] if ex else req(CORE, '/api/v1/domains', {'name': 'tmpclean', 'display_name': '临时清理'})['id']
req(ING, '/api/v1/light-ontologies', {'domain_id': did, 'yaml_text': open('domains/finance.yaml', encoding='utf-8').read()})
src = req(CORE, '/api/v1/sources', {'kind': 'upload', 'name': 'tmp-clean-src', 'domain_id': did, 'config': {}})
sid = src['id']
up = upload(ING + '/api/v1/upload', 'scripts/sample_contract.md', {'domain_id': did, 'source_name': 'tmp-clean-src'})
print('upload stats:', up.get('stats'))
print('BEFORE instances:', len(req(ING, f'/api/v1/instances?domain_id={did}')), '| concepts:', len(req(CORE, f'/api/v1/concepts?domain_id={did}')))
delr = req(CORE, f'/api/v1/sources/{sid}?force=true', method='DELETE')
print('DELETE ontology_cleanup:', delr.get('ontology_cleanup'))
print('AFTER instances:', len(req(ING, f'/api/v1/instances?domain_id={did}')), '| concepts:', len(req(CORE, f'/api/v1/concepts?domain_id={did}')))
