import json, urllib.request, urllib.error
CORE = 'http://127.0.0.1:3101'; ING = 'http://127.0.0.1:3102'
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
def req(base, path, data=None):
    r = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=H)
    try:
        return json.load(urllib.request.urlopen(r, timeout=400))
    except urllib.error.HTTPError as e:
        return {'__error__': e.code, 'body': e.read().decode()[:300]}
doms = req(CORE, '/api/v1/domains')
x = [d for d in doms if d['name'] == 'xinlv']
did = x[0]['id'] if x else req(CORE, '/api/v1/domains', {'name': 'xinlv', 'display_name': '芯旅商旅', 'description': '芯旅商旅平台培训知识'})['id']
print('DOMAIN:', did)
yaml_text = open('domains/xinlv.yaml', encoding='utf-8').read()
print('SAVE_LO:', req(ING, '/api/v1/light-ontologies', {'domain_id': did, 'yaml_text': yaml_text}))
srcs = req(CORE, '/api/v1/sources')
s = [z for z in srcs if z['name'] == 'feishu-xinlv']
cfg = {'doc_tokens': [{'token': 'OaXcbNxU5ocRigxONDxcu5ITnAd', 'type': 'file', 'name': '芯旅培训手册V4-整理稿.md'}], 'sync_version': '1'}
sid = s[0]['id'] if s else req(CORE, '/api/v1/sources', {'kind': 'feishu_drive', 'name': 'feishu-xinlv', 'domain_id': did, 'config': cfg})['id']
print('SYNC:', json.dumps(req(ING, '/api/v1/feishu/sync', {'source_id': sid}), ensure_ascii=False))
inst = req(ING, f'/api/v1/instances?domain_id={did}')
print('ENTITY_COUNT:', len(inst))
for i in inst:
    print('  ', i['natural_key'], json.dumps(i['attrs'], ensure_ascii=False)[:100])
if inst:
    detail = req(ING, f"/api/v1/instances/{inst[0]['id']}")
    print('SAMPLE_DETAIL:', json.dumps(detail, ensure_ascii=False)[:800])
