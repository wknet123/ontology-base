import json, urllib.request, urllib.error, uuid
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
ING = 'http://127.0.0.1:3102'; CORE = 'http://127.0.0.1:3101'
def req(base, path, data=None, method=None):
    r = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=H, method=method)
    try:
        return json.load(urllib.request.urlopen(r, timeout=200))
    except urllib.error.HTTPError as e:
        return {'__error__': e.code, 'body': e.read().decode()[:200]}
def raw_status(path):
    r = urllib.request.Request(ING + path, headers={'Authorization': 'Bearer ontology-dev-token'})
    try:
        resp = urllib.request.urlopen(r, timeout=60); data = resp.read(); return resp.status, len(data)
    except urllib.error.HTTPError as e:
        return e.code, 0
def upload(url, filepath, fields):
    b = uuid.uuid4().hex; body = b''
    for k, v in fields.items():
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    fn = filepath.split('/')[-1]
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{fn}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode()
    body += open(filepath, 'rb').read() + b'\r\n' + f'--{b}--\r\n'.encode()
    r = urllib.request.Request(url, data=body, headers={'Authorization': 'Bearer ontology-dev-token', 'Content-Type': f'multipart/form-data; boundary={b}'})
    return json.load(urllib.request.urlopen(r, timeout=300))
fin = [d for d in req(CORE, '/api/v1/domains') if d['name'] == 'finance'][0]['id']
up = upload(ING + '/api/v1/upload', 'scripts/sample_contract.md', {'domain_id': fin, 'source_name': 'storage-test'})
doc = up['document_id']; print('UPLOAD stats:', up.get('stats'), '| doc:', doc)
print('RAW download (status, bytes):', raw_status(f'/api/v1/documents/{doc}/raw'))
open('/tmp/replaced.md', 'w').write('# 替换合同\n合同编号：REPL-001\n金额 999 元，签署日期 2026-02-02，状态 active。')
rep = upload(ING + f'/api/v1/documents/{doc}/replace', '/tmp/replaced.md', {})
print('REPLACE stats:', rep.get('stats'))
print('RAW after replace:', raw_status(f'/api/v1/documents/{doc}/raw'))
d = req(ING, f'/api/v1/documents/{doc}?force=true', method='DELETE')
print('DELETE:', d.get('deleted'), '| cleanup:', d.get('ontology_cleanup'))
print('RAW after delete (expect 404):', raw_status(f'/api/v1/documents/{doc}/raw'))
